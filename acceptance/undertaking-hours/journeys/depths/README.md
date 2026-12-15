# The cavern watch

Nine Bells resumes at shift 66, three quarters into the shift. Inez Shaw has a heavy drill cutting the eastern copper cavern and a staffed sentry across the shaft. The House has $274, the pit till holds $54, and the bunker holds 32 sacks. Three waves have passed. The first giant fungus is due in 58 field ticks.

![A giant pink fungus at the bottom of the shaft beside the sentry. The lit copper gallery runs to the right.](cavern-watch.png)

## Play from the signed book

Open **The cavern watch** in the offline field book. For a manual import, use **Guide & journal**, **Import .sav**, then **Open copy & restart** with `depths/book.sav` and its matching ROM. Choose **Enter** and **Resume the House**.

1. At Nine Bells choose **Take command**. The reticle starts at column 10, depth 4. Tap **Right** once. Hold **Down** until the lower HUD shows depth 24, or tap **Down** twenty times with a release between taps.
2. Press **Select**, choose **ZOOM TO 3X**, then press **A**. The sentry is to the left of the shaft, and the copper cavern is to the right.
3. Wait about 20 seconds in the field to see the giant arrive and engage the sentry. In the native replay the sentry repelled it, kept 5 of 14 HP, and the lift stayed at 20 HP.
4. To widen the western gallery, move three cells left from the watch position to column 8 at depth 24. Press **A**, choose **TUNNEL**, and confirm the $4 quote. Drainage I permits the cut. The next wet cells are still visible to the left.

Press **B** from the field to return to Nine Bells. **Hands, rigs and coal** opens the crew book. Press **Right** for **Stations** and scroll to the heavy drill and tower at depth 24. The browser maps **A** to **Z**, **B** to **X**, **Select** to **Shift**, and **Start** to **Enter**.

## Replay evidence

The route resumes the signed `gallery` book from deed `51A7`. The owner earns the House funds, studies Extraction I, Gunnery I and Drainage I, buys coal and temporarily relieves the working crew so transfers stay in the pit till. Fifteen field orders cost $124. Three shaft orders reach depth 24, where the deed opens a copper chamber. The new rail connects a heavy drill to the lift. A lit drainage cut provides the sentry site. After three natural waves, the owner replenishes coal, reposts the copper drill and pays $6 to repair the sentry before signing.

- [Posted deep stations](restored-roster.png) shows the heavy drill and sentry after the third wave. [Sentry repair quote](sentry-repair-quote.png) shows the cost of restoring the watch.
- [Copper face](copper-face.png) shows the connected heavy drill under three lamps. The eastern cave wall and copper seam are visible in the native 3× view.
- [Wet face cut](west-cut.png) shows the western gallery after the cold player approves the $4 field order.

The cold replay verifies the original tower, drill, roster, fuel, shaft and wave timer before entering the field. Extraction grows from 187 to 191 before the giant capture. By the time the sentry repels it, six more units have gone out through freight. The game then accepts the wet cut. The original 8 KiB v7 battery is byte-identical at the end of the visit.

Run [play_depths.py](play_depths.py) with the matching ROM and symbol sidecar. The output directory must already hold `gallery/book.sav` and `gallery/trace.json` from the signed gallery replay.

```sh
python3 -B acceptance/undertaking-hours/journeys/depths/play_depths.py OUT --rom /path/to/undertaking.gbc
```

| Stage | Inputs | Frames | Result |
| --- | ---: | ---: | --- |
| `depths` | 585 | 18,624 | Signed before the giant. |
| `depths-check` | 81 | 3,121 | Cold boot, giant repelled, $4 wet cut completed. |

- PyBoy 2.9.0
- ROM SHA-256 `86c5c497f01b946d5b39ee0e35de7b0fed2066b6bded3c5b54560a8a0689aae3`
- Signed book SHA-256 `234403d2bd4a03e8f23313e598936d381bfdc1ffcdf728b8e79ee52457bda2d0`
