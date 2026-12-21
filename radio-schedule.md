# Kitchen radio schedule

`radio-shows.service` runs [radio/shows.py](radio/shows.py) and starts on boot. The clock is Eastern, `America/New_York`. The server has to be on. At the start of a show the script plays that station on the Music Assistant player **Kitchen speaker** (the Sony SRS-RA3000). At the end it stops that player.

The times below are the play schedule in `radio/shows.py`. Pacific is three hours behind Eastern.

| Station | Show | Eastern | Pacific | Style |
| --- | --- | --- | --- | --- |
| SiriusXMU, ch. 35 | Download 15 | Saturday 6:00–7:00 PM | Saturday 3:00–4:00 PM | indie countdown |
| SiriusXMU, ch. 35 | Complete Control: Aquarium Drunkard | Wednesday 10:00 PM–midnight | Wednesday 7:00–9:00 PM | folk, psych, deep cuts |
| SiriusXMU, ch. 35 | Complete Control: Gorilla vs. Bear | Thursday 10:00 PM–midnight | Thursday 7:00–9:00 PM | indie, electronic |
| Hot 97 | Funk Flex | Saturday 7:00 PM–midnight | Saturday 4:00–9:00 PM | hip-hop |

Saturday at 7:00 PM Eastern the kitchen switches from Download 15 to Funk Flex.

## Logs

During a show the script writes each new artist and title to `radio-logs/MM-DD-YYYY <show>.txt`. The date is the show’s Eastern start date. The filename uses the show name with the colon removed:

- `Download 15`
- `Complete Control Aquarium Drunkard`
- `Complete Control Gorilla vs. Bear`
- `Funk Flex`

When the show ends, that file is committed on `main` and pushed to GitHub. The commit message is the same text as the filename, without `.txt`.

## Log check

At 1:00 AM Eastern after each show, the script checks that show’s log and adds new tracks to the matching Tidal playlist: Download 15, Funk Flex, Complete Control: Aquarium Drunkard, and Complete Control: Gorilla vs. Bear.

| Show | Log check |
| --- | --- |
| Complete Control: Aquarium Drunkard | Thursday 1:00 AM Eastern |
| Complete Control: Gorilla vs. Bear | Friday 1:00 AM Eastern |
| Download 15 | Sunday 1:00 AM Eastern |
| Funk Flex | Sunday 1:00 AM Eastern |

Download 15 ends at 7:00 PM Saturday, and Funk Flex is still on until midnight, so both Saturday logs are checked together at 1:00 AM Sunday. A track already on the playlist is left as it is. A missing log, a show that never started, a log with no song titles, and a title with no Tidal match are written to `journalctl -u radio-shows.service`.
