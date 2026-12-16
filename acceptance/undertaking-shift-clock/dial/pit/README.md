# Shift dial in the pit

The live Hours pit shows the 24 × 24 dial at screen position (136, 4). It moves to (136, 104) when the reticle approaches the upper position. Both positions clear Mine Command. The two gauge rows stay at scanlines 128–143. The dial uses the CGB Window and shares the scanline interrupt with the sky palette. The dial consumes three Window rows and nine reserved bank 1 patterns. At shifts 1 through 99, the field bell copies one prepacked numeral tile from ROM. Wider numbers and a counter wrap refresh the three numeral tiles. The whole dial reloads when the pit returns from the House.

| Overview | Detail with Mine Command | Live rollover |
| --- | --- | --- |
| ![Overview with dial](captures/overview-upper.png) | ![Detail with the dial below the panel](captures/detail-panel.png) | ![Detail after Shift 1 begins](captures/detail-rollover.png) |

The released Clock Edition `546c5bca` passed the [four-district sky comparison](sky.json) against First Shift `185fe5a6`. The pad-only replay checked the dial, all eight meters, and unobstructed reticle ink. It observed the dial on every sampled frame of the 20-frame and 13-frame lens switches. At tick 106 the canonical shift advanced from 0 to 1. The new dial also appeared on return to 1×. [Capture hashes and scene state](captures/replay.json)

## Earlier engineering controls

The pit-only candidate `38c8d3ea` passed six Hours field suites and all 35 strict pacing cases in PyBoy 2.9.0. Its worst tick interval was 24 LCD frames and its latest reticle response was five. The busiest frame used 33 objects and met the limit of ten objects on a scanline. A second pacing run checked the dial and meter positions on all 7,195 sampled frames. [Qualification summary](verification.json)

The prequalification sky replay found zero sky scanline mismatches and identical 3× images outside the dial at matching simulation ticks. It also found that refreshing the numeral at a live rollover raised the maximum interval by one LCD frame in three phases.

The optimized D-derived candidate `dd23f6c3` matched the rollover intervals of both approved First Shift `185fe5a6` and candidate 09 `2aee0694`. All four districts measured 18, 17, 17, and 17 LCD frames at the four observed rollovers. D measured 18 frames at each. The optimized candidate passed the dial replay, six Hours field suites and all 35 strict pacing cases. It kept the paired sky pixels and the non-rollover timing measured on D. [Rollover comparison](rollover-timing.json)

A controlled PyBoy probe checked both lenses through 9→10, wider shifts, and the 65535→0 wrap. It verified the full dial patterns, the correct WRAM bank after rendering, and the dial and meter scanlines. It also paused in Mine Command with a field bell due, then verified the refresh on dismissal and a full repaint when returning from the House at quarter three.

Run from the workspace root with a PyBoy Python environment. The baseline needs its adjacent .noi file.

```sh
make -C mine PYTHON="$PYTHON" campaign-hours-check
"$PYTHON" -B acceptance/undertaking-shift-clock/dial/pit/replay.py --out "$DIAL_OUT"
"$PYTHON" -B acceptance/undertaking-shift-clock/dial/pit/sky.py \
  --baseline "$BASELINE_ROM" --rom mine/build/campaign-hours/undertaking.gbc --out "$SKY_OUT"
"$PYTHON" -B acceptance/undertaking-hours/qualification/pacing/replay.py \
  --rom mine/build/campaign-hours/undertaking.gbc --out "$PACING_OUT" --suite all --strict
"$PYTHON" -B acceptance/undertaking-hours/qualification/native/run.py \
  --out "$FIELD_OUT" field actors machines density strata crews
```
