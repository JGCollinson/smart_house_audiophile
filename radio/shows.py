#!/usr/bin/env python3
"""Play the kitchen radio shows and keep a song list for each one.

The clock is America/New_York, which is the clock SiriusXM and Hot 97 publish.
The kitchen speaker is the Music Assistant player named Kitchen speaker.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

MA_URL = "http://192.168.86.57:8095/api"
TOKEN_PATH = Path.home() / ".config" / "music-assistant" / "token"
REPO = Path("/home/username/smart_house_audiophile")
LOG_DIR = REPO / "radio-logs"
PLAYLIST_IDS_PATH = REPO / "radio" / "tidal-playlists.json"
LOG_CHECK_STAMP = REPO / "radio" / ".checked-show-logs"
LOG_CHECK_HOUR = 1
LOG_CHECK_LOOKBACK_DAYS = 8
TIDAL_OWNER = "jgarrettcollinson@outlook.com"
PLAYLIST_NAMES = {
    "Download 15": "Download 15",
    "Funk Flex": "Funk Flex",
    "Complete Control Aquarium Drunkard": "Complete Control: Aquarium Drunkard",
    "Complete Control Gorilla vs. Bear": "Complete Control: Gorilla vs. Bear",
}
PLAYER_NAME = "Kitchen speaker"
HOT97_URL = (
    "https://playerservices.streamtheworld.com/api/livestream-redirect/WQHTAAC.aac"
)
ZONE = ZoneInfo("America/New_York")
POLL_SECONDS = 20
START_RETRY_SECONDS = 5 * 60
VOLUME_IF_SILENT = 30
STATION_TITLES = {
    "siriusxmu",
    "sirius xmu",
    "siriusxm",
    "sirius xm",
    "hot 97",
    "hot97",
    "wqht",
    "wqht-fm",
    "wqhtfm",
}


@dataclass(frozen=True)
class Show:
    name: str
    weekday: int
    start_hour: int
    start_minute: int
    end_hour: int
    end_minute: int
    source: str

    def label(self) -> str:
        return " ".join(self.name.replace(":", " ").split())


# weekday: Monday is 0. End at 00:00 means the next midnight.
SHOWS = (
    Show("Download 15", 5, 18, 0, 19, 0, "sirius"),
    Show("Complete Control: Aquarium Drunkard", 2, 22, 0, 0, 0, "sirius"),
    Show("Complete Control: Gorilla vs. Bear", 3, 22, 0, 0, 0, "sirius"),
    Show("Funk Flex", 5, 19, 0, 0, 0, "hot97"),
)


def log(message: str) -> None:
    now = datetime.now(ZONE).strftime("%Y-%m-%d %H:%M:%S %Z")
    print(f"{now} {message}", flush=True)


def token() -> str:
    try:
        value = TOKEN_PATH.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        raise SystemExit(f"Missing Music Assistant token at {TOKEN_PATH}")
    if not value:
        raise SystemExit(f"Music Assistant token at {TOKEN_PATH} is empty")
    return value


def call(command: str, args: dict | None = None, timeout: int = 30):
    body = json.dumps(
        {"message_id": "1", "command": command, "args": args or {}}
    ).encode()
    request = urllib.request.Request(
        MA_URL,
        data=body,
        headers={
            "Authorization": "Bearer " + token(),
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="replace")[:300]
        raise RuntimeError(f"{command} HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"{command} unreachable: {exc.reason}") from exc
    if isinstance(payload, dict) and payload.get("error_code"):
        detail = payload.get("details") or payload.get("message") or ""
        raise RuntimeError(f"{command} error {payload['error_code']}: {detail}")
    if isinstance(payload, dict) and "result" in payload:
        return payload["result"]
    return payload


def player_label(player: dict) -> str:
    return str(player.get("name") or player.get("display_name") or "")


def kitchen_player() -> dict:
    players = call("players/all")
    if isinstance(players, dict):
        players = players.get("players") or players.get("items") or []
    matches = [
        player
        for player in players
        if player_label(player).casefold() == PLAYER_NAME.casefold()
    ]
    if not matches:
        names = ", ".join(player_label(player) or "?" for player in players)
        raise RuntimeError(f"Kitchen speaker not found. Players: {names}")
    return matches[0]


def walk_items(node):
    if isinstance(node, dict):
        if node.get("uri") and node.get("name"):
            yield node
        for value in node.values():
            yield from walk_items(value)
    elif isinstance(node, list):
        for value in node:
            yield from walk_items(value)


def sirius_uri() -> str:
    result = call(
        "music/search",
        {
            "search_query": "SiriusXMU",
            "media_types": ["radio"],
            "limit": 10,
            "providers": ["siriusxm"],
        },
        timeout=60,
    )
    items = list(walk_items(result))
    exact = [
        item
        for item in items
        if str(item.get("name", "")).casefold().replace(" ", "") == "siriusxmu"
    ]
    chosen = exact or items
    if not chosen:
        raise RuntimeError("SiriusXMU did not appear in the Music Assistant search")
    uri = str(chosen[0]["uri"])
    log(f"SiriusXMU uri {uri}")
    return uri


def media_uri(source: str) -> str:
    if source == "hot97":
        return HOT97_URL
    return sirius_uri()


def ensure_audible(player_id: str) -> None:
    player = call("players/get", {"player_id": player_id})
    volume = player.get("volume_level")
    if volume == 0:
        call(
            "players/cmd/volume_set",
            {"player_id": player_id, "volume_level": VOLUME_IF_SILENT},
        )
        log(f"volume was 0, set to {VOLUME_IF_SILENT}")


def start_playback(player_id: str, uri: str) -> None:
    call(
        "player_queues/play_media",
        {"queue_id": player_id, "media": uri},
        timeout=90,
    )


def stop_playback(player_id: str) -> None:
    try:
        call("player_queues/stop", {"queue_id": player_id})
    except RuntimeError as exc:
        log(f"stop failed: {exc}")


def now_playing(player_id: str) -> tuple[str, str, str]:
    player = call("players/get", {"player_id": player_id})
    media = player.get("current_media") or {}
    artist = str(media.get("artist") or "").strip()
    title = str(media.get("title") or "").strip()
    state = str(player.get("state") or "")
    return state, artist, title


def player_was_stopped(state: str) -> bool:
    return state in {"paused", "idle", "off"}


def logged_song_count(path: Path) -> int:
    count = 0
    for raw in path.read_text(encoding="utf-8").splitlines():
        if re.match(r"^\d{1,2}:\d{2}\s*[AP]M\s+", raw):
            count += 1
    return count


def last_logged_song(path: Path) -> tuple[str, str] | None:
    last = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^\d{1,2}:\d{2}\s*[AP]M\s+(.+?)\s+[—-]\s+(.+)$", raw)
        if match:
            last = (match.group(1).strip().casefold(), match.group(2).strip().casefold())
    return last


def song_line(artist: str, title: str) -> str | None:
    if not title and not artist:
        return None
    if not artist and title.casefold() in STATION_TITLES:
        return None
    if title.casefold() in STATION_TITLES and artist.casefold() in STATION_TITLES:
        return None
    when = datetime.now(ZONE).strftime("%I:%M %p").lstrip("0")
    if artist and title:
        return f"{when}  {artist} — {title}"
    return f"{when}  {title or artist}"


def show_window(show: Show, day) -> tuple[datetime, datetime]:
    start = datetime(
        day.year, day.month, day.day, show.start_hour, show.start_minute, tzinfo=ZONE
    )
    end = datetime(
        day.year, day.month, day.day, show.end_hour, show.end_minute, tzinfo=ZONE
    )
    if end <= start:
        end += timedelta(days=1)
    return start, end


def upcoming(now: datetime):
    found = []
    for offset in range(-LOG_CHECK_LOOKBACK_DAYS, 8):
        day = (now + timedelta(days=offset)).date()
        for show in SHOWS:
            if day.weekday() != show.weekday:
                continue
            start, end = show_window(show, day)
            found.append((start, end, show))
    return found


def active_show(now: datetime):
    current = [item for item in upcoming(now) if item[0] <= now < item[1]]
    if not current:
        return None
    return max(current, key=lambda item: item[0])


def next_show(now: datetime):
    later = [item for item in upcoming(now) if item[0] > now]
    return min(later, key=lambda item: item[0])


def log_path(show: Show, start: datetime) -> Path:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    return LOG_DIR / f"{start.strftime('%m-%d-%Y')} {show.label()}.txt"


def write_header(path: Path, show: Show, start: datetime, end: datetime) -> None:
    if path.exists() and path.stat().st_size:
        return
    source = "SiriusXMU, channel 35" if show.source == "sirius" else "Hot 97"
    start_text = start.strftime("%A, %B %d, %Y, %I:%M %p").replace(" 0", " ")
    end_text = end.strftime("%I:%M %p").lstrip("0")
    path.write_text(
        f"{show.name}\n{source}\n{start_text}–{end_text} Eastern\n\n",
        encoding="utf-8",
    )


def append_line(path: Path, line: str) -> None:
    with path.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")


def commit_message(show: Show, start: datetime) -> str:
    return f"{start.strftime('%m-%d-%Y')} {show.label()}"


def git(*args: str, timeout: int = 60) -> subprocess.CompletedProcess:
    environment = os.environ.copy()
    environment["GIT_TERMINAL_PROMPT"] = "0"
    return subprocess.run(
        ["git", *args],
        cwd=REPO,
        check=False,
        text=True,
        capture_output=True,
        timeout=timeout,
        env=environment,
    )


def commit_log(path: Path, message: str) -> None:
    rel = path.relative_to(REPO).as_posix()
    added = git("add", "--", rel)
    if added.returncode != 0:
        log(f"git add failed: {added.stderr.strip()}")
        return
    staged = git("diff", "--cached", "--name-only", "-z")
    names = [name for name in staged.stdout.split("\0") if name]
    if not names:
        log(f"nothing new to commit for {rel}")
        return
    if names != [rel]:
        git("reset", "-q")
        log(f"refusing to commit unexpected files: {names}")
        return
    committed = subprocess.run(
        [
            "git",
            "-c",
            "user.name=garrett",
            "-c",
            "user.email=username@242test1.(none)",
            "commit",
            "-m",
            message,
        ],
        cwd=REPO,
        check=False,
        text=True,
        capture_output=True,
        timeout=60,
    )
    if committed.returncode != 0:
        log(f"git commit failed: {committed.stderr.strip() or committed.stdout.strip()}")
        return
    log(f"committed {message}")
    push_pending()


def push_pending() -> None:
    ahead = git("rev-list", "--count", "@{u}..HEAD")
    if ahead.returncode != 0:
        log(f"cannot tell if main is ahead: {ahead.stderr.strip()}")
        return
    if ahead.stdout.strip() in ("", "0"):
        return
    pushed = git("push", "origin", "HEAD", timeout=45)
    if pushed.returncode != 0:
        detail = (pushed.stderr or pushed.stdout).strip()
        log(f"git push failed: {detail}")
        return
    log("pushed playlist commit")


def run_show(show: Show, start: datetime, end: datetime) -> None:
    path = log_path(show, start)
    already_started = path.exists() and path.stat().st_size > 0
    write_header(path, show, start, end)
    log(f"starting {show.name}")
    player_id = None
    playback_started = False
    hold_quiet = False
    deadline = time.monotonic() + START_RETRY_SECONDS
    uri = None
    if already_started:
        try:
            player = kitchen_player()
            player_id = player["player_id"]
            state, _, _ = now_playing(player_id)
            if state in {"playing", "buffering"} or player_was_stopped(state):
                playback_started = True
                hold_quiet = player_was_stopped(state)
                if hold_quiet:
                    log(f"{show.name} is already stopped, leaving the kitchen quiet")
                else:
                    log(f"{show.name} is already playing on {player_id}")
        except Exception as exc:
            log(f"could not read the kitchen speaker: {exc}")
    while (
        not playback_started
        and time.monotonic() < deadline
        and datetime.now(ZONE) < end
    ):
        try:
            player = kitchen_player()
            player_id = player["player_id"]
            ensure_audible(player_id)
            if uri is None:
                uri = media_uri(show.source)
            start_playback(player_id, uri)
            time.sleep(8)
            state, _, _ = now_playing(player_id)
            if state in {"playing", "buffering"}:
                playback_started = True
                log(f"playing on {player_id} ({state})")
                break
            log(f"player state after start is {state or 'unknown'}, retrying")
        except Exception as exc:
            log(f"start attempt failed: {exc}")
        time.sleep(15)
    if not playback_started:
        append_line(path, "Playback did not start.")
        log(f"{show.name} did not start")
        commit_log(path, commit_message(show, start))
        return

    last_song = last_logged_song(path)
    song_count = logged_song_count(path)
    while datetime.now(ZONE) < end:
        try:
            state, artist, title = now_playing(player_id)
            if player_was_stopped(state):
                if not hold_quiet:
                    log(f"player {state}, leaving the kitchen quiet")
                hold_quiet = True
            elif state in {"playing", "buffering"}:
                hold_quiet = False
            line = song_line(artist, title)
            key = (artist.casefold(), title.casefold())
            if line and key != last_song:
                last_song = key
                append_line(path, line)
                song_count += 1
                log(f"logged {line}")
        except Exception as exc:
            log(f"poll failed: {exc}")
        remaining = (end - datetime.now(ZONE)).total_seconds()
        if remaining <= 0:
            break
        time.sleep(min(POLL_SECONDS, remaining))

    stop_playback(player_id)
    if song_count == 0:
        append_line(path, "No song titles were reported by the stream.")
    log(f"finished {show.name}, {song_count} titles")
    commit_log(path, commit_message(show, start))


def normalize_text(value: str) -> str:
    text = value.casefold().replace("—", " ")
    text = re.sub(r"\bexclusive\b", " ", text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def load_playlist_ids() -> dict[str, str]:
    if not PLAYLIST_IDS_PATH.exists():
        return {}
    data = json.loads(PLAYLIST_IDS_PATH.read_text(encoding="utf-8"))
    return {str(key): str(value) for key, value in data.items()}


def save_playlist_ids(ids: dict[str, str]) -> None:
    PLAYLIST_IDS_PATH.write_text(
        json.dumps(ids, indent=2) + "\n",
        encoding="utf-8",
    )


def playlist_id_for(show: Show) -> str:
    label = show.label()
    ids = load_playlist_ids()
    if ids.get(label):
        return ids[label]
    wanted = PLAYLIST_NAMES[label]
    items = call("music/playlists/library_items", {"limit": 400})
    if isinstance(items, dict):
        items = items.get("items") or []
    for item in items:
        if item.get("name") == wanted and item.get("owner") == TIDAL_OWNER:
            ids[label] = str(item["item_id"])
            save_playlist_ids(ids)
            return ids[label]
    raise RuntimeError(f"Tidal playlist {wanted!r} is not in the library")


def songs_in_log(path: Path) -> list[tuple[str, str]]:
    songs = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^\d{1,2}:\d{2}\s*[AP]M\s+(.+?)\s+[—-]\s+(.+)$", raw)
        if not match:
            continue
        artist, title = match.group(1).strip(), match.group(2).strip()
        if artist and title:
            songs.append((artist, title))
    return songs


def latest_show_log(show: Show) -> Path | None:
    label = show.label()
    newest: tuple[datetime, Path] | None = None
    if not LOG_DIR.exists():
        return None
    for path in LOG_DIR.glob("*.txt"):
        match = re.match(r"^(\d{2}-\d{2}-\d{4}) (.+)\.txt$", path.name)
        if not match or match.group(2) != label:
            continue
        try:
            day = datetime.strptime(match.group(1), "%m-%d-%Y")
        except ValueError:
            continue
        if newest is None or day > newest[0]:
            newest = (day, path)
    return None if newest is None else newest[1]


def track_artists(item: dict) -> str:
    artists = item.get("artists") or []
    names = []
    for artist in artists:
        if isinstance(artist, dict):
            names.append(str(artist.get("name") or ""))
        else:
            names.append(str(artist))
    joined = ", ".join(name for name in names if name)
    return joined or str(item.get("artist") or "")


def same_song(artist: str, title: str, item: dict) -> bool:
    return normalize_text(artist) == normalize_text(track_artists(item)) and normalize_text(
        title
    ) == normalize_text(str(item.get("name") or ""))


def playlist_tracks(playlist_id: str) -> list[dict]:
    result = call(
        "music/playlists/playlist_tracks",
        {
            "item_id": playlist_id,
            "provider_instance_id_or_domain": "library",
        },
        timeout=60,
    )
    page = result.get("items") if isinstance(result, dict) else result
    if not isinstance(page, list):
        return []
    return [item for item in page if isinstance(item, dict)]


def tidal_track(artist: str, title: str) -> dict | None:
    cleaned_title = re.sub(r"\bexclusive\b", " ", title, flags=re.IGNORECASE)
    cleaned_title = " ".join(cleaned_title.split())
    result = call(
        "music/search",
        {
            "search_query": f"{artist} {cleaned_title}",
            "media_types": ["track"],
            "limit": 8,
            "providers": ["tidal"],
        },
        timeout=45,
    )
    for item in walk_items(result):
        if item.get("media_type") not in (None, "track"):
            continue
        if same_song(artist, title, item) and item.get("uri"):
            return item
    return None


def add_track(playlist_id: str, uri: str) -> None:
    call(
        "music/playlists/add_playlist_tracks",
        {"db_playlist_id": playlist_id, "uris": [uri]},
        timeout=60,
    )


def pull_logs() -> None:
    pulled = git("pull", "--ff-only", timeout=45)
    if pulled.returncode != 0:
        detail = (pulled.stderr or pulled.stdout).strip()
        log(f"git pull failed, using the logs already on disk: {detail}")


def sync_show_playlist(show: Show, path: Path | None = None) -> None:
    if path is None:
        path = latest_show_log(show)
    if path is None:
        log(f"no log yet for {show.name}")
        return
    playlist_id = playlist_id_for(show)
    existing = playlist_tracks(playlist_id)
    songs = songs_in_log(path)
    added = 0
    log(f"{show.name}: {len(songs)} titles in {path.name}, {len(existing)} already on the playlist")
    for artist, title in songs:
        if any(same_song(artist, title, item) for item in existing):
            log(f"already on {show.name}: {artist} — {title}")
            continue
        match = tidal_track(artist, title)
        if match is None:
            log(f"no Tidal match for {show.name}: {artist} — {title}")
            continue
        add_track(playlist_id, str(match["uri"]))
        existing.append(match)
        added += 1
        log(f"added to {show.name}: {artist} — {title}")
    log(f"{show.name}: added {added}")


def occurrence_key(show: Show, start: datetime) -> str:
    return f"{start.strftime('%m-%d-%Y')} {show.label()}"


def log_check_time(end: datetime) -> datetime:
    check = end.replace(hour=LOG_CHECK_HOUR, minute=0, second=0, microsecond=0)
    if check <= end:
        check += timedelta(days=1)
    return check


def load_checked_logs() -> set[str]:
    if not LOG_CHECK_STAMP.exists():
        return set()
    return {
        line.strip()
        for line in LOG_CHECK_STAMP.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }


def save_checked_logs(keys: set[str]) -> None:
    def start_date(value: str) -> datetime:
        try:
            return datetime.strptime(value[:10], "%m-%d-%Y")
        except ValueError:
            return datetime.min

    recent = sorted(keys, key=start_date)[-40:]
    LOG_CHECK_STAMP.write_text("\n".join(recent) + "\n", encoding="utf-8")


def shows_due_for_log_check(now: datetime):
    checked = load_checked_logs()
    due = []
    oldest = now - timedelta(days=LOG_CHECK_LOOKBACK_DAYS)
    for start, end, show in upcoming(now):
        if end < oldest or now < log_check_time(end):
            continue
        if occurrence_key(show, start) in checked:
            continue
        due.append((start, end, show))
    return due


def next_log_check(now: datetime):
    checked = load_checked_logs()
    later = []
    for start, end, show in upcoming(now):
        check = log_check_time(end)
        if check > now and occurrence_key(show, start) not in checked:
            later.append(check)
    if not later:
        return None
    return min(later)


def check_show_log(show: Show, start: datetime) -> None:
    path = LOG_DIR / f"{start.strftime('%m-%d-%Y')} {show.label()}.txt"
    if not path.exists():
        log(f"missing log for {show.name}: {path.name}")
        return
    text = path.read_text(encoding="utf-8")
    songs = songs_in_log(path)
    if "Playback did not start." in text:
        log(f"{path.name}: playback did not start")
    elif not songs:
        log(f"{path.name}: no song titles")
    else:
        log(f"{path.name}: {len(songs)} titles")
    sync_show_playlist(show, path)


def check_due_show_logs(now: datetime) -> bool:
    due = shows_due_for_log_check(now)
    if not due:
        return True
    log("checking show logs")
    pull_logs()
    checked = load_checked_logs()
    ok = True
    for start, _, show in due:
        try:
            check_show_log(show, start)
        except Exception as exc:
            ok = False
            log(f"{show.name} log check failed: {exc}")
            continue
        checked.add(occurrence_key(show, start))
        save_checked_logs(checked)
    return ok


def warn_if_push_unconfigured() -> None:
    probed = git("push", "--dry-run", "origin", "HEAD", timeout=20)
    if probed.returncode != 0:
        detail = (probed.stderr or probed.stdout).strip().splitlines()
        log(
            "playlist push is not authenticated yet: "
            + (detail[-1] if detail else "git push failed")
        )


def wait_until(moment: datetime) -> None:
    last_push = time.monotonic()
    while True:
        now = datetime.now(ZONE)
        remaining = (moment - now).total_seconds()
        if remaining <= 0:
            return
        if time.monotonic() - last_push >= 30 * 60:
            push_pending()
            last_push = time.monotonic()
        time.sleep(min(30, remaining))


def serve() -> None:
    log("kitchen radio scheduler running")
    warn_if_push_unconfigured()
    while True:
        now = datetime.now(ZONE)
        current = active_show(now)
        if current:
            start, end, show = current
            try:
                run_show(show, start, end)
            except Exception as exc:
                log(f"{show.name} failed: {exc}")
                time.sleep(30)
            continue
        if shows_due_for_log_check(now):
            if not check_due_show_logs(now):
                time.sleep(30)
            continue
        start, _, show = next_show(now)
        log_check = next_log_check(now)
        push_pending()
        if log_check is not None and log_check < start:
            log(f"next is the log check at {log_check.strftime('%A %I:%M %p %Z')}")
            wait_until(log_check)
        else:
            log(f"next is {show.name} at {start.strftime('%A %I:%M %p %Z')}")
            wait_until(start)


def test_show(source: str, seconds: int, log_name: str) -> int:
    now = datetime.now(ZONE)
    show = Show(log_name, now.weekday(), now.hour, now.minute, 0, 0, source)
    run_show(show, now, now + timedelta(seconds=seconds))
    return 0


def test_play(source: str, seconds: int) -> int:
    show = Show(
        "SiriusXMU test" if source == "sirius" else "Hot 97 test",
        0,
        0,
        0,
        0,
        0,
        source,
    )
    player = kitchen_player()
    player_id = player["player_id"]
    log(f"test player {player_label(player)} {player_id}")
    ensure_audible(player_id)
    uri = media_uri(source)
    start_playback(player_id, uri)
    seen = None
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        state, artist, title = now_playing(player_id)
        line = song_line(artist, title)
        log(f"state={state or 'unknown'} title={title!r} artist={artist!r}")
        if line:
            seen = line
            break
        time.sleep(5)
    stop_playback(player_id)
    if seen:
        log(f"test logged {seen}")
        return 0
    log("test heard the player but no song title arrived")
    return 1


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", choices=("sirius", "hot97"))
    parser.add_argument("--seconds", type=int, default=60)
    parser.add_argument("--log-name")
    args = parser.parse_args()
    if args.test and args.log_name:
        raise SystemExit(test_show(args.test, args.seconds, args.log_name))
    if args.test:
        raise SystemExit(test_play(args.test, args.seconds))
    serve()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
