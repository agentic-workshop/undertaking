# Nine Bells directional release sweep

The working gallery trace loads the commission journal and replays the paid work through Take command. The check stops before changing to 3×. It begins each trial with the reticle at column 10, depth 4 in the active 1× field. Each trial holds Left once and Down six times, for four LCD frames per press. It checks one and four released frames between presses, at consecutive offsets from the original Left press. Every successful trial ends at column 9, depth 10.

Run from the project root with Node.js and a Python environment containing PyBoy. Each ROM needs its matching `.noi` file beside it. Use [the original rapid input trace](original-gallery.json) with the commission battery from the [journey archive](../../journeys/journals.zip). The [baseline procedure](../controls/README.md) supplies the earlier ROM and exact commands.

```sh
python3 -B acceptance/undertaking-hours/qualification/pulse/check.py \
  --rom /path/to/candidate/undertaking.gbc \
  --baseline /path/to/baseline/undertaking.gbc \
  --trace acceptance/undertaking-hours/qualification/pulse/original-gallery.json \
  --book /path/to/journeys/commission/book.sav \
  --runtime SignalLostResearchStation/build/web/js \
  --phases 38 \
  --output /path/to/pulse.json
```

The report gives the ROM, trace and battery hashes, per-phase reticle moves and published field ticks. The program exits with status 1 if the candidate misses any trial and accepts misses in the optional baseline for comparison. The Binjgb runner uses the project's existing local WASM and advances 70,224 emulator clocks between input updates. The PyBoy runner uses the same digital input schedule. This check measures emulation of the recorded 1× scene. It does not establish a worst-case sampling interval, test Chromium input delivery or provide hardware evidence.

## Dense 1× yard

The PyBoy run buys and staffs 24 machines through the native action menus. The
fixture seeds the purse, three threats and one freight cart, then lets the real
simulation draw a tick. The probe restores the resulting emulator state for
each phase and presses Down six times. Every successful trial moves from (7, 8)
to (7, 14). Use a built Hours checkout for the shared cartridge drivers.

```sh
python3 -B acceptance/undertaking-hours/qualification/pulse/dense.py \
  --mine mine \
  --rom /path/to/candidate/undertaking.gbc \
  --baseline /path/to/baseline/undertaking.gbc \
  --phases 24 \
  --out /path/to/dense.json
```

## Held directions and diagonals

The continuous hold reuses the gallery prefix. It holds Down for 74 frames
after the first Left, compares each reticle step with the baseline in both
emulators and reports any differences in movement frames.

```sh
python3 -B acceptance/undertaking-hours/qualification/pulse/hold.py \
  --rom /path/to/candidate/undertaking.gbc \
  --baseline /path/to/baseline/undertaking.gbc \
  --trace acceptance/undertaking-hours/qualification/pulse/original-gallery.json \
  --book /path/to/journeys/commission/book.sav \
  --runtime SignalLostResearchStation/build/web/js \
  --out /path/to/hold.json
```

The PyBoy diagonal check sweeps simultaneous Down and Right, adding Right while
Down stays held, re-pressing Down while Right stays held, and the initial delay
and subsequent spacing for continuous diagonal repeat. It uses the HAL listing
from the candidate build to record scanlines at the direction, sky and camera
callbacks.

```sh
python3 -B acceptance/undertaking-hours/qualification/pulse/directions.py \
  --rom /path/to/candidate/undertaking.gbc \
  --trace acceptance/undertaking-hours/qualification/pulse/original-gallery.json \
  --book /path/to/journeys/commission/book.sav \
  --listing mine/build/campaign-hours/obj/hal.lst \
  --out /path/to/directions.json
```

## Distributed cartridge

Native ROM SHA-256 `86c5c497f01b946d5b39ee0e35de7b0fed2066b6bded3c5b54560a8a0689aae3`.
Baseline SHA-256 `2aee0694c6c21b2b1744412b5a5b05eceda72eddf9f735134c61f5a8d5c8d704`.

| Scene | Core | Release | Baseline | Release |
| --- | --- | ---: | ---: | ---: |
| Gallery | Binjgb | 1 frame | 16/38 | 38/38 |
| Gallery | PyBoy | 1 frame | 26/38 | 38/38 |
| Gallery | Binjgb | 4 frames | 38/38 | 38/38 |
| Gallery | PyBoy | 4 frames | 38/38 | 38/38 |
| 24-machine yard | PyBoy | 1 frame | 9/24 | 24/24 |
| 24-machine yard | PyBoy | 4 frames | 24/24 | 24/24 |

Continuous Down movement occurred on identical frames in each core before and
after the change. All four diagonal checks passed 38/38 offsets. PyBoy recorded
armed probe and sky callback starts on LY 144 or 145 and armed camera-latch
starts on LY 146 through 148. These scanline observations cover the scripted
gallery workload.

The separate dense LCD regression correctly rendered 24 machines at both lenses,
with peak OAM use of seven objects per scanline at 1× and eight at 3×. It
preserved the mine state through lens switches and rendered 23 machines after
sale. The native link check passed. The sampler adds one byte of fixed WRAM and
83 bytes of fixed ROM. The assembled armed callback costs 216 CPU clocks,
including the call, or 108 LCD dots in CGB double-speed mode. The scope of that
cost is the sampler. The timing does not include the existing display callback.

The measurements are emulator observations with frame-boundary test input.
They leave physical switch timing, electrical behavior and real-cartridge
operation unverified.

## The original missed press

At depth 9 the browser had lost a Down press. The two saved screens show the [missed position](missed.png) and [intended position](expected.png). During an active 1× redraw the foreground could go three LCD frames between polls. A short release and a second press looked like one held direction. The interrupt now clears held direction bits that were released in the interval. A new press, held repeat and the A+B chord are still processed by the normal input loop. Only the Hours cartridge arms the sampler.

Binjgb on the released cartridge replayed the same [short-gap trace](original-gallery.json) at its original frame times, including the first missed press. The reticle reached (9,10) and the original eight LCD digests and the complete saved image matched PyBoy. See [all eight captures](results/original-cadence.json), [both engines at 38 offsets](results/gallery-vblank.json), [crowded yard](results/dense-vblank.json), [held direction](results/hold-vblank.json) and [diagonal motions](results/directions-vblank.json). The release [crowd result](../final/density/results.json) supersedes the separate single-cartridge [candidate 10 LCD pilot](results/dense-lcd-vblank.json).
