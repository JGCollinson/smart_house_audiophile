# Home server

This PC is the server for Plex, Music Assistant, and a local LLM. The headless install comes later. Room players are in [players.md](players.md). The kitchen radio schedule is in [radio-schedule.md](radio-schedule.md).

The only purchase is one hard drive. Home Assistant is already running on Windows. The drive is for the media library.

## The machine

- Gigabyte [H97N-WIFI](https://www.gigabyte.com/Motherboard/GA-H97N-WIFI-rev-10) mini-ITX, BIOS F8, one PCIe slot, four SATA ports
- Intel i5-4590 (4 cores, 2014). [Music Assistant’s install notes](https://www.music-assistant.io/installation/) support Intel CPUs up to about 10 years old, and say CPUs up to about 15 years old may still work. This chip is in that middle band. The test is Music Assistant on this Windows PC, inside Home Assistant OS, before any other computer is considered.
- 16 GB DDR3 (2×8 GB). Both slots are full, and 16 GB is the board maximum. System memory only installs in those two slots. A USB stick is storage. On a headless Linux install, 16 GB is enough: the LLM stays in GPU memory, and Plex plus Music Assistant together sit in a few gigabytes. During the Linux phase, zram stretches that 16 GB. No memory hardware to buy.
- Zotac RTX 3060, 12 GB, power cap 170 W. Measured at 31 W while driving the 1440p desktop. This card is the Plex transcoder (NVENC, including HEVC, which the Haswell iGPU cannot do) and the LLM device. An 8B model fits with room for long context. A 14B Q4 model fits at a shorter context. A dense 32B model does not fit.
- Samsung 860 QVO 1 TB, about 437 GB free. This stays the boot disk: OS, Plex database, transcode temp, and model files. A 14B model is about 9 GB, so the SSD is large enough.
- Onboard Intel I217-V, MAC `1C:1B:0D:6E:51:20`. This is the server port. Both onboard Ethernet ports are unplugged. The live link is the Intel Wireless-AC 7260. The cable moves to the Intel port when the server is wired. Gigabit is already enough. No network card to buy.

Parts that stay as they are: the 16 GB of RAM, the RTX 3060, the i5-4590, the 1 TB SSD, and the onboard Intel Ethernet. A second 8 TB IronWolf is the backup disk when one is wanted. The board has three free SATA ports after the first IronWolf, so it can be added later without a controller card.

## Power

The GPU reading is measured. The rest is a planning range for a headless box with the monitor removed and the hard drive spun down when idle.

- Headless idle target: 40–60 W
- Desktop as it sits today, GPU alone: 31 W, so the whole PC with the monitor is well above the headless target
- A local-LLM session peaks near 200–250 W and only while a chat is generating. An hour of that is a few cents. Idle time is the electric bill

Annual energy is `watts / 1000 × 24 × 365 × your $/kWh`.

- 50 W at $0.12 / kWh is about $53 / year
- 50 W at $0.16 / kWh is about $70 / year
- 50 W at $0.20 / kWh is about $88 / year
- 50 W at $0.30 / kWh is about $131 / year

A second 7200 RPM drive left spinning adds roughly 6–8 W, about $8–14 / year at $0.16 / kWh. The server spins the media disk down after it has been idle.

In an outage the PC drops with the power and comes back when utility power returns, once the BIOS is set to power on after AC loss. That setting is part of the OS pass below.

## Buy

**$280.99.** One drive.

[Seagate IronWolf 8 TB ST8000VN004 at Office Depot](https://www.officedepot.com/a/products/8178125/Seagate-IronWolf-ST8000VN004-8-TB-Hard/). 3.5-inch, SATA 6 Gb/s, CMR, 7200 RPM, 256 MB cache, 3-year warranty. It plugs into a free SATA port on the H97N-WIFI and uses a normal SATA power connector. Seagate is a storage company. The disk is local, and Seagate cannot read what is stored on it. Office Depot (The ODP Corporation) is the seller. Use a SATA data cable and a SATA power plug already in the case.

Before ordering, confirm all of these in the case. This is a mini-ITX build with the 3060 already in the only slot.

- [ ] A free 3.5-inch bay, with airflow across the drive
- [ ] A spare SATA power connector from the power supply
- [ ] A spare SATA data cable already in the case
- [ ] The wattage printed on the power-supply label. The system already runs this 3060, and one hard drive adds about 8 W, so wattage is not the expected limit. Connector count is.

If there is no 3.5-inch bay, the replacement is a mini-ITX case that clears this 3060 and holds two 3.5-inch drives, roughly $60–90. The media disk is internal SATA so it can spin down and stay attached.

## Remote power

No extra hardware. The PC stays plugged in with the power-supply switch on. Off means a software shutdown: the board still feeds the Intel network chip a watt or two of standby power, which is what lets a packet turn it back on.

The Ethernet cable is on the Intel I217-V (`1C:1B:0D:6E:51:20`). That is the port the BIOS can wake.

BIOS, on the same pass as the Linux install:

- ErP disabled, so standby power still reaches the network chip
- PME / wake on LAN enabled
- Restore on AC power loss set to power on

Power off from the other computer, on the home network: SSH in and run `sudo systemctl poweroff`. That flushes the IronWolf and shuts down cleanly. SSH stays on the LAN, with a key. The SSH port stays closed to the internet.

Power on from the other computer, on the same LAN: send a Wake-on-LAN magic packet to `1C:1B:0D:6E:51:20`. Linux on the server is set with `ethtool` so wake-on-magic-packet survives a reboot. A magic packet has no password, so it is only used on the home network. UDP port 9 is not forwarded on the router.

From outside the house, the path is a VPN into the home network, or a Wake-on-LAN button the router already has, then the same SSH command and the same magic packet. The router is already on when this PC is off.

If Linux is frozen, SSH cannot shut it down. That case is the front power button.

## Home Assistant on Windows

Windows 10 Home stays. Home Assistant OS 18.4 is a virtual machine in [VirtualBox](https://www.virtualbox.org/), which is the hypervisor the [Windows install guide](https://www.home-assistant.io/installation/windows/) uses for this disk image. The virtual machine is local. Oracle ships VirtualBox and does not hold the Home Assistant data.

- Disk: `C:\Users\jgarr\VirtualBox VMs\Home Assistant\haos_ova-18.4.vdi`
- 2 vCPUs and 4 GB RAM. Music Assistant’s notes ask for at least 2 GB, and 4 GB when the machine is also doing other work. EFI is on.
- Bridged to the Intel Wireless-AC 7260. Both Ethernet ports are unplugged, so Wi-Fi is the only live network. This boot came up at `192.168.86.27`. Open [http://homeassistant.local:8123](http://homeassistant.local:8123).
- The virtual machine starts when this Windows user signs in.

Shut it down from PowerShell. This sends the power button, so Home Assistant can flush its disk:

```powershell
& "C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" controlvm "Home Assistant" acpipowerbutton
```

Start it again in the background:

```powershell
& "C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" startvm "Home Assistant" --type headless
```

If that shutdown does not finish, power it off with `controlvm "Home Assistant" poweroff`. The same actions are in the VirtualBox window: select **Home Assistant**, then **Start**, or **Close** and send the shutdown signal.

Onboarding happens in the browser. Music Assistant is then installed from the Home Assistant app store. That app is the supported way to run it on Home Assistant OS, including in a virtual machine, and it is the CPU test for this i5-4590. Players have to be on this same flat network. A cable on the Intel I217-V (`1C:1B:0D:6E:51:20`) is the later bridge, once that port is the one in use.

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

## After the drive is installed

1. BIOS: restore on AC power loss set to power on. ErP disabled. Wake on LAN enabled. Wireless radio off. The Ethernet cable is on the Intel I217-V. Enable magic-packet wake in Linux, and confirm from the other computer: SSH poweroff, then a magic packet brings it back.
2. Replace Windows 10 Home with a headless Debian or Ubuntu Server install on the existing SSD. Copy off anything that still needs to be kept first, including the Home Assistant virtual machine if that install is still the one to keep. No desktop environment, so the 3060 is not held awake the way it is at 31 W on the desktop. 16 GB is enough for this layout.
3. Plex on the 3060’s hardware encoder. Library on the IronWolf. Database and transcode temp on the SSD. Music Assistant in Docker, with the music library on the IronWolf. Then a local runner (Ollama or llama.cpp) with an 8B model as the default, and a 14B Q4 model when the higher quality at a shorter context is wanted.
