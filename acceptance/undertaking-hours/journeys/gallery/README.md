# Nine Bells working gallery

The signed shift 31 book resumes at Nine Bells with Inez Shaw, $36 in the House, $76 in the pit till and 31 sacks in the bunker. Four hands are posted to the two ore drills, the coal drill and the tower. The coal face still has four units when the cold 3× view opens.

**Native LCD caption**

Nine Bells, shift 31. The ore workings at depth 8 overlook Inez Shaw’s coal gallery and its staffed tower at depth 12.

## Play from the checkpoint

Load `gallery/book.sav` with the matching ROM. In the offline player, open **Guide & journal**, choose **Import .sav**, then **Open copy & restart**. Choose **Enter**, then **Resume the House**. At Nine Bells, select **Take command**. Tap left once and down six times, releasing the direction between taps. Press **Select** to open **MINE COMMAND**, select **ZOOM TO 3X** and press **A**. The reticle is at column 9, depth 10. Both working levels are visible. The browser maps **A** to **Z**, **B** to **X**, **Select** to **Shift** and **Start** to **Enter**.

- Press **B** in the field to return to Nine Bells. Open **Hands, rigs and coal** and press **Right** for **Stations**. All four posts are marked **Posted**.
- Press **Left** for **Crew**, then open **Fuel locker**. The **Bunker register** shows the coal reserve. **Buy coal x4** or **Buy coal x12** quotes a delivery. **Hew coal by hand** is available while coal remains at the staffed face.
- To add operating money, open **Mine works** and sign **Send to pit $24**. Press **Start** in the books and choose **Save to cartridge** to sign a new entry.

## Native evidence

The replay resumes the shift 2 `commission` book from deed `51A7`. Shaw’s signed Fuel plan sank the shaft and built the west coal rig at `(8, 12)` for $31. The player relieved that post while raising field funds, bought coal, settled payroll arrears and used the pit till to cut, light and rail the east gallery for an ore drill at `(12, 8)`. The player also lit and railed the west drill pad and fitted the tower at `(9, 12)`. The final roster and fuel deliveries precede the shift 31 signature.

In the cold replay, the v7 book showed the same House ledger and all four posts. The 3× field resumed with steam, six installed machines and a sound lift. Over 40 further field ticks the extraction counter rose from 48 to 52 and the coal face fell from four units to two. The cold replay left the signed battery byte-identical.

Both revised visits hold each pan direction for four frames and release it for at least four frames before the next button, including Select. This pace applies to the final overview pan. The revised working capture is one field tick later, with the same ledger, roster, coal reserve and steam service. The extra elapsed time changes the signed battery hash.

Run [play_gallery.py](play_gallery.py) with matching v7 ancestor output under `OUT/commission/`, containing `book.sav` and `trace.json`. Keep the `deed` ancestor and each route’s PNGs beside the traces for parity replay.

```sh
python3 -B acceptance/undertaking-hours/journeys/gallery/play_gallery.py OUT --rom /path/to/undertaking.gbc
```

- `gallery` records 296 pad inputs over 4,505 frames, 8 LCD captures and the signed `book.sav`. `shaw-fuel-order.png`, `posted-hands.png` and `signed-gallery.png` show the paid work, stations and signature.
- `gallery-check` records a fresh boot and 28 pad inputs over 1,375 frames. `cold-gallery.png` is the 160 × 144 LCD for the checkpoint. `cold-posts.png` confirms the roster after the working visit.
- PyBoy 2.9 and candidate09 ROM SHA-256 `2aee0694c6c21b2b1744412b5a5b05eceda72eddf9f735134c61f5a8d5c8d704`. Signed book SHA-256 `bd7ab94d472bd1379639bdce068b13af80d5fecd57a9e7c4f6068debe0f22cdb`.

## Chromium replay

The original working visit used gaps of one or two released frames on the overview pan. Chromium showed the working gallery one row too high. Omitting one Down press in PyBoy reproduced the Chromium LCD pixel for pixel in RGB555, with the reticle at column 9, depth 9. The original cold visit and signed journal still matched.

At the revised cadence, Chromium replayed 324 pad inputs over 5,880 frames. All 12 LCDs matched PyBoy at the recorded frames. The comparison matched 8,126 signed bytes and both full battery images.

## Distributed cartridge

The release `86c5c497` replays the working gallery in 4,507 frames and the cold check in 1,375, with the same shift 31 battery as candidate 09 above. The [posted hands](posted-hands.png), [working gallery](working-gallery.png) and [cold view](cold-gallery.png) are from this release. All 12 browser captures matched at the recorded frames.

The [original rapid pan](../../qualification/pulse/README.md) now also reaches the correct row. The foreground handles new presses. During a busy 1× redraw, a VBlank poll remembers a released direction so that the next press can register. There is no need to time ordinary taps to a four-frame gap.
