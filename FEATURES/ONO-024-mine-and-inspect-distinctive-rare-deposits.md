# ONO-024 Mine and inspect distinctive rare deposits

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: mine-enrichment
Lane: mineral-properties
Satisfies Gates: MINE-ENRICHMENT
Owner Surface: mineral-properties-24
Delegation Class: worker

## Summary

Implement stable families and physical extraction properties on legal mining floors. Prove rarity, static identification, restrained exceptional animation, truthful inspection, depletion and a sale after physical transport.

## Why This Exists

Implement stable families and physical extraction properties on legal mining floors. Prove rarity, static identification, restrained exceptional animation, truthful inspection, depletion and a sale after physical transport.

## Dependency Notes

Depends on: ONO-023

## Read Scope

- ARCHITECTURE.md
- mine/src/

## Write Scope

- mine/src/world_ore.c
- mine/src/minerals.h
- mine/src/world.c
- mine/src/ui.c
- mine/src/render.c
- mine/src/sim_freight.c
- mine/tests/world_test.c
- mine/tests/minerals_test.c
- mine/assets/minerals.txt
- mine/src/world.h
- mine/tests/scenarios/mineral_test.c
- acceptance/mine-enrichment/ONO-024.json

## Acceptance Criteria

- Implement stable families and physical extraction properties on legal mining floors. Prove rarity, static identification, restrained exceptional animation, truthful inspection, depletion and a sale after physical transport.

## Validation Notes

Run targeted scenarios and make -C mine coverage. Bind an independent node verdict to source, commands and evidence.

## Detailed implementation and verification contract

Implement the adopted [mineral catalogue](../references/enrichment/minerals.md) across all legal free-depth floors. Use one authoritative deposit identity and stock so generation, static rendering, inspect, cutting and depletion agree. Map any exceptional mineral to its specified grade before grade-based freight and sale; its special cutting behavior must be traceable to the actual source deposit. Preserve existing seeded deposits where the approved design requires compatibility, and isolate any new placement selection from visual and hazard streams. Test absence and maximum occurrence of exceptions and all legal bounds.

Verify the starter seam and the protected east x12 grade-one recovery deposit at each of rows 8, 9 and 10. For each case exercise the actual recovery-row selection, reservation, affordable route, depletion prerequisite, connected extraction and a physical sale. Test free-depth distribution on both sides and strata, including shallow, deep and boundary rows. Compare exact seed signatures and distribution counts with the final catalogue, including seed 0 and 65535.

Exercise survey of buried and exposed deposits, normal and exceptional drills, equipment denial, stroke timing and yield, remaining-stock and buffer caps, interruptions, camera and menu transitions, final partial load and depletion. Confirm inspected identity and stock agree with the canonical state, the depleted tile and cache refresh correctly, quantities are conserved through cart, lift, crane and truck, and sale is credited once at the correct grade. Exceptional animation must retain an identifiable static cue, stop or pause as specified and respect bounded rendering work.

Run applicable world, simulation, freight, UI and rendering tests and the full coverage gate. Bind native 160×144 captures, motion frames and replay to the exact ROM and symbols; measure the accepted ROM, fixed WRAM, stack, palette, tiles, OAM, safe VRAM writes and timing budgets under the architecture stress workload. Record commands, seeds, sample counts, actual reviewer and verdict in feature evidence.

## Execution Evidence

- acceptance/mine-enrichment/ONO-024.json
