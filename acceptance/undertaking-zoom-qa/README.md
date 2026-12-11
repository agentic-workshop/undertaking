# UNDERTAKING 3× playability audit

**Verdict for the flashed build: visual QA failed.** A single D-pad step can erase the visible mine for 18 consecutive LCD frames. Sprites can also show the small representation and fragments of the large representation in the same frame. The effect repeats while the camera is stationary. The SHA-256 of the tested 128 KiB ROM is `18b33391c2844767f9f2797799ba3c5711c41ed2264173a4fbb9829c2f7debc1`. It matches the Player 01 write. The operator observed the symptoms on Chromatic. Frame counts below come from emulator scanout. [Flash receipt](../undertaking-zoom/hardware/player-01-flash.json)

## Reproduce in a new shift

1. Select **New Game** with the default seed. At the surface choose **Select → Up → Down → A**. At the shaft, let a shift run. Watch the lift and the worker beside it. Individual faces change size while the camera stays still.
2. In 3× move from (10,4) west to (4,4), then down to (4,6). Press Down once. Watch the mine behind the reticle and the brass gauges during the following step. In both emulators the gauges remain visible and the entire 160 × 128 mine field has one colour on frames 4 through 21. The game state selects (4,7) on frame 1 in the PyBoy test. [PyBoy trace and frame sequence](refresh/README.md) · [Independent Binjgb canvas trace](browser/field.json)

## Findings

| What the player sees | Evidence and cause | Follow-up |
| --- | --- | --- |
| The mine disappears during ordinary surface movement. | Updating the distant ridge during this one-cell move exceeds the 24-cell overlapping-background queue. The renderer switches to the uniform transition map. The destination appears on frame 22, about 368 ms after the press. The simulation tick stays constant. | [ONO-051, preserve terrain during pans](../../FEATURES/ONO-051-keep-the-mine-visible-during-continuous-3x-camera-movement.md) |
| The first 3× view appears in stages. Held travel is uneven. | On surface entry the field is uniform for 20 frames, terrain and reticle appear on frame 23, and additional sprite pixels appear through frame 33 (about 553 ms). After the initial repeat delay, the tested horizontal surface route advances every 7–10 frames in detail versus 5 in overview. The 3× west-side diagonal reaches 24 frames between visible moves. | [Refresh trials and routes](refresh/README.md) |
| A cart has a hole in its load, a worker appears to have two helmets, and a cage loses its centre bars. | Each scene update initially draws compact objects. Eligible idle passes append large pieces but suppress whole 8 × 8 pieces wherever the compact would overlap. At shaft tick 4 the same cage goes from compact to mixed at LCD frame 229; its worker follows at 233. The reconstructed loaded cart matches all 168 sampled object-ink pixels on the LCD. | [ONO-050, stable single sprites](../../FEATURES/ONO-050-give-each-3x-mine-object-a-single-stable-sprite.md) · [Native crops beside the authored art](art-review/freight-and-crew.png) |
| An operating drill has two bodies; an upgraded drill can look like the starter. | At (7,8) the background already contains a full drill. A separate machine sprite is painted over it. Both inspected LCD crops matched a reconstruction of all 576 pixels. At two purchased heavy drills the exposed background matched the regular drill silhouette. | [ONO-052, equipment art and cues](../../FEATURES/ONO-052-correct-3x-equipment-silhouettes-and-gameplay-cues.md) · [Starter drill and sprite layers](layers/starter-drill-layers.png) · [Heavy-drill comparison](art-review/heavy-drill.png) |

The pad remains usable during these tests. In the paid fixture, the site menu was readable at frame 10, the Mine Office at frame 8, and the reticle returned on frame 3 after dismissal. All 2,107 sampled PyBoy frames kept the HUD at y=128; none turned off the LCD. The earlier qualification establishes the hardware limits and economics it measured. Its initial-response check could count the uniform transition screen as feedback. Its settled screenshots also paired some freshly written object entries with pixels from the preceding scanout. Those checks missed both reported defects. [Timing evidence](refresh/README.md) · [Object and scanout evidence](sprites/README.md)

[Full-size sprite art review and annotated native crops](art-review/README.md) · [Qualification criteria for a correction](../../gates/MINE-ZOOM.md#moving-field-and-sprite-regressions-after-ono-048)

## Repair trials

Both isolated patches were built and tested. I also reran the same [two-check regression](verify_candidate.py) independently on the flashed ROM and each trial. The baseline fails both checks. Each trial passes the check for its own defect and still fails the other. [Exact candidate identities and comparison](comparison.json)

- **Single sprite per entity.** In the retained trial, all 1,123 classified object stamps were complete full or compact shapes across 266 LCD frames. It passed the opening pad route and the coverage gates. One of 24 crowded vertical-pan phases took 7 frames to respond against the 6-frame limit. The drill background also still contains its own machine. [Sprite patch, measurements and reproduction](trials/sprites/README.md)
- **Keep the previous mine visible during panning.** The western Down tap went from 18 uniform frames to zero, with matching destination pixels. It took 15 frames to present the new site against the 8-frame pan target. Cold zoom entry is a separate redraw and still masks the field. [Pan patch and measured limits](trials/surface-pan/result.json)

The three repair lanes remain open. [ONO-053](../../FEATURES/ONO-053-qualify-the-corrected-3x-view-in-motion-and-on-chromatic.md) covers qualifying the combined result on Player 01. This audit preserved the installed cartridge and browser ROM.

## Reproduction tools

From the repository root, use the local ModRetro PyBoy environment and Node. The probes run separate emulator instances and send normal pad events.

```sh
py="$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/pyboy-venv/bin/python"
"$py" acceptance/undertaking-zoom-qa/refresh/probe.py --out /tmp/undertaking-refresh --mode both
"$py" acceptance/undertaking-zoom-qa/sprites/replay-sprites.py --out /tmp/undertaking-sprites
"$py" acceptance/undertaking-zoom-qa/layers/inspect_drill.py --out /tmp/undertaking-drill
node acceptance/undertaking-zoom-qa/browser/replay.mjs --out /tmp/undertaking-browser-field.json
```

The frame timings cover the named routes and the exact shipped ROM. A physical retest of a corrected candidate should repeat the western tap, hold Down through a gallery, watch a loaded cart transfer through the cage, and examine a running heavy drill at native display size. Record physical boot, buttons, scene and reviewer separately from the emulator captures.

## Check a correction

Give the candidate’s ROM and matching GBDK symbols to [the native visual check](verify_candidate.py). Use the SHA-256 values recorded with that build. The command uses the same PyBoy interpreter as the probes above.

```sh
"$py" acceptance/undertaking-zoom-qa/verify_candidate.py \
  --rom "$rom" --expected-sha256 "$rom_sha256" \
  --expected-noi-sha256 "$noi_sha256" --out /tmp/undertaking-candidate-visual
```

The output directory must be new. Use `--noi "$noi"` if the symbols are stored separately, and `--source-root "$candidate_checkout"` if the matching atlas and replay sources live in another checkout. The check uses two cold boots and normal pad input. It records every uniform mine-field frame after the west-surface Down tap and compares the stationary starter lift cage with the linked atlas, pairing the previous frame’s OAM and VRAM with the LCD scanout they supply. A blank field, a mixed cage or a full/compact switch within one simulation tick fails the check. The JSON receipt and native screenshots are written to the output directory.
