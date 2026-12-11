# ONO-044 Author and export the detailed mine atlas

Status: completed
Priority: P2
Program: project-ono-sendai
Pillar: undertaking-zoom
Lane: zoom-production-art
Satisfies Gates: MINE-ZOOM
Owner Surface: zoom-production-art
Delegation Class: worker

## Summary

Produce editable 3× terrain, machinery and object art with a reproducible cartridge export.

## Why This Exists

The admitted stream and compositor need a complete inventory of cartridge assets and explicit crowded-scene treatments.

## Dependency Notes

Depends on: ONO-040, ONO-041

## Read Scope

- references/undertaking/zoom.md
- gates/MINE-ZOOM.md
- mine/assets/
- mine/src/settlement_art.h
- mine/src/art_assets.h
- mine/tools/art/
- references/undertaking-zoom/

## Write Scope

- mine/assets/zoom/
- mine/src/zoom_assets.c
- mine/src/zoom_assets.h
- mine/tools/art/zoom_export.py
- mine/tests/art/zoom_capture.c
- acceptance/undertaking-zoom/art/

## Acceptance Criteria

- Draw every role in the approved inventory at native size, with edited 24 × 24 source, explicit multi-cell pieces, seeded variants, animation frames, stretch-free pivots and clean tiling seams. Supply detail and compact treatments for contested OAM cases.
- Export deterministic CGB 8 × 8 2bpp patterns, palettes, tile or cell metadata, anchored animation faces and transparency. Validate the per-bank and per-residency counts, deduplication, sprite order and shared seams against the admitted budget.
- Capture native-size surface, settlement, ore, gallery, freight, defence, enemy, clipped edge and panel compositions. Have a separate art reviewer check family completeness, visual cues and fallback.

## Validation Notes

Archive source, conversion commands, checksums, tile and palette envelope, original pixel captures and the art review. Production build registration belongs to ONO-045.

## Execution Evidence

- acceptance/undertaking-zoom/art/ONO-044.json
