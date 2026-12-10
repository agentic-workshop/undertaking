# ONO-022 Render living strata, soil, smoke and creatures

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: mine-enrichment
Lane: procedural-art
Satisfies Gates: MINE-ENRICHMENT
Owner Surface: procedural-art-22
Delegation Class: worker

## Summary

Implement seed-dependent rock strata and topsoil, varied creature silhouettes, animated smoke and creature motion. Compare native seed A/B/A captures, scrolling and busy scenes while preserving the HUD and ore cues.

## Why This Exists

Implement seed-dependent rock strata and topsoil, varied creature silhouettes, animated smoke and creature motion. Compare native seed A/B/A captures, scrolling and busy scenes while preserving the HUD and ore cues.

## Dependency Notes

Depends on: ONO-021

## Read Scope

- ARCHITECTURE.md
- mine/src/

## Write Scope

- mine/assets/
- mine/tools/art/
- mine/src/art_assets.c
- mine/src/art_assets.h
- mine/src/render.c
- mine/tests/art/
- mine/tests/render_test.c
- mine/assets/settlement/
- mine/tools/art/settlement.py
- mine/src/settlement.c
- mine/src/settlement.h
- mine/src/settlement_art.c
- mine/src/settlement_art.h
- mine/src/hal.c
- mine/src/hal.h
- mine/tests/settlement_test.c
- references/enrichment/settlement.md
- acceptance/mine-enrichment/surface/
- mine/tests/art/capture.c
- acceptance/mine-enrichment/ONO-022.json

## Acceptance Criteria

- Implement seed-dependent rock strata and topsoil, varied creature silhouettes, animated smoke and creature motion. Compare native seed A/B/A captures, scrolling and busy scenes while preserving the HUD and ore cues.

## Validation Notes

Run targeted scenarios and make -C mine coverage. Bind an independent node verdict to source, commands and evidence.

## Detailed implementation and verification contract

Implement the approved [visual vocabulary](../references/enrichment/visuals.md) using stable visual choices keyed to seed and absolute coordinate, independently of gameplay and hazard random streams. Preserve the renderer precedence of frontier, shaft, solid and excavated cells, deposits, structures and lighting. Retain distinct static ore cues and player focus across strata. Scroll away and back, open and close a panel, and start seed A, then B, then A; both A presentations must match at equal state. New shifts invalidate seed-dependent cached surface rows.

Implement the specified restrained smoke and creature motion with stable anchors and a bounded cadence, and keep static forms readable. Decorative objects yield to cursor, threats, freight and machinery when the object budget is crowded. Test an active and inactive smoke source, the supported life motifs, and motion while menus and the camera change; render-only variation must not alter terrain, deposits, quantities, simulation or construction.

Run exporter and applicable world/render fixtures, the full coverage gate, and native replay with source and ROM identity. Review native 160×144 surface, gallery, depth and busy frames and motion at actual cadence. Measure final tile, palette, ROM, fixed WRAM and stack use, OAM and worst scanline, safe VRAM writes, input response and tick p95 against `ARCHITECTURE.md`, including full machine capacity, three threats and active freight. Record any omitted cosmetic sprites and verify that critical sprites remain visible.

## Execution Evidence

- acceptance/mine-enrichment/ONO-022.json
## Surface works

The [winding yard](../references/enrichment/settlement.md) grows from camp through workshop to industrial town. Its capacity and research milestones, ridge parallax, day cycle, active plume and cage cable are part of the ONO-022 contract. Validate each stage and the extended and retracted cable at native resolution, including a return after scrolling away and a new shift.
