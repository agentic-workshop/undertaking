# ONO-021 Seed the visual vocabulary of the mine

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: mine-enrichment
Lane: procedural-art
Satisfies Gates: MINE-ENRICHMENT
Owner Surface: procedural-art-21
Delegation Class: worker

## Summary

Catalogue every procedural tile and sprite family against a native baseline. Specify deterministic selection independent of the economy and hazard streams, materials, motion, legibility and VRAM budget.

## Why This Exists

Catalogue every procedural tile and sprite family against a native baseline. Specify deterministic selection independent of the economy and hazard streams, materials, motion, legibility and VRAM budget.

## Dependency Notes

Depends on: ONO-020

## Read Scope

- ARCHITECTURE.md
- mine/src/

## Write Scope

- references/enrichment/visuals.md
- references/enrichment/visual-studies.png
- acceptance/mine-enrichment/ONO-021.json

## Acceptance Criteria

- Catalogue every procedural tile and sprite family against a native baseline. Specify deterministic selection independent of the economy and hazard streams, materials, motion, legibility and VRAM budget.

## Validation Notes

Check source-bound examples against the design and obtain independent node QA.

## Detailed planning contract

Use [the visual inventory](../references/enrichment/visuals.md) as the source-bound vocabulary and record its baseline, proposed source assets, tile and palette allocations, frame counts and provenance. Cover strata, topsoil, creatures, smoke and their transitions in the adopted side elevation at native 8×8 resolution. Record the proposed deterministic seed/coordinate selection and stream isolation, the presentation priority of shaft, frontiers, ore, cursor and active gameplay, and how cached rows are invalidated on a new shift. Selection must not consume or alter gameplay and hazard randomness. Distinguish observed baseline and proposed reclamation from measured final resource savings.

Review native-sized surface, gallery and depth examples and a labeled contact sheet, including seeded A/B/A comparisons, adjacent tile seams and crowded scenes. Document how a reviewer distinguishes ore, structures, player focus and threats, and record the tile, palette, ROM, fixed WRAM, stack and OAM budget implications against the adopted architecture. Preserve the actual reviewer and source-bound evidence.

## Execution Evidence

- acceptance/mine-enrichment/ONO-021.json
