# ONO-042 renderer verification

The renderer uses an 8-pixel native tile and a 24-pixel logical cell. The camera keeps absolute tile coordinates in RAM and reduces only the BG ring indices and scroll registers modulo 32 tiles. The 160 × 128 field and its 160 × 16 window gauges retain their screen positions in both views. The displayed camera stays in place while entering strips are prepared. The alternate BG map supplies a dark field with the gauges visible during a full reconstruction. VBlank latches the new camera and matching shadow OAM. The panel painter commits both planes of each wrapped row before its first visible scanline.

The integration can acknowledge a direction first sampled just after a simulation tick by shifting the four existing reticle corners four pixels toward the requested pan. Each corner stays within the field. The camera, terrain, HUD, and other sprites retain their displayed positions until the normal map and OAM latch completes. The cue carries display serial zero, so settled readback and field actions still wait for the destination. The host HAL regression checks that only reticle coordinates change and tests clamping against the HUD boundary.

The 3× BG pattern pool has 350 slots. It uses 254 slots in VRAM bank 0, excluding HUD fill and warning tiles 61–62, and 96 slots in bank 1 at IDs 160–255. The OBJ patterns use a separate 64-slot bank-1 pool. The live displayed footprint and the staged footprint hold distinct pattern references. A full reconstruction discards a superseded partial origin, and rebuilds any already staged row whose canonical inputs changed. The guarded low WRAM reservation is `$D000–$D9FF`. The 40 bytes at `$D9D8` identify OAM slots by their familiar artwork roles at a settled observation.

The compositor ensures at most 40 visible OAM entries and at most 10 on each scanline. It reserves two entries per line for the four-corner reticle, then places compact threats, freight, defence and machine cues. Unused capacity can add a bounded number of detailed pieces and atmosphere. A sprite that straddles the bottom of the field or overlaps a panel is withheld as a unit. This protects the gauges and prevents object pixels from showing through the panel. Panel dismissal restores its backing tiles and the same OAM candidates when the simulation and camera have held.

## Host renderer and HAL

```sh
make -C mine zoom-render-check
cc -std=c99 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined \
  -Imine/src mine/tests/probes/zoom_render.c \
  mine/src/zoom_render.c mine/src/zoom_projection.c mine/src/zoom_objects.c \
  mine/src/zoom_assets.c mine/src/zoom_patterns_a.c mine/src/zoom_patterns_b.c \
  mine/src/zoom_patterns_c.c -o /tmp/ono-zoom-render-sanitized
/tmp/ono-zoom-render-sanitized
```

The host fixture passed 68 display latches. The test observed the 24-cell visible overlap queue limit, 120 bank-1 BG pattern uploads, two-axis ring seams, same-origin dirty patches, capped OAM, panel backing, stable repaint and restart/reversal. It compares live map patterns by actual 16-byte atlas content, rather than relying on the transient physical slot numbering.

The earlier isolated native HAL probe measured 24 overlap pairs in LCD mode 1 at LY145–150. With a full wrapping 18×8 panel, each row finished both planes 30–37 scanlines before its first visible scanline. Those measurements informed the implementation. The integrated candidate's exact native hardware results belong to ONO-046.

## Scratch cartridge pad replay

[Exact pad results](pad-8a5945d6.json) bind the 128 KiB ROM SHA-256 `8a5945d6d45760f860d2c9e64959616204b6f640b568dcc3fe681af29ad6c41b` and NOI SHA-256 `0d497e76ba49b325b67fff31fc83291cbb69eff3204771a4f942029fc542b9dc`. PyBoy 2.7.0 captured 35 native frames and 33 settled checkpoints. The tested diagonal wrap first responded in six LCD frames and settled in eight. Eight scale switches settled in at most 23 LCD frames, and the bedrock-to-surface reposition settled in 25. The run checked Codex return, panels, the fixed gauges, all four field edges, restart, and input while a scale change was pending. The pad route did not deliberately force fallback on the exact candidate. The overlap saturation and recovery fixture exercises the renderer's exceptional path.

```sh
cd mine
make rom
"$REPLAY_PYTHON" tools/replay/zoom_pad.py --rom build/ono-sendai-mine.gbc \
  --expected-sha256 "$TEST_ROM_SHA" --expected-noi-sha256 "$TEST_NOI_SHA" \
  --switch-budget 28 --pan-budget 8 --out build/playtest/zoom-pad
```

The scratch replay proves the named binary and its matched symbols. Its stills, live stress and timing do not replace independent exact-candidate qualification after subsequent integration.

## Independent review

The independent zoom reviewer inspected the terrain publication and sprite admission code, ran the state graph self-test and repeated the 64-latch host test. The reviewer accepted the module against ONO-042. The scratch cartridge met the 6/8/28-frame limits on its recorded route. Crowded input timing and forced recovery on the final production ROM require separate ONO-045 and ONO-046 evidence.
