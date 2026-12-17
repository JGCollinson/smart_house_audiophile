# Room players

The office speaker is the listening-room speaker. Vinyl reaches it from the CAST PRO-1. Tidal reaches it from a Pi running piCorePlayer, once that Pi is in Music Assistant. A second Pi drives the CRT. That Pi runs Raspberry Pi OS. piCorePlayer is the audio image.

The turntable’s line-level output goes into the CAST PRO-1 analog input. Music Assistant plays that source on the player named below. Tidal Max comes into the same Music Assistant and out to a Pi. The Pi’s DAC hat feeds the speaker’s analog input. The display Pi opens Music Assistant in a browser on the CRT.

The office Chromecast is the vinyl target until the listening-room Pi shows up in Music Assistant. Players after that are Pis.

## Vinyl on the office speaker

The CAST PRO-1 hears the turntable and starts playback on itself. The office speaker stays quiet until Music Assistant plays that line-in on the office speaker.

[Apollo’s line-in guide](https://wiki.apolloautomation.com/products/castpro1/additional-info/analog-in/) is the reference for the firmware and the menu names.

On the CAST PRO-1 device page in Home Assistant:

1. Confirm the firmware is **26.12.5.4 or newer**. Line-in auto-play ships on the beta channel until that build is the stable one. Older firmware can show a live input with auto-play still absent.
2. Turn **Line In Signal Detection** on.
3. Set **Line In Streaming** to **Lossless** when the CAST PRO-1 is on Ethernet or a strong Wi-Fi signal. Lossless is the capture the jack makes: 48 kHz, 16-bit, about 1.5 Mbps. Compressed is Opus at about 128 kbps. This input is the record. Tidal’s hi-res FLAC is the Pi in the next section.
4. Leave the CAST PRO-1 player idle. It listens for the line-in while nothing else is playing on it.

In Music Assistant:

5. Open **Settings → Players**, then the CAST PRO-1.
6. Set **Automatically play line-in on** to the office Chromecast.

Drop the needle with that Chromecast idle. Playback starts on its own within a few seconds, and stops about a minute after the record goes quiet. When the record was already spinning at the moment detection was turned on, pause the deck for a few seconds and start it again. A source that was already playing does not trip the start.

Those few seconds are the Chromecast waking and opening a cast session. After the listening-room Pi is in Music Assistant, set **Automatically play line-in on** to that Pi. The CAST PRO-1 stays the source. A Squeezelite player stays connected, so the start skips the cast handshake.

[Vinyl Listener](https://github.com/Thrasher2020/vinyl_listener) names the track. The CAST PRO-1 carries the audio. Vinyl Listener needs its own USB line input: a Y-split from the preamp feeds the CAST PRO-1 and a USB interface into Home Assistant. Identification sends a fingerprint to Shazam, falls back to ACRCloud, and asks Apple for artwork. That audio leaves the house. Install it after the office speaker starts on its own, and only if the CRT should show the title and the art.

## The CRT

The [eBay listing](https://www.ebay.com/itm/900137342163) is a used 3M MicroTouch **41-9117-112**: 15-inch CRT, VGA, 1280×1024, 5-wire resistive touch, serial controller. The listing is about $300 plus shipping, with no returns, and the set is about 28 lb.

Before paying, ask the seller for three things:

- A photo of the rear ports
- A picture of the set powered on, with a VGA image
- Confirmation that the power supply, the VGA cable, and the serial cable are in the box

Keep the tube off the turntable shelf. The magnetic field and the 60 Hz field from the tube couple into a phono cartridge and into unshielded preamp cables.

The display Pi runs Raspberry Pi OS.

- An active HDMI-to-VGA adapter, set to 1280×1024 at 60 Hz.
- An FTDI USB-to-serial adapter on the DB9. Run `inputattach -mtouch` on that port. Many of these controllers never become a pointer. The picture still works. A mouse runs the page until the serial driver attaches.
- Chromium in kiosk mode, opened on the Music Assistant page or on a Home Assistant dashboard of the players, using the LAN address. The page is served in the house.

The 4:3 tube is the music controller. Widescreen film stays on the living-room player.

## Tidal on a Pi

Music Assistant is the server. Add the **Squeezelite** player provider. Point piCorePlayer at that machine. A second media server on the network would take the player.

In piCorePlayer, set the Squeezelite server to the Home Assistant LAN address. The VirtualBox notes in [readme.md](readme.md) have that address at `192.168.86.27`. Use the address that answers now. In Music Assistant, set **Settings → System → Streams → Published IP** to that same LAN address. With any other address there, the player shows a moving progress bar and stays silent.

Leave the Tidal provider on **Max** (up to 24-bit, 192 kHz FLAC). On the new player:

- Output codec **FLAC**
- Flow mode off

Open the audio pipeline on one 16-bit, 44.1 kHz track and one known 24-bit, 192 kHz track. The output rate matches the track. The house loudness target of −14 LUFS, under Settings → System → Streams → Queue Playback, rewrites the sample values. On this listening-room player, set volume normalization to measurement only so the rate and the bits stay with the file. Read both tracks in the pipeline before trusting the DAC.

### Listening room, the Pi 3

Read the board. A Pi 3 Model B radio is 2.4 GHz. A Pi 3 Model B+ radio is 2.4 GHz and 5 GHz. Use 5 GHz when the board has it.

One [HiFiBerry DAC2 Pro](https://www.pishop.us/product/hifiberry-dac2-pro/). PiShop lists it at $73.75. The RCA jacks go into the listening-room amp’s analog input. In piCorePlayer’s audio list, choose the HiFiBerry DAC+ / DAC2 entry. The DAC plays 192 kHz, 24-bit. It has no network of its own. HiFiBerry is a Swiss company and holds no audio.

Play a 24-bit, 192 kHz Tidal track for twenty minutes on this Pi. A Chromecast session of the same track is a different test: Tidal sends 16-bit, 44.1 kHz FLAC when the cast device has no hi-res path, and Music Assistant’s Cast output tops out at 96 kHz on devices that accept hi-res.

### The other three rooms

Each of those speakers has an analog input. Each new board is a line out into that input. The speaker’s own amp stays.

Buy the first of these for the room with the weakest Wi-Fi, and run the same twenty-minute 24/192 track there.

- [Pi Zero 2 W with header](https://www.pishop.us/product/raspberry-pi-zero-2w-with-headers). PiShop lists it at $20.75. It was out of stock when this was written. The header has to be on the board. The radio is 2.4 GHz.
- [HiFiBerry DAC+ Zero](https://www.pishop.us/product/hifiberry-dac-zero/). PiShop lists it at $32.45. It plays 192 kHz, 24-bit, and it is the hat that fits this board.

The Zero 2 W decodes 24/192 FLAC. The quad 1 GHz CPU is enough for that decode. A dropout on this board is the 2.4 GHz radio stalling. CD quality and 24/96 sit comfortably on that radio. 24/192 needs a clean 2.4 GHz path. Turn Wi-Fi power save off in piCorePlayer before the test.

The room stays clean for the whole twenty minutes: buy two more Zero 2 W boards and two more DAC+ Zero hats for the remaining rooms.

The track drops out: those rooms get a Pi 4. A Pi 4 has 5 GHz. Squeezelite is fine on the 2 GB model. Buy those after this room has finished the test, so a dropout here stays one board.

Each player gets its own 5 V supply. A weak supply clicks through the DAC. When the listening-room Pi is in Music Assistant, set **Automatically play line-in on** to that player.

Tidal is the catalogue for this path. TIDAL is owned by Block, Inc., a US company. Playback requests and listening history sit with them, and they can produce that account history without this machine. Music already on the IronWolf plays through the same Music Assistant and the same Pi, and that path never asks Tidal. The Pi and the DAC keep the audio on the LAN after Music Assistant has received the stream.

## Sources

- [CAST PRO-1 line-in](https://wiki.apolloautomation.com/products/castpro1/additional-info/analog-in/)
- [Music Assistant Squeezelite](https://www.music-assistant.io/player-support/squeezelite/)
- [Music Assistant Tidal](https://www.music-assistant.io/music-providers/tidal/)
- [Tidal HiRes FLAC](https://support.tidal.com/hc/en-us/articles/17412130162961-HiRes-FLAC-audio)
- [HiFiBerry DAC2 Pro at PiShop](https://www.pishop.us/product/hifiberry-dac2-pro/)
- [HiFiBerry DAC+ Zero at PiShop](https://www.pishop.us/product/hifiberry-dac-zero/)
- [Pi Zero 2 W with header at PiShop](https://www.pishop.us/product/raspberry-pi-zero-2w-with-headers)
- [3M MicroTouch listing](https://www.ebay.com/itm/900137342163)
- [Vinyl Listener](https://github.com/Thrasher2020/vinyl_listener)
