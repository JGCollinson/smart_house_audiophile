# Install Ubuntu Server

Ubuntu Server 26.04.1 goes on the Samsung SSD. The Seagate IronWolf keeps the library. The installer is already on the OWC Envoy.

Disks in the installer:

| Disk | Size | What to do |
| --- | --- | --- |
| Samsung SSD 860 QVO | about 1 TB | Install Ubuntu here. This erases Windows. |
| Seagate ST8000VN004 | about 8 TB, label Media | Leave it alone. |
| OWC Envoy | about 234 GB | This is the installer. Do not install onto it. |

The network cable is in the motherboard Intel Ethernet port. That port is `1C:1B:0D:6E:51:20`.

## Before the restart

1. Wait until the copy onto `M:` has finished. Restarting stops that copy.
2. Leave the OWC Envoy plugged in.
3. Leave the network cable in the Intel port on the motherboard.

## BIOS

4. Restart the PC.
5. Tap Delete until the Gigabyte BIOS opens.
6. Open Power Management.
7. Set ErP to Disabled.
8. Set PME event wake / wake on LAN to Enabled.
9. Set AC BACK to Always On.
10. If Peripherals has an onboard wireless option, disable it. Leave onboard LAN enabled.
11. Press F10 and confirm Save & Exit. The PC restarts.

## Boot the installer

12. Tap F12 until the boot menu opens.
13. Choose the entry that starts with `UEFI` and names the OWC Envoy.
14. Wait for the Ubuntu Server installer.

## Installer screens

15. Language: English. Continue.
16. Keyboard: your layout. Done.
17. Type of install: Ubuntu Server. Continue. There is no desktop on this choice.
18. Network: the Intel Ethernet connection already has an address. Done. Do not join Wi-Fi.
19. Proxy: leave the address empty. Done.
20. Mirror: accept the default archive mirror. Done.
21. Storage: choose Use an entire disk.
22. Select the disk named Samsung SSD 860 QVO, about 1 TB.
23. Leave encryption off. A disk password would stop the PC from coming back on its own after a power cut.
24. Done.
25. Read the storage summary. The Samsung is the only disk being formatted. The Seagate ST8000VN004 is not in the format list.
26. Confirm the storage summary.
27. Profile: enter your name, the server name, a username, and a password. The server name can be `homeserver`.
28. Ubuntu Pro: Skip for now.
29. SSH: check Install OpenSSH server. Leave “Import SSH identity” on No. Done.
30. Featured server snaps: select nothing. Done.
31. Wait for the install to finish.
32. When it says to reboot, unplug the OWC Envoy, then press Enter.

## First boot

33. The PC boots from the Samsung.
34. Sign in with the username and password from step 27.
35. The address on the Intel port is the address you use for SSH from the other computer.
