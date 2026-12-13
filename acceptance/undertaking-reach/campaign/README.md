# The White Stair campaign

## Watch the approach to Mount Orra

[Watch The Salt Line](../release/69e50c3b/the-salt-line.mp4?raw=1)
for a silent run from Nine Bells to the election in Saint Orra. The film
stops outside Mount Orra, before the confrontation. The MP4 is 5.43 MiB
and runs for 86.75 seconds.

Look for the railway survey at 0:27, the freight charter at 0:37 and the
gas lamps at 0:48. The Council star lights up at 0:52. At 1:19 the House
counts its votes.

To [rebuild the film](film.py) after running
[the campaign test](#reproduce-the-route), use the same
Python environment with Pillow, FFmpeg with libx264, ffprobe and URW Base
35 OpenType fonts. From the repository root, run

```sh
python3 -B acceptance/undertaking-reach/campaign/film.py --out /tmp/salt-line
```

On systems other than Debian, pass `--fonts` with the folder containing
`P052-Roman.otf`, `P052-BoldItalic.otf` and `NimbusSans-Bold.otf`.
The script replays both boots on the recorded ROM without symbols. It checks
all 51 photographs and both battery hashes before encoding. The 160 × 144
LCD fills a 960 × 864 window at six times its native size, with captions
outside it. The edit holds selected frames to let you read the terms.
The H.264 encoder uses CRF 20 and 24 fps. The companion JSON identifies the
ROM, each source frame and its RGB hash, the edit timings and the video hash.

## Full route

On deed `51A7` neither starting pit supplies Salt. The [controller run](capital.py)
builds its own supply line, wins a seat at Council and carries three offerings
up Mount Orra. Spoilers follow for **The Warden**.

| Shift | What happened on this deed |
| --- | --- |
| 0–9 | Take Lady Vale’s growth note after the lift accident. Repair Nine Bells, hire a steward and lease Red Abbey. Arrive in Saint Orra with $73. |
| 9–10 | Borrow $48 against $56 due. On the regional map, open Saint Orra at G9 and choose **Plot a line from here**. Sign the $47 petition at White Stair, K14. The train covers seven hexes in one shift. The road takes four. |
| 11–14 | Ride out, survey White Stair for one Salt, sign the $20 freight charter and return by train. The first delivery is due on shift 15. |
| 15–20 | Wait three shifts. The line earns $3 in fares while the bank collects $12. Work the quay for three shifts at $9 each. With the pit remittances the House reaches $137. |
| 20–22 | Lease the Glassworks at C4. Put Miss Finch in charge. Claim Ash Avenue at B4 for $13, fund gas lamps with $6 and one Cinder, then take Swan Quay at C5 for $11. Two earning sides and one service light the Council star at B5. Press **A+B** to check the boundary on the plan. |
| 22 | Save and power down. Load the signed journal on a fresh boot. The House still has $61, $4 due, four Salt, the railway, its standing order and both blocks. |
| 23–25 | Canvass the Glassworks and settle the last instalment. Study twice at the College. Make Glass, Coil, Tonic, Seal, Glass, Coil and Glass, in that order. After the seven crafts the House has $6 left. |
| 26–33 | Work the quay for eight shifts as the city grows. The House now has $117 to put the pits back in order and acquire two more workshops. |
| 34–42 | Reopen Red Abbey and Nine Bells for $22 total. Return to town, work one shift and lease Physic Row and Engine Hall. Canvass until support in each ward reaches 3/5. Repair the Glassworks and stand for Lord Provost with a Seal and two working pits on record. The bond is $0. |
| 43–45 | Offer Glass, Coil and Seal in turn to the Moth Queen. The mountain sleeps. |

## What the investments bought

- The line earned **$36 in fares** by shift 45, $11 short of the track cost.
  It also saved six shifts on the round trip and carried eleven Salt. The
  workshops used the survey sample and three deliveries to make Glass and
  Tonic, leaving eight Salt in store. The House never traded at the Exchange.
- The Council privilege cut six canvasses from $80 to **$56**. The
  Glassworks reported $5 gross per shift when the House signed its journal.
- The final cash book shows **$266 on hand** from $784 in receipts,
  including advances, and $518 in expenses. The House ended with five
  titles, one living officer and no outstanding bank debt.

## Reproduce the route

From the repository root with the campaign toolchain and PyBoy installed, run

```sh
make -C mine campaign-player
python3 -B acceptance/undertaking-reach/campaign/capital.py
```

The test sends pad presses and carries the cartridge’s 8 KiB battery file
between boots. It checks the ledger after every order, compares the signed
books after loading and verifies that the ending leaves the save intact.
In `mine/build/campaign/playtest/capital/`, `capital.json` contains both
pad recordings, the ledger and hashes of the ROM and symbols. The
`opening/` and `election/` folders contain 51 native 160 × 144 screens.
Compare `opening/town.png` with `election/city-expanded.png` to see the
same Exchange neighbourhood on shifts 9 and 36.
