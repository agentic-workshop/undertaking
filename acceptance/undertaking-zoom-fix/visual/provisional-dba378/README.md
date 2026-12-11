# Undertaking 3× provisional native visual retest

This is the ONO-053 PyBoy check for the two 3× regressions seen on Player 01. The replay uses the same public pad routes with separate cold starts for each ROM. The baseline is the cartridge with SHA-256 `18b33391c2844767f9f2797799ba3c5711c41ed2264173a4fbb9829c2f7debc1`. [Player 01 flash record](../../../undertaking-zoom/hardware/player-01-flash.json) · [ONO-049 report](../../../undertaking-zoom-qa/README.md)

The intermediate correction passed this replay on provisional ROM `dba378b3e17a14e30afa507ebdc5c6cadd9c74bbb9f87e10e2fd0d695b2a999a` and symbols `4c0a54c3cad2d3cc50a06c4f0a3d4f3ed2cea6f531456326a1b8fb17fcc5fcd4`. [Exact-ROM measurements, pad traces and capture hashes](frames/native-visual.json)

## Motion

![Native western Down tap at matching LCD frame offsets](frames/west-pan-comparison.png)

| Observation | Player 01 baseline | Provisional correction |
| --- | ---: | ---: |
| Emulated pad sampled by the ROM | Frame 1 | Frame 1 |
| First useful LCD feedback | Frame 22, destination | Frame 3, four-corner lean |
| Complete destination | Frame 22 | Frame 7 |
| Uniform mine-field frames during the tap | 18, frames 4–21 | 0 |
| Held diagonal and reversal, visible reticle steps | 15 | 17 |
| Longest observed interval between held steps | 15 frames | 15 frames |
| Cold 3× entry, first complete field and reticle | Frame 23 | Frame 24 |
| Cold 3× entry, uniform field duration | 20 frames | 21 frames |

The four corners move toward the requested cell on frame 3 while the field and gauges match frame 2 outside the sprite ink. On frame 7 the complete reticle returns at the requested scroll, with 99.28% of overlapping field pixels and 98.75% of overlapping subsurface pixels still matching after translation. The retained skyline, settlement foundations and layered strata read clearly in the 160 × 144 frames before, during and after the pan.

The wider surface sweep on the same ROM preserved the field across 130 taps and found 14 ordinary pans that completed in nine to 11 frames. Those cases exceed the eight-frame completion limit. The deliberate cold entry also shows one more uniform frame than the baseline in this route. [Wider surface sweep](../SURFACE-SWEEP.md#intermediate-capped-relief-build)

The west tap begins at (4,6) in 3× and moves Down to (4,7). A useful response requires either a complete directional reticle on the retained field or all four reticle corners at the destination with its expected raster scroll, with terrain and gauges visible. The first useful LCD frame must arrive within six frames of the press. The complete destination must arrive within eight. The gauge band stays at y128. In the overlap with the pre-press field, at least 80% of the RGB pixels and 90% of the subsurface band starting at y48 must still match after aligning the sampled camera. This compares terrain while allowing changed sprite pixels and the intended skyline movement.

The held trial starts at (1,4) and advances 72 LCD frames with Down+Right, 72 with Up+Left, then 16 with the pad released. Its trace records each complete visible reticle step, direction and interval. The intentional cold switch is measured separately against the 28-frame limit.

## Sprite composition

![Eight matched in-game sprite comparisons with native insets](frames/sprite-comparison.png)

| Entity | Baseline compact → hybrid width | Corrected width | Matched tick |
| --- | ---: | ---: | ---: |
| Empty cart | 8 → 24 px | 24 px | 62 |
| Loaded cart | 8 → 24 px | 24 px | 65 |
| Empty lift | 8 → 19 px | 19 px | 80 |
| Loaded lift | 8 → 19 px | 19 px | 89 |
| Worker | 7 → 12 px | 12 px | 92 |
| Fungus | 8 → 20 px | 20 px | 2143 |
| Vine | 7 → 20 px | 20 px | 2144 |
| Ooze | 8 → 23 px | 8 px | 2138 |

At native size the carts have uninterrupted bodies and legible cargo above the rails. The two cage states share centered cable attachments and continuous bars, with the loaded cage carrying its cargo along the bottom. The worker has a single helmet and a complete torso. The fungus and vine retain continuous silhouettes and distinct colors against the shaft. In the crowded paid view, the ooze fits as a complete 8-pixel compact sprite. Its movement and shaft position help distinguish the compact from ice-colored ore.

The baseline has 69 within-tick size changes at fixed anchors. All 1,168 candidate observations in 859 aligned LCD frames used one complete authored form each. The detector found zero unmatched unobscured pixels and zero within-tick form changes at fixed anchors.

The gallery, yard and paid routes cover empty and loaded carts, empty and loaded cages, the worker, fungus, vine and ooze. A witness uses the hardware OAM and banked OBJ patterns sampled immediately before the LCD frame they draw. The replay checks stable scroll and tick and compares each fully visible, isolated logical anchor against the atlas embedded in that ROM. An exact match requires every OAM piece of one authored stamp, with every unobscured pixel matching the resulting LCD. The test requires complete visible witnesses across at least two ticks for each family, rejects mixed or partial forms, and rejects size changes at a fixed anchor within a single tick.

The paired crops preserve the 24 × 24 cell with a native inset and nearest-neighbour enlargement. The widths measure foreground ink in the retained OAM stamp, and every source PNG is a full 160 × 144 LCD image. The replay records when several test subjects share one cell or sit partly outside the field by limiting form classification to isolated, fully visible cells. The core stress replay covers hardware occupancy, clipping, and contested reticle priority. Physical display and controls are recorded separately.

## Reproduce

Run from the repository root with the project's ModRetro Python interpreter and a new output directory. Take both hashes from the candidate build record. Use the build's matching source checkout with `--source-root` if the atlas differs from the workspace.

```sh
replay_python="$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/pyboy-venv/bin/python"
"$replay_python" acceptance/undertaking-zoom-fix/visual/replay_native.py \
  --rom "$rom" --expected-sha256 "$rom_sha256" \
  --expected-noi-sha256 "$noi_sha256" --out /tmp/undertaking-native-visual
```

The runner verifies both ROM and symbol identities before boot. It extracts the archived baseline atlas to a temporary directory. It leaves the baseline evidence and candidate cartridge unchanged.
