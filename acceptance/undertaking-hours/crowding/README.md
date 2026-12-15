# ONO-190 · Missing equipment in crowded mine views

Both archived cartridges reproduce two losses on deed `51A7` using controller input from cold boot. At 1×, ten of sixteen paid surface turret bodies disappear after the scanline fills. At 3×, a cart replaces the entire background cell of a healthy running drill until it clears the site. The surface turrets in the measured 3× viewport keep their full bodies.

| Cartridge | Surface pressure | Cart crossing at `(7,8)` | Replay evidence |
| --- | --- | --- | --- |
| Pit Books `6de07564`, signed v5 control | Tick 72, 14 OAM objects, 10 per scanline | Tick 153, drill restored at 155 | [v5 results](v5/results.json) |
| Undertaking Trials `4367a4aa`, v6, all five terms signed | Tick 72, 13 OAM objects, 10 per scanline | Tick 148, drill restored at 150 | [v6 results](v6/results.json) |

The ROMs and their matching symbols are the [signed Pit Books control](../../undertaking-trials/control/README.md) and the [archived Undertaking Trials kit](../../undertaking-trials/release/README.md). The replay tooling came from checkout `3902f10043fa7409f666064af6b754d1652be435`. The v6 terms screen was signed on the pad with mask 31.

## Surface row at 1× and 3×

Take the Growth Note, do paid work, deposit the proceeds at Nine Bells and place sixteen $16 turrets on surface row 4. First place two controls at columns `5` and `14`. Then place the remaining turrets in the order recorded by the driver. Keep the reticle at `(3,4)` for the captures.

- At 1×, the machine registry and world building map contain all sixteen turrets. Each has 14 HP. Six bodies reach OAM. The tiles and actual LCD show only the foundations at columns `0, 6, 7, 9, 12, 13, 15, 17, 18, 19`. The reticle, crane, cage, truck and first six turret bodies fill all ten entries on scanlines 32–39. The whole frame uses only 13 or 14 of the 40 OAM slots. [Sparse 1×](v6/surface-sparse-1x.png) · [Dense 1×](v6/surface-dense-1x.png)
- The 3× dense viewport contains six complete turret cells at columns `0–5`, including column `0`, whose body is missing at 1×. Each of the six uses the same full nine-tile background depiction as the sparse control at column `5`. No turret requires OAM in this view. The partial cell at column `6` and off-camera columns were outside that full-cell comparison. [Sparse 3×](v6/surface-sparse-3x.png) · [Dense 3×](v6/surface-dense-3x.png)

The overview renderer spends row slots on the cursor and freight before it walks the machine registry. The detail renderer composes permanent equipment into the background. [Overview object order](../../../mine/src/render.c) · [Detail actor composition](../../../mine/campaign/actors.c)

## Working drill and crossing cart

The second cold start develops the East and West freight lines, extends the shaft to 12 and installs defences. Extend the West gallery to `(5,8)` so its empty outbound cart passes through the starter drill at `(7,8)`. Observe the same cart at `(8,8)`, while it shares `(7,8)`, and after it reaches `(6,8)`. The starter drill stays registered on the same rail pad, at 12 HP, powered and in its running phase for all three samples.

- At 1×, the cart and drill occupy the same OAM position. Lower OAM slot priority gives the cart 32 visible pixels. The drill retains 13 of the 37 visible pixels from the clear frame. [Before 1×](v6/gallery-before-1x.png) · [Crossing 1×](v6/gallery-crossing-1x.png) · [After 1×](v6/gallery-after-1x.png)
- At 3×, the overlap cell matches all nine decoded background tiles and all 576 LCD pixels of the same cart at `(6,8)`. No object stamp enters the target cell. In v6, 367 pixels change from the clear drill cell. None of the pixels whose colors distinguish the clear drill from the cart survive the crossing. OAM peaks at three entries per scanline. When the cart moves to `(6,8)`, the drill’s original tile patterns and attributes return without a build or repair order. [Before 3×](v6/gallery-before-3x.png) · [Crossing 3×](v6/gallery-crossing-3x.png) · [After 3×](v6/gallery-after-3x.png)

The cart writes its cell after stations in the 3× composition pass. Raising the OAM quota would leave this replacement mechanism in place. [Detail actor composition](../../../mine/campaign/actors.c)

## Reproduce

Use PyBoy 2.9.0 and Pillow in a Python environment. Run from the repository root. The isolated source export uses the exact saved ROMs and symbols for both editions.

```sh
scratch=$(mktemp -d)
git archive 3902f10 mine \
  acceptance/undertaking-pit-books/release/6de07564/undertaking.gbc \
  acceptance/undertaking-pit-books/release/6de07564/undertaking.noi \
  acceptance/undertaking-trials/release/Undertaking-Trials-4367a4aa.gbc \
  acceptance/undertaking-trials/release/Undertaking-Trials-4367a4aa.noi |
  tar -x -C "$scratch"
mkdir -p "$scratch/mine/build/campaign" "$scratch/mine/build/campaign-trial"
for ext in gbc noi; do
  cp "$scratch/acceptance/undertaking-pit-books/release/6de07564/undertaking.$ext" \
     "$scratch/mine/build/campaign/undertaking.$ext"
  cp "$scratch/acceptance/undertaking-trials/release/Undertaking-Trials-4367a4aa.$ext" \
     "$scratch/mine/build/campaign-trial/undertaking.$ext"
done
replay=acceptance/undertaking-hours/crowding/replay.py
python3 -B "$replay" --mine "$scratch/mine" --edition v5 --out "$scratch/v5"
python3 -B "$replay" --mine "$scratch/mine" --edition v6 --out "$scratch/v6"
```

Each scale pair requires identical simulation and world hashes. The replay reads the CGB tile numbers, attributes and patterns and decodes OAM scanline eligibility, transparency and priority. It checks every pixel in the measured cells against the following native 160 × 144 LCD frame. The results retain four-frame pad presses with LCD frame indices, paid orders, machine and cart records, scanline counts and image hashes. All world and simulation changes use the pad.

Use `--expect visible` to reject the fixture when a replay still loses the reference turret bodies or fails to retain any distinguishing drill pixels during the crossing. This check failed on the archived trial as expected, with a byte-identical results file. `--expect measure` records the observations without those verdict assertions. Both modes expect compatible campaign symbols, controls and art. The probe was run on PyBoy. The future House of Hours cartridge remains to be checked with these scenes.
