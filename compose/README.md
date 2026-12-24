# Homeserver services

Plex runs in Docker on the host so it can use the RTX 3060.
Home Assistant OS runs as a virtual machine on the LAN bridge `br0`.
Music Assistant is the Home Assistant app inside that VM.

The host is `242test1` at `192.168.86.29` on `br0`.

| Service | URL | Where it runs |
| --- | --- | --- |
| Home Assistant | http://192.168.86.57/ | HAOS VM `haos`, 2 vCPU, 4 GB RAM, disk `/var/lib/libvirt/images/haos.qcow2` |
| Music Assistant | Inside Home Assistant (also http://192.168.86.57:8095) | App `Music Assistant` 2.10.16 |
| Plex | http://192.168.86.29:32400/web | Docker on the host, GPU |
| Calibre | http://192.168.86.29:8083 | `calibre-server` on the host. Library `/var/lib/homeserver/calibre-library` |
| Calibre login proxy | http://192.168.86.29:8084 | HTML login in front of Calibre, for Home Assistant |

The owner account for this Home Assistant install is `josef`. The password is in `/var/lib/homeserver/ha-owner.cred` on the server (root-only).

The Calibre library login is `josef`. The password is in `/var/lib/homeserver/calibre-owner.cred` on the server (root-only). Direct Calibre stays on port 8083. The HTML login proxy is on port 8084.

## Library

The IronWolf stays NTFS at `/mnt/media`. Do not reformat it.
Plex sees it at `/data/library`.
Home Assistant mounts the same tree read-only as a Samba share named `library` (usage: media), so Music Assistant sees it under the media folder `/media/library`.

## Host stack

```bash
cd ~/smart_house_audiophile/compose
docker compose up -d
```

Plex is claimed. In the web UI, add the library at `/data/library`. In Settings → Transcoder, turn on hardware acceleration.

## Calibre

Calibre 9.21 is installed from the official Linux binary in `/opt/calibre`. The content server runs as `calibre-server.service` and starts on boot.

The library lives on the SSD at `/var/lib/homeserver/calibre-library`, because Calibre’s `metadata.db` is SQLite and the IronWolf is NTFS.

Add a book while the server is running:

```bash
sudo cat /var/lib/homeserver/calibre-owner.cred
calibredb --with-library='http://127.0.0.1:8083/#calibre-library' --username=josef --password='PASSWORD' add /path/to/book.epub
```

Drop incoming files in `/var/lib/homeserver/calibre-inbox` if you want a holding folder first.

```bash
sudo systemctl status calibre-server
sudo systemctl restart calibre-server
sudo systemctl status calibre-proxy
sudo systemctl restart calibre-proxy
```

Home Assistant cannot show Calibre’s browser password prompt inside a webpage panel. Point that panel, or a Books button, at `http://192.168.86.29:8084`. The proxy shows a normal username and password form, then forwards the session to Calibre. Port 8083 stays password-protected.

## Home Assistant VM

```bash
sudo virsh start haos
sudo virsh shutdown haos
```

The VM is set to start on boot. It is bridged to the Intel port, so players on the LAN can see Music Assistant.

## Notes

- Wake-on-LAN MAC: `1C:1B:0D:6E:51:20` (`eno1` / `br0`). Linux sets magic-packet wake on `eno1` at boot. On the BIOS, set ErP to Disabled, PME / wake on LAN to Enabled, and AC BACK to Always On. Those BIOS values, and a wake from another computer, are still to be confirmed.
- Keep SSH, Home Assistant, Plex, Calibre, and the Calibre login proxy on the LAN. Do not forward port 22, 8083, 8084, or UDP port 9.
- The 3060 stays on the host for Plex.
