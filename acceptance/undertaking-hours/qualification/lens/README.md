# 3× lens timing

Each 3× simulation tick previously reclassified terrain on rows within the shaft even when the row had no animated machinery or freight. House of Hours now keeps terrain roles until the row changes, the lift cable crosses it, or machinery or freight occupies or leaves that row. Water, copper and foxfire retain their separate animation checks. The machine row cache adds one fixed WRAM byte.

## Native emulation results

The control was Hours candidate 04. The comparison build was a scratch link with the row cache change, using PyBoy 2.9.0 and seed `51A7`. Of 35 measured field cases, the control had three intervals above the 24-frame limit. The comparison build had zero. The first visible 3× reticle response took at most three LCD frames in both builds. Maximum 1× tick intervals and reticle response were identical for each route.

| 3× controller route | Control max tick interval | Row cache max tick interval |
| --- | ---: | ---: |
| 24 machines, three posted hands, fueled yard, loaded wagon, two giants and regular fungus | 25 frames | 24 frames |
| Naturally spawned wave at depth 24 | 25 frames | 22 frames |
| Aquifer and cavern | 24 frames | 20 frames |
| Deep foxfire | 19 frames | 20 frames |

The paid registry check witnessed all 24 placements in both cartridges and produced 11 byte-identical PNGs across 1× and 3×. All 141 matching-tick observations of worker or terrain patterns agreed. The dedicated density and machine replays also passed, including the wagon crossing a staffed drill, the paid hand inlay, the shaft cable, and retirement. See the [comparison data](comparison.json) and [first control timing exception](mixed-threats-3x-camera-first-tick-over-24.png).

The cage fixture parks an idle cage at row 6 just before the 16-bit clock wraps. It returns the cage to row 5 and verifies that native row 6 recovers the earlier tile and attribute fingerprint within the same camera publication. See the [fixture](cage.py), [result](cage.json), [occupied row](cage-occupied.png) and [restored row](cage-departed.png).

The optimized link uses 16,117 bytes in renderer bank 7 and has 267 bytes free there. The lowest sampled stack pointer was `$DE95`, 1,173 bytes above the zoom cache, and the busiest scanline selected 10 objects. Early broad PyBoy tracing attached breakpoints to ROM data and caused a false missing-body observation. The measurements here use the corrected [instruction-only pacing replay](../pacing/replay.py). Physical LCD and timing evidence require a hardware run.

## Reproduction

Run from the repository root with the qualified GBDK toolchain and PyBoy environment. Put the control ROM and matching `.noi` together and run the pacing command against each build. A nonzero strict result is expected on the control. The replay retains measurements and the first failing frame.

```sh
make -j2 -C mine campaign-hours-rom campaign-hours-check
python -B acceptance/undertaking-hours/qualification/pacing/replay.py \
  --rom mine/build/campaign-hours/undertaking.gbc --out /tmp/ono-pacing --strict
python -B acceptance/undertaking-hours/qualification/lens/cage.py \
  --mine mine --out /tmp/ono-cage
python -B acceptance/undertaking-hours/machines/replay.py \
  --mine mine --out /tmp/ono-machines
mkdir -p /tmp/ono-density
python -B acceptance/undertaking-hours/density/replay.py \
  --mine mine --out /tmp/ono-density
```
