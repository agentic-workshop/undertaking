# ONO-028 Build continuous rail through working machinery

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: mine-enrichment
Lane: tactical-layout
Satisfies Gates: MINE-ENRICHMENT
Owner Surface: tactical-layout-28
Delegation Class: worker

## Summary

Support rails and fast track through drill, turret, boiler and multi-cell installations, before or after placing equipment. Prove multiple same-side drills share a physical rail and cart, preserving selection, construction charges and sale.

## Why This Exists

Support rails and fast track through drill, turret, boiler and multi-cell installations, before or after placing equipment. Prove multiple same-side drills share a physical rail and cart, preserving selection, construction charges and sale.

## Dependency Notes

Depends on: ONO-027

## Read Scope

- ARCHITECTURE.md
- mine/src/

## Write Scope

- mine/src/world_sites.c
- mine/src/placement.c
- mine/src/sim_freight.c
- mine/src/ui.c
- mine/src/render.c
- mine/tests/placement_test.c
- mine/tests/scenarios/shared_rail_test.c
- mine/src/world.h
- mine/src/world_internal.h
- mine/assets/enrichment-rails.txt
- mine/tests/ui_test.c
- mine/tests/scenarios/interruption_test.c
- acceptance/mine-enrichment/ONO-028.json

## Acceptance Criteria

- Support rails and fast track through drill, turret, boiler and multi-cell installations, before or after placing equipment. Prove multiple same-side drills share a physical rail and cart, preserving selection, construction charges and sale.

## Validation Notes

Run targeted scenarios and make -C mine coverage. Bind an independent node verdict to source, commands and evidence.

## Execution Evidence

- acceptance/mine-enrichment/ONO-028.json
