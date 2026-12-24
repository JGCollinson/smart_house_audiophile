#!/usr/bin/env python3
"""LAN reverse proxy that puts an HTML login in front of calibre-server.

Home Assistant webpage panels cannot show Calibre's HTTP Digest prompt.
This proxy serves a normal login form, then forwards requests to Calibre
with the signed-in user's credentials.
"""

from __future__ import annotations

import html
import http.server
import os
import secrets
import threading
import time
import urllib.error
import urllib.request
from http.cookies import SimpleCookie
from urllib.parse import parse_qs, urlparse

LISTEN_HOST = os.environ.get("CALIBRE_PROXY_HOST", "0.0.0.0")
LISTEN_PORT = int(os.environ.get("CALIBRE_PROXY_PORT", "8084"))
UPSTREAM_HOST = os.environ.get("CALIBRE_UPSTREAM_HOST", "127.0.0.1")
UPSTREAM_PORT = int(os.environ.get("CALIBRE_UPSTREAM_PORT", "8083"))
SESSION_TTL_SECONDS = 12 * 60 * 60
COOKIE_NAME = "calibre_proxy_session"

HOP_BY_HOP = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailers",
    "transfer-encoding",
    "upgrade",
    "host",
    "content-length",
    "cookie",
    "authorization",
}

sessions: dict[str, dict[str, object]] = {}
sessions_by_ip: dict[str, str] = {}
sessions_lock = threading.Lock()


def utc_now() -> float:
    return time.time()


def prune_sessions() -> None:
    cutoff = utc_now()
    expired = [token for token, session in sessions.items() if session["expires"] < cutoff]
    for token in expired:
        sessions.pop(token, None)
    stale_ips = [ip for ip, token in sessions_by_ip.items() if token not in sessions]
    for ip in stale_ips:
        sessions_by_ip.pop(ip, None)


def create_session(username: str, password: str, client_ip: str) -> str:
    token = secrets.token_urlsafe(32)
    with sessions_lock:
        prune_sessions()
        sessions[token] = {
            "username": username,
            "password": password,
            "client_ip": client_ip,
            "expires": utc_now() + SESSION_TTL_SECONDS,
        }
        sessions_by_ip[client_ip] = token
    return token


def get_session(token: str | None, client_ip: str) -> dict[str, object] | None:
    with sessions_lock:
        prune_sessions()
        session = sessions.get(token) if token else None
        # Home Assistant iframes often drop the login cookie, so fall back to the
        # session created by this LAN address.
        if session is None:
            mapped = sessions_by_ip.get(client_ip)
            session = sessions.get(mapped) if mapped else None
        if session is None:
            return None
        session["expires"] = utc_now() + SESSION_TTL_SECONDS
        return dict(session)


def drop_session(token: str | None, client_ip: str) -> None:
    with sessions_lock:
        if token:
            sessions.pop(token, None)
        mapped = sessions_by_ip.get(client_ip)
        if mapped:
            sessions.pop(mapped, None)
            sessions_by_ip.pop(client_ip, None)


def calibre_login_ok(username: str, password: str) -> bool:
    password_mgr = urllib.request.HTTPPasswordMgrWithDefaultRealm()
    origin = f"http://{UPSTREAM_HOST}:{UPSTREAM_PORT}/"
    password_mgr.add_password(None, origin, username, password)
    opener = urllib.request.build_opener(urllib.request.HTTPDigestAuthHandler(password_mgr))
    request = urllib.request.Request(
        f"{origin}ajax/books?library_id=calibre-library",
        method="GET",
    )
    try:
        with opener.open(request, timeout=15) as response:
            return 200 <= response.status < 300
    except urllib.error.HTTPError:
        return False
    except urllib.error.URLError:
        return False


def login_page(error: str = "") -> bytes:
    message = f'<p class="error">{html.escape(error)}</p>' if error else ""
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Calibre login</title>
  <style>
    body {{ font-family: sans-serif; background: #1f1f1f; color: #f2f2f2; margin: 0; }}
    main {{ max-width: 22rem; margin: 12vh auto; padding: 1.5rem; background: #2b2b2b; }}
    label {{ display: block; margin: 0.8rem 0 0.3rem; }}
    input {{ width: 100%; box-sizing: border-box; padding: 0.5rem; }}
    button {{ margin-top: 1rem; padding: 0.55rem 0.9rem; }}
    .error {{ color: #ffb4b4; }}
  </style>
</head>
<body>
  <main>
    <h1>Calibre</h1>
    <p>Sign in to browse the library.</p>
    {message}
    <form method="post" action="login">
      <label for="username">Username</label>
      <input id="username" name="username" autocomplete="username" required>
      <label for="password">Password</label>
      <input id="password" name="password" type="password" autocomplete="current-password" required>
      <button type="submit">Sign in</button>
    </form>
  </main>
</body>
</html>
"""
    return page.encode("utf-8")


class CalibreProxyHandler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args) -> None:
        sys_stderr = __import__("sys").stderr
        sys_stderr.write("%s - %s\n" % (self.address_string(), format % args))

    def cookie_token(self) -> str | None:
        raw = self.headers.get("Cookie")
        if not raw:
            return None
        cookie = SimpleCookie()
        cookie.load(raw)
        morsel = cookie.get(COOKIE_NAME)
        return morsel.value if morsel else None

    def send_login(self, error: str = "", status: int = 200) -> None:
        body = login_page(error)
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def read_body(self) -> bytes:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0:
            return b""
        if length > 20 * 1024 * 1024:
            raise ValueError("request body too large")
        return self.rfile.read(length)

    def do_GET(self) -> None:
        self.handle_request()

    def do_POST(self) -> None:
        self.handle_request()

    def do_HEAD(self) -> None:
        self.handle_request()

    def do_PUT(self) -> None:
        self.handle_request()

    def do_DELETE(self) -> None:
        self.handle_request()

    def handle_request(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/login" and self.command == "GET":
            self.send_login()
            return
        if parsed.path == "/login" and self.command == "POST":
            self.handle_login()
            return
        if parsed.path == "/logout":
            self.handle_logout()
            return

        session = get_session(self.cookie_token(), self.client_address[0])
        if session is None:
            self.send_login()
            return
        self.proxy_to_calibre(session)

    def handle_login(self) -> None:
        try:
            body = self.read_body()
        except ValueError:
            self.send_login("That login request was too large.", 413)
            return
        fields = parse_qs(body.decode("utf-8", "replace"), keep_blank_values=True)
        username = (fields.get("username") or [""])[0].strip()
        password = (fields.get("password") or [""])[0]
        if not username or not password or not calibre_login_ok(username, password):
            self.send_login("Username or password was not accepted.", 401)
            return
        token = create_session(username, password, self.client_address[0])
        self.send_response(303)
        self.send_header("Location", "/")
        self.send_header(
            "Set-Cookie",
            f"{COOKIE_NAME}={token}; Path=/; HttpOnly; SameSite=Lax",
        )
        self.send_header("Content-Length", "0")
        self.end_headers()

    def handle_logout(self) -> None:
        drop_session(self.cookie_token(), self.client_address[0])
        self.send_response(303)
        self.send_header("Location", "/login")
        self.send_header(
            "Set-Cookie",
            f"{COOKIE_NAME}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0",
        )
        self.send_header("Content-Length", "0")
        self.end_headers()

    def proxy_to_calibre(self, session: dict[str, object]) -> None:
        try:
            body = self.read_body() if self.command in {"POST", "PUT", "PATCH"} else b""
        except ValueError:
            self.send_error(413, "request body too large")
            return

        username = str(session["username"])
        password = str(session["password"])
        password_mgr = urllib.request.HTTPPasswordMgrWithDefaultRealm()
        origin = f"http://{UPSTREAM_HOST}:{UPSTREAM_PORT}/"
        password_mgr.add_password(None, origin, username, password)
        opener = urllib.request.build_opener(urllib.request.HTTPDigestAuthHandler(password_mgr))

        headers = {}
        for key, value in self.headers.items():
            if key.lower() not in HOP_BY_HOP:
                headers[key] = value
        headers["Host"] = f"{UPSTREAM_HOST}:{UPSTREAM_PORT}"

        request = urllib.request.Request(
            f"{origin.rstrip('/')}{self.path}",
            data=body if body else None,
            headers=headers,
            method=self.command,
        )
        try:
            with opener.open(request, timeout=120) as response:
                self.send_response(response.status)
                saw_length = False
                for key, value in response.headers.items():
                    if key.lower() in HOP_BY_HOP or key.lower() == "set-cookie":
                        continue
                    if key.lower() == "content-length":
                        saw_length = True
                    self.send_header(key, value)
                if not saw_length:
                    self.send_header("Connection", "close")
                    self.close_connection = True
                self.end_headers()
                if self.command != "HEAD":
                    while True:
                        chunk = response.read(64 * 1024)
                        if not chunk:
                            break
                        self.wfile.write(chunk)
        except urllib.error.HTTPError as error:
            payload = error.read()
            if error.code == 401:
                drop_session(self.cookie_token(), self.client_address[0])
                self.send_login("Calibre rejected the saved login. Sign in again.", 401)
                return
            self.send_response(error.code)
            self.send_header("Content-Type", error.headers.get("Content-Type", "text/plain"))
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(payload)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return
        except urllib.error.URLError:
            self.send_error(502, "Calibre is not reachable")


class CalibreProxyServer(http.server.ThreadingHTTPServer):
    def handle_error(self, request, client_address) -> None:
        error = __import__("sys").exc_info()[1]
        if isinstance(error, (BrokenPipeError, ConnectionResetError, ConnectionAbortedError)):
            return
        super().handle_error(request, client_address)


def main() -> None:
    server = CalibreProxyServer((LISTEN_HOST, LISTEN_PORT), CalibreProxyHandler)
    print(f"calibre proxy listening on {LISTEN_HOST}:{LISTEN_PORT}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
