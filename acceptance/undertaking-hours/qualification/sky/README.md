# Hours sky and weather replay

ONO-205 compared the Hours VBlank D-pad release change and the follow-up book build against the preceding Hours cartridge. The pad route signs and opens a home pit for each deed, holds and releases horizontal directions in daylight, scrolls into the mine and back, and opens Mine Command on the same LCD frame as a direction release. It crosses all four lighting boundaries and runs the A+B lens chord in both directions in each phase.

| Cartridge | SHA-256 |
| --- | --- |
| Candidate 09 | `2aee0694c6c21b2b1744412b5a5b05eceda72eddf9f735134c61f5a8d5c8d704` |
| Candidate 10 | `1ae0bf3dbeaec4002843e4179d8427dbf75aa72125532336432124e3b307905f` |
| Candidate 11 | `86c5c497f01b946d5b39ee0e35de7b0fed2066b6bded3c5b54560a8a0689aae3` |

## What the replay measures

The test reads the linked RGB555 tables and checks the adjacent color steps, including the end of the day. It locates background palette 6's gradient color using the CGB scanout camera and both frame-start VRAM planes. It removes Window coverage and opaque pixels of the OBJ entries selected for each scanline. It checks lines with at least 12 eligible pixels and flags a line when fewer than 75% match the weather color for that band. A single step applies to all checked lines of a frame. The search spans up to two steps on either side of the live clock estimate to allow for subframe and palette publication timing.

The four home deeds select scarlet `51A7`, aurora `11A7`, violet `D1A7` and copper `91A7`. The 1× route observed clear sky in bands 0–5, including scroll origins `$00`, `$08` and `$10`. The camera crossed `$18` and `$20` before the sky left view at `$28`. The test confirmed that LYC disabled below daylight and rearmed at line 3 on return to the top. The native Mine Command title decoded from VRAM and the clock stayed paused during the 12-frame open-panel observation.

## PyBoy 2.9.0 results

| Check | Candidate 09 | Candidate 10 | Candidate 11 |
| --- | ---: | ---: | ---: |
| Eligible 1× LCD frames | 16,984 | 16,980 | 16,980 |
| Eligible 1× scanlines | 388,968 | 388,876 | 388,876 |
| Eligible 3× scanlines | 4,224 | 4,224 | 4,224 |
| Lines below the color match threshold | 0 | 0 | 0 |
| Worst active tick interval during scrolling, LCD frames | 19 | 19 | 19 |
| Worst active tick interval through a lighting fade, LCD frames | 18 | 18 | 18 |
| Mine Command open / close, LCD frames | 12 / 5 | 12 / 5 | 12 / 5 |
| Lens transition to 3× / to 1×, LCD frames | 20–21 / 14 | 20–21 / 14 | 20–21 / 14 |

The linked palette tables matched byte for byte. All 64 paired 3× LCD frames matched Candidate 09 in each comparison. The two later cartridges spent one fewer eligible LCD frame on each scroll route. Physical display and controller timing remain open. [Results](results.json)

### Scanline 55 composition check

The first version of the probe read OAM after VBlank had cleared three OBJ entries from the completed scene. Their visible pixels remained in the LCD buffer. The Candidate 11 scarlet frame at tick 132 used frame-start OBJ tiles 29, 30 and 33 on line 55. Their 2bpp row bytes were `$0201`, `$00FF` and `$8000`, with the vertical flip applied when selecting the third tile's row. The diagnostic recovered live OBJ palette 6 from a read-only PyBoy save-state dump. Decoding those patterns and colors predicted each of the 11 observed pixels at x=30–40, with nine pixels at `$2D0D` and two at `$1C86`. The BG tile IDs, attributes and pattern bytes were stable in the same area. The replay now takes its OAM and VRAM snapshot before scanout, preserving transparent regions for weather checks. [Composition data](results.json) · [Native scarlet night frame](scarlet-night-3x.png)

## Reproduce

Run from the repository root in a Python environment with PyBoy 2.9, NumPy and Pillow. Keep a linked `mine/build/campaign-hours/undertaking.noi` in the checkout for the shared campaign harness. Supply each exact ROM with its same-stem `.noi`. Use an empty output directory. The replay writes its pad inputs, linked hashes, sampled lines, timing distributions and first mismatch PNGs under that directory. It returns a nonzero exit status for regression or an incomplete route.

```sh
python3 -B acceptance/undertaking-hours/qualification/sky/replay.py \
  --baseline "${HOURS_BASELINE_DIR}/undertaking.gbc" \
  --rom mine/build/campaign-hours/undertaking.gbc \
  --out /tmp/hours-sky
```

The [legacy weather replay](../../../../mine/campaign/weather_test.py) starts through a camera harness that expects the legacy campaign art table. The Hours runs stopped at that preflight. This replay uses the Hours opening and live tile data for its observations.
