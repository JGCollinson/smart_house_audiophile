# Home server

This PC is the server for Plex, Music Assistant, and a local LLM. It runs headless. Room players are a separate project.

The only purchase is one hard drive. Software setup starts after that drive is installed.

## The machine

- Gigabyte [H97N-WIFI](https://www.gigabyte.com/Motherboard/GA-H97N-WIFI-rev-10) mini-ITX, BIOS F8, one PCIe slot, four SATA ports
- Intel i5-4590 (4 cores, 2014). [Music Assistant’s install notes](https://www.music-assistant.io/installation/) support Intel CPUs up to about 10 years old, and say CPUs up to about 15 years old may still work. This chip is in that middle band. Test Music Assistant on it before considering any other computer.
- 16 GB DDR3 (2×8 GB). Both slots are full, and 16 GB is the board maximum. System memory only installs in those two slots. A USB stick is storage. On a headless Linux install, 16 GB is enough: the LLM stays in GPU memory, and Plex plus Music Assistant together sit in a few gigabytes. During the Linux phase, zram stretches that 16 GB. No memory hardware to buy.
- Zotac RTX 3060, 12 GB, power cap 170 W. Measured at 31 W while driving the 1440p desktop. This card is the Plex transcoder (NVENC, including HEVC, which the Haswell iGPU cannot do) and the LLM device. An 8B model fits with room for long context. A 14B Q4 model fits at a shorter context. A dense 32B model does not fit.
- Samsung 860 QVO 1 TB, about 437 GB free. This stays the boot disk: OS, Plex database, transcode temp, and model files. A 14B model is about 9 GB, so the SSD is large enough.
- Onboard Intel I217-V, MAC `1C:1B:0D:6E:51:20`. This is the server port. The cable moves here from the Realtek link that is up today. Gigabit is already enough. No network card to buy.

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

## After the drive is installed

1. BIOS: restore on AC power loss set to power on. ErP disabled. Wake on LAN enabled. Wireless radio off. The Ethernet cable is on the Intel I217-V. Enable magic-packet wake in Linux, and confirm from the other computer: SSH poweroff, then a magic packet brings it back.
2. Replace Windows 10 Home with a headless Debian or Ubuntu Server install on the existing SSD. Copy off anything that still needs to be kept first. No desktop environment, so the 3060 is not held awake the way it is at 31 W on the desktop. 16 GB is enough for this layout.
3. Plex on the 3060’s hardware encoder. Library on the IronWolf. Database and transcode temp on the SSD. Music Assistant in Docker, with the music library on the IronWolf. Then a local runner (Ollama or llama.cpp) with an 8B model as the default, and a 14B Q4 model when the higher quality at a shorter context is wanted.
