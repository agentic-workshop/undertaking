# Undertaking 3× shallow pan sweep

Five routes start on separate cold boots. Down and Up taps take columns 4, 10 and 17 from row 0 to row 9 and back. Right and Left taps take rows 0 and 4 across all 20 columns and back. Once the route starts, each action uses a single D-pad direction and releases it after the ROM samples the press. The replay captures 31 LCD frames per tap. It uses public pad input and read-only observations.

The first useful response is the full destination reticle or a four-corner directional lean whose movement matches the native pixels. Completion requires the expected camera scroll and all four reticle corners at the destination. Field visibility requires a nonuniform mine field, active LCD and visible gauges at y128. The sweep checks every scanline for split scroll or window positioning and counts the exposed and matching pixels of each final reticle stamp, including at the viewport edges. The native retest measures retained terrain overlap on its original western fixture. [Native visual retest](README.md)

## Selected candidate

ROM SHA-256 `bf573055ddc419e936ced9e4620ebae33ea2172a2ef222be44f3e7c70334524e`  
Symbols SHA-256 `9f47032836cd639ea2aeccedae80f5e0a8bf735879a3b36a882e493e98d7d292`

All 130 taps produced useful LCD feedback on frame 3. All 86 camera pans completed in five to eight frames, including the 12 that crossed a relief boundary. Across 4,030 post-press frames, the mine and gauges stayed visible at y128 and scanline scroll never split. All 520 destination reticle stamps were fully visible and pixel-exact, including at the field edges. [Measurements and pad trace](surface-final/surface-sweep.json) · [Western and shaft frames](surface-final/surface-witness-1.png) · [Eastern frames](surface-final/surface-witness-2.png)

In 120 trials that varied the press timing relative to the game's update loop, feedback appeared by frame 4 and the destination by frame 8. [Input-phase timing](../timing/direct-phases.json)

The camera and destination reticle appear first, with the skyline relief updated separately during idle rendering. The completion measurement records the camera and reticle. In 258 comparisons between the first destination and the next three LCD frames at the same camera, at most 160 of 20,480 field pixels changed by more than one level in any CGB color channel.

| Camera pan | West x4 | Shaft x10 | East x17 |
| --- | ---: | ---: | ---: |
| Down, y0 to y16 | 5 | 6 | 6 |
| Down, y16 to y40 | 5 | 6 | 6 |
| Up, y48 to y24 | 6 | 7 | 7 |
| Up, y24 to y0 | 6 | 7 | 7 |

| Observation | Player 01 baseline | Intermediate | Selected candidate |
| --- | ---: | ---: | ---: |
| Taps with visible feedback by frame 6 | 72 of 130 | 130 of 130 | 130 of 130 |
| Camera pans complete by frame 8 | 59 of 86 | 72 of 86 | 86 of 86 |
| Uniform mine-field frames | 315 | 0 | 0 |
| Longest continuous uniform field | 20 frames | 0 frames | 0 frames |

## Player 01 baseline

The archived Player 01 ROM produced 315 uniform field frames across 19 of the 130 taps. The 12 moves in the selected candidate table took 18 to 23 frames on the flashed cartridge. Its relief changes at 16 px intervals through camera y112. [Baseline cartridge identity](../../undertaking-zoom/hardware/player-01-flash.json) · [Measurements and pad trace](surface-player01/surface-sweep.json)

## Intermediate capped-relief build

ROM SHA-256 `dba378b3e17a14e30afa507ebdc5c6cadd9c74bbb9f87e10e2fd0d695b2a999a`  
Symbols SHA-256 `4c0a54c3cad2d3cc50a06c4f0a3d4f3ed2cea6f531456326a1b8fb17fcc5fcd4`

All 130 taps produced useful LCD feedback on frame 3. Across 86 camera pans, 72 completed by frame 8. All 520 final reticle stamps matched their expected pixels and were fully inside the field. Across 4,030 post-press LCD frames, zero lost the field or gauges and zero showed a split scanline scroll. [Measurements and pad trace](surface-provisional/surface-sweep.json) · [Western and shaft relief frames](surface-provisional/surface-witness-1.png) · [Eastern relief frames](surface-provisional/surface-witness-2.png)

In the same 258 comparisons, at most 160 of 20,480 field pixels changed by more than one level in any CGB color channel. The largest raw RGB changes followed existing outlines or entire sky bands during lighting updates.

| Camera pan | West x4 | Shaft x10 | East x17 |
| --- | ---: | ---: | ---: |
| Down, y0 to y16 | 9 | 9 | 9 |
| Down, y16 to y40 | 9 | 9 | 10 |
| Up, y48 to y24 | 9 | 10 | 10 |
| Up, y24 to y0 | 10 | 11 | 10 |

Every relief-changing tap took nine to 11 frames to complete. Two other moves took nine frames. One was the shaft Down tap from camera y64 to y88. The other was the skyline Right tap from camera x224 to x248.

## Reproduce

Use the repository root, the project's ModRetro Python interpreter and a new output directory. Supply the cartridge and symbol hashes from the exact build record. The replay uses the selected candidate's relief boundaries at 16 px and 32 px. For another projection, pass `--relief-boundary` once for each boundary in camera pixels.

```sh
replay_python="$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/pyboy-venv/bin/python"
"$replay_python" acceptance/undertaking-zoom-fix/visual/replay_surface.py \
  --rom "$rom" --expected-sha256 "$rom_sha256" \
  --expected-noi-sha256 "$noi_sha256" --out /tmp/undertaking-surface-sweep
```
