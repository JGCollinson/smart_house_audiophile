# Home server

This PC is the headless Ubuntu server for Plex, Music Assistant, and a local LLM. The hostname is `242test1`. Service URLs and start commands are in [compose/README.md](compose/README.md). Room players are in [players.md](players.md).

The Seagate IronWolf holds the media library. Home Assistant OS runs as a virtual machine on this machine.

## The machine

- Gigabyte [H97N-WIFI](https://www.gigabyte.com/Motherboard/GA-H97N-WIFI-rev-10) mini-ITX, BIOS F8, one PCIe slot, four SATA ports
- Intel i5-4590 (4 cores, 2014). [Music Assistant’s install notes](https://www.music-assistant.io/installation/) support Intel CPUs up to about 10 years old, and say CPUs up to about 15 years old may still work. This chip is in that middle band. Music Assistant is running on it.
- 16 GB DDR3 (2×8 GB). Both slots are full, and 16 GB is the board maximum. System memory only installs in those two slots. A USB stick is storage. zram (about 7.5 GB) stretches that 16 GB. The LLM stays in GPU memory, and Plex plus Music Assistant together sit in a few gigabytes.
- Zotac RTX 3060, 12 GB, power cap 170 W. On this headless install the card idled near 19 W. The same card drew 31 W while driving the 1440p desktop. This card is the Plex transcoder (NVENC, including HEVC, which the Haswell iGPU cannot do) and the LLM device. An 8B model fits with room for long context. A 14B Q4 model fits at a shorter context. A dense 32B model does not fit.
- Samsung 860 QVO 1 TB, about 836 GB free. This is the boot disk: OS, Plex database, transcode temp, and model files. A 14B model is about 9 GB, so the SSD is large enough.
- Onboard Intel I217-V, MAC `1C:1B:0D:6E:51:20`, interface `eno1`, bridged as `br0` at `192.168.86.29`. This is the server port. The wireless interface is down. Gigabit is already enough. No network card to buy.

Parts that stay as they are: the 16 GB of RAM, the RTX 3060, the i5-4590, the 1 TB SSD, and the onboard Intel Ethernet. A second 8 TB IronWolf is the backup disk when one is wanted. The board has three free SATA ports after the first IronWolf, so it can be added later without a controller card.

## Power

The GPU idle reading on this headless install is about 19 W. The rest is a planning range for the box with the hard drive spun down when idle.

- Headless idle target: 40–60 W
- GPU alone at idle on this install: about 19 W. The same card drew 31 W while driving the 1440p desktop.
- A local-LLM session peaks near 200–250 W and only while a chat is generating. An hour of that is a few cents. Idle time is the electric bill

Annual energy is `watts / 1000 × 24 × 365 × your $/kWh`.

- 50 W at $0.12 / kWh is about $53 / year
- 50 W at $0.16 / kWh is about $70 / year
- 50 W at $0.20 / kWh is about $88 / year
- 50 W at $0.30 / kWh is about $131 / year

A second 7200 RPM drive left spinning adds roughly 6–8 W, about $8–14 / year at $0.16 / kWh. The IronWolf spindown service (`hdparm-spindown-sda.service`) parks `/dev/sda` after about 30 minutes idle.

In an outage the PC drops with the power and comes back when utility power returns, when the BIOS is set to power on after AC loss. Docker restarts Plex and Ollama, and the Home Assistant VM is set to start on boot.

## The drive

**$280.99.** The drive is installed.

[Seagate IronWolf 8 TB ST8000VN004 at Office Depot](https://www.officedepot.com/a/products/8178125/Seagate-IronWolf-ST8000VN004-8-TB-Hard/). 3.5-inch, SATA 6 Gb/s, CMR, 7200 RPM, 256 MB cache, 3-year warranty. Seagate is a storage company. The disk is local, and Seagate cannot read what is stored on it. Office Depot (The ODP Corporation) is the seller.

It is `/dev/sda`, about 7.3 TB, NTFS, mounted at `/mnt/media` (about 153 GB used). Leave that filesystem as NTFS.

## Remote power

No extra hardware. The PC stays plugged in with the power-supply switch on. Off means a software shutdown: the board still feeds the Intel network chip a watt or two of standby power, which is what lets a packet turn it back on.

The Ethernet cable is on the Intel I217-V (`eno1`, `1C:1B:0D:6E:51:20`), bridged as `br0`. That is the port the BIOS can wake. Linux sets wake-on-magic-packet on `eno1` at every boot.

BIOS for that port:

- ErP disabled, so standby power still reaches the network chip
- PME / wake on LAN enabled
- Restore on AC power loss set to power on

Those BIOS values, and a wake from another computer, are still to be confirmed.

Power off from the other computer, on the home network: SSH in and run `sudo systemctl poweroff`. That flushes the IronWolf and shuts down cleanly. SSH stays on the LAN, with a key. The SSH port stays closed to the internet.

Power on from the other computer, on the same LAN: send a Wake-on-LAN magic packet to `1C:1B:0D:6E:51:20`. A magic packet has no password, so it is only used on the home network. UDP port 9 is not forwarded on the router.

From outside the house, the path is a VPN into the home network, or a Wake-on-LAN button the router already has, then the same SSH command and the same magic packet. The router is already on when this PC is off.

If Linux is frozen, SSH cannot shut it down. That case is the front power button.

## Services

Home Assistant OS is the libvirt virtual machine `haos`: 2 vCPUs, 4 GB RAM, disk `/var/lib/libvirt/images/haos.qcow2`, bridged to `br0`. Open [http://192.168.86.57/](http://192.168.86.57/). Music Assistant is the Home Assistant app, also at [http://192.168.86.57:8095](http://192.168.86.57:8095). Players have to be on this same flat network.

Plex is [http://192.168.86.29:32400/web](http://192.168.86.29:32400/web). It is claimed. The library files are on the IronWolf at `/mnt/media/library` (`/data/library` in the container). Add that folder as a library in the Plex web UI, and turn on hardware acceleration under Settings → Transcoder. The database and transcode temp stay on the SSD. The 3060 stays on the host for Plex and Ollama.

Ollama is [http://192.168.86.29:11434](http://192.168.86.29:11434). The installed model is `llama3.1:8b`. A 14B Q4 model fits on this card when that quality is wanted.

Start and stop commands are in [compose/README.md](compose/README.md).

## Kitchen radio shows

`radio-shows.service` runs [radio/shows.py](radio/shows.py) as `username` and starts on boot. It uses the Eastern clock, `America/New_York`. The server has to be on. At the start of a show it plays that station on the Music Assistant player **Kitchen speaker** (the Sony SRS-RA3000). At the end it stops that player.

| Station | Show | Eastern | Pacific | Style |
| --- | --- | --- | --- | --- |
| SiriusXMU, ch. 35 | Download 15 | Saturday 6:00–7:00 PM | Saturday 3:00–4:00 PM | indie countdown |
| SiriusXMU, ch. 35 | Complete Control: Aquarium Drunkard | Wednesday 10:00 PM–midnight | Wednesday 7:00–9:00 PM | folk, psych, deep cuts |
| SiriusXMU, ch. 35 | Complete Control: Gorilla vs. Bear | Thursday 10:00 PM–midnight | Thursday 7:00–9:00 PM | indie, electronic |
| Hot 97 | Funk Flex | Saturday 7:00 PM–midnight | Saturday 4:00–9:00 PM | hip-hop |

Saturday at 7:00 PM Eastern the kitchen switches from Download 15 to Funk Flex.

During a show the script writes each new artist and title to `radio-logs/MM-DD-YYYY <show>.txt`. The date is the show’s Eastern start date. When the show ends, that file is committed on `main` and pushed to GitHub. The commit message is the same text as the filename, without `.txt`.

Every Friday at noon Eastern, the script takes the newest log for each show and adds tracks to the matching Tidal playlist: Download 15, Funk Flex, Complete Control: Aquarium Drunkard, and Complete Control: Gorilla vs. Bear. A track already on the playlist is left as it is. A title with no Tidal match is left off the playlist, and the reason is in `journalctl -u radio-shows.service`.

## Leveling the players

[Loudness analysis](https://www.music-assistant.io/audio-analysis/loudness-analysis/) measures each track and holds playback near −14 LUFS. That target is under Settings → System → Streams → Queue Playback, and it is one number for the whole server. Speaker type and where the speaker sits are outside that measurement. Live radio is rarely measured, so a station stays at the loudness the stream arrives with.

A decibel meter supplies the room reading. Each player already has two controls that take it:

- Maximum Volume, in the player settings with **Show advanced settings** on. The slider still reads 0–100. 100 is the loudest command Music Assistant sends to that player.
- DSP Gain, from −15 dB to +15 dB. [DSP](https://www.music-assistant.io/dsp/) uses Gain to bring a louder or quieter player in line with the others, and the shift applies across the slider. Grouped playback keeps each player’s DSP for Universal groups and for AirPlay, Squeezelite, and Sendspin. Maximum Volume still limits the command sent to that player.

Measure at the seat, with C-weighting and a slow response. Use one album track that has already been played, with volume normalization left on, so each speaker receives the same tone. Play one player at a time. Write down the reading at slider 100 and at slider 50.

The reference is the quietest speaker that is still loud enough at 100, or a ceiling chosen for the seat, such as 75 dB.

On each louder player:

1. Lower Maximum Volume until slider 100 matches the reference at the seat.
2. Measure slider 50 again. When it is still off, add a Gain filter and cut the louder player until the middle matches. Stay inside ±15 dB. A larger gap is finished with Maximum Volume.
3. Leave the reference player at Maximum Volume 100 and Gain 0. Gain cannot add more than 15 dB. A boost can clip, so a Safety Limiter goes after the Gain filter when Gain is raised.

Repeat the readings when a speaker moves.
