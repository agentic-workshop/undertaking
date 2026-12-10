# ONO-009 Produce native Victorian mine artwork

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: 
Lane: 
Satisfies Gates: MINE-ART
Owner Surface: art
Delegation Class: worker

## Summary

Author a native 8 by 8 tile and sprite set for the strict side-elevation mine and its fixed HUD. Begin from the selected side-elevation art brief and square-grid screen contract. Check the final resource limits at integration.

## Why This Exists

Make strata, freight, workers, equipment and depths immediately identifiable at cartridge resolution.

## Dependency Notes

Depends on: ONO-002

## Read Scope

- PRD.md
- ARCHITECTURE.md
- references/mine-screen-studies/
- llm-wiki/wiki/native-art.md

## Write Scope

- mine/assets/
- mine/src/art_assets.h
- mine/src/art_assets.c
- mine/tools/art/
- mine/tests/art/
- acceptance/mine-v1/ONO-009.json

## Acceptance Criteria

- Deliver source assets and target-ready output for the surface headframe, strata, mine structure, equipment, workers, cargo, cursor, defences, enemies and HUD glyphs required by the build.
- Export validates 8 by 8 tile alignment, colour indices and palette assignment. Record compiled tile, palette and sprite counts against the architecture budgets, including a crowded scanline.
- Review 160 by 144 native-size art compositions for surface, active gallery and threatened depth. All planes use a strict orthogonal side elevation with Victorian mine structure, equipment and readable movement. Review integrated captures in ONO-011.
- At native size a reviewer can identify the cursor, active freight, facility type, threats and the information needed for the next action across the approved palettes. Keep source and provenance with the assets.

## Validation Notes

Run `python3 mine/tools/art/export.py --check`. Record native tiles, palettes, native-size art compositions, assets used for crowded-frame evaluation and visual reviewer in `acceptance/mine-v1/ONO-009.json`. ONO-011 validates integrated emulator visuals and crowded frames.

## Execution Evidence

- acceptance/mine-v1/ONO-009.json
