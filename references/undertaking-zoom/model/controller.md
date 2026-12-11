# Zoom controls and settled readback

Select opens the Mine Office. **Economy**, **Research** and **Surface** keep their existing row positions. The fourth row names the destination, **ZOOM TO 3X** or **ZOOM TO 1X**. Reach it with three Down presses from Economy, or with Up to Surface followed by Down. A confirms from the same site. Up from Economy still reaches Surface. Up from Zoom returns to Surface and Down from Zoom wraps to Economy.

The reticle, pending site orders and simulation use the original 20 × 64 logical cells. The UI keeps the reticle and menu cursor for the shift. The controller keeps the requested projection, hardware-tile origins, request serial, last presented overview row and recovery reason. The renderer derives residency, map, palettes, sprites, panel backing and HUD from the scene. The cartridge rebuilds these display resources after leaving the Codex or starting a new shift.

The 1× field holds 20 × 16 cells and the 3× field holds 20 × 16 hardware tiles. The 3× reticle cell covers 3 × 3 hardware tiles. Centre it on entry and choose the smaller origin when exact centring falls halfway between tiles. Clamp the origin to 0–40 tiles across and 0–176 tiles down in 3×. A field D-pad step moves one logical cell and follows it with the smallest origin change that fits the whole cell. In 1×, restore the last presented overview row when that view shows the reticle. Otherwise use the nearest row that does. Surface selects the shaft head, restores overview row zero and refocuses the current projection. Restart begins a fresh overview with the existing seed confirmation rules.

While a scale request is in flight, Start, B and Select retain their usual priority. D-pad movement can replace the pending camera request. Field A during a scale transition records a refusal and requires a fresh press after presentation. A on the Mine Office scale row can reverse an outstanding request. A serial belonging to an earlier request cannot settle the latest request. If detail fails, keep the selected site, stage overview and record the failure. During recovery a second scale request, field A, D-pad movement and a surface jump wait for the overview latch. A field notice reports the restored overview and failure. An existing menu retains its focus and route. The notice appears in the field without stopping the shift clock.

## Version 1 telemetry

A reader uses the `_mine_zoom_telemetry` symbol from the matching link output and samples it with the canonical UI and freight records while `_mine_frame_settled` equals one. The cursor and tick in the packed record can be checked against their canonical symbols. A native observer can also compare the actual SCX, SCY and WY registers. The game publishes the record after the staged field serial has latched and the actual scroll registers match. Title and Codex use display scale zero and have no visible freight field.

| Byte offset | Value |
| ---: | --- |
| 0 | Layout version, 1 |
| 1 | Displayed scale, 0 for a full-screen surface or 1 and 3 for the field |
| 2–3 | Absolute camera X in pixels, little endian |
| 4–5 | Absolute camera Y in pixels, little endian |
| 6–7 | Hardware SCX and SCY |
| 8–9 | Reticle logical X and Y |
| 10 | Displayed WY, 128 for the fixed field instruments and 0 for a full-screen surface |
| 11 | Displayed panel phase |
| 12–13 | Simulation tick, little endian |
| 14 | Display generation, modulo 256 |
| 15 | Recovery reason, 0 normal, 1 stream unavailable, 2 stream timed out |
| 16 | Executable zoom state |

Display generations advance on a newly observed camera request or a switch between field and full-screen presentation. The request serial is a separate byte with zero reserved for offscreen and transitional displays. At settlement use view generation together with cartridge and symbol identity. Use the displayed absolute origin for browser freight projection, keep holder and cargo from that same read, and clip to the field and panel boundaries.

The [executable zoom transitions](../../../mine/src/zoom_fsm.def) are part of the [generated runtime graph](../../undertaking-zoom-state-machine.md). The [host fixture](../../../mine/tests/zoom_controls_test.c) exercises request, reversal, settlement, all reset sources, both camera axes, fallback and native-facing UI and telemetry fields.
