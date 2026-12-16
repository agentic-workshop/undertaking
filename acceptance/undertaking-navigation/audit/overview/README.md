# ONO-289 overview pacing

Moving within an unchanged 1× viewport retains the terrain and animated plant rows. The renderer still updates objects, speech and the HUD. When a horizontal move coincides with a simulation tick, the visible reticle can move on the previous sprite frame while the renderer builds the new scene. Its scanline stays the same. The full render still publishes the settled view, and an active speech bubble keeps the reticle on that full path.

| Crowded camera replay | Baseline | Qualified ROM |
| --- | ---: | ---: |
| 1× longest tick interval, LCD frames | 25 | 21 |
| 1× longest reticle response, LCD frames | 6 | 4 |
| 1× tilemap stores | 720 | 320 |
| 3× longest tick interval, LCD frames | 24 | 24 |
| 3× longest reticle response, LCD frames | 3 | 3 |

The first change, which retained the plant rows, cut the 1× tick interval to 21 frames. It also moved one Right press onto a simulation tick. That press took seven frames to reach the LCD. With the reticle update, the same press appeared in four frames and the full scene still settled in six.

Two strict runs of ROM `d3d2c755` produced identical reports and trace contents. All 35 pacing scenarios met the 24-frame tick and six-frame visible response limits. The 17 joined encounter cases, the integrated controls at both scales, the plant pixel checks and four directional hand-response pixel checks passed on that ROM. Bank 1 uses 16,340 of 16,384 bytes. Fixed WRAM ends at `$CFFA` in both builds. [Measured results](observations.json)

From the repository root, use PyBoy 2.9.0 and a linked Hours cartridge with its adjacent `.noi`. Set `MINE` to the cartridge's source checkout, including its Python replay tools and generated campaign assets. Use a fresh output directory for each run.

```sh
ROM="$MINE/build/campaign-hours/undertaking.gbc"
python3 -B acceptance/undertaking-navigation/warnings/pacing.py \
  --rom "$ROM" --mine-source "$MINE" --out "$OUT/pacing" --suite all --strict
python3 -B acceptance/undertaking-navigation/response/integration/replay.py \
  --rom "$ROM" --out "$OUT/encounters"
python3 -B acceptance/undertaking-navigation/field/input/replay.py \
  --rom "$ROM" --out "$OUT/controls" --integrated
python3 -B acceptance/undertaking-navigation/plant/replay.py \
  --mine "$MINE" --out "$OUT/plant"
python3 -B acceptance/undertaking-navigation/response/animation/replay.py \
  --mine "$MINE" --out "$OUT/animation"
```
