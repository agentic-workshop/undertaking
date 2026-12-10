# ONO-034 Open two-cell tunnels at any supported shaft depth

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: mine-enrichment
Lane: tactical-layout
Satisfies Gates: MINE-ENRICHMENT
Owner Surface: tactical-layout-34
Delegation Class: worker

## Summary

Excavate from either shaft face or connected same-height drift at any reached underground depth. Require two cells high and one intact rock or ore cell immediately above and below in each column. Check lower-first and upper-first, side independence, no charge on failure, arbitrary-row light, rail, drill and cart service.

## Why This Exists

Excavate from either shaft face or connected same-height drift at any reached underground depth. Require two cells high and one intact rock or ore cell immediately above and below in each column. Check lower-first and upper-first, side independence, no charge on failure, arbitrary-row light, rail, drill and cart service.

## Dependency Notes

Depends on: ONO-027

## Read Scope

- ARCHITECTURE.md
- mine/src/

## Write Scope

- mine/src/world.c
- mine/src/world.h
- mine/src/world_internal.h
- mine/src/placement.c
- mine/src/sim_freight.c
- mine/src/sim_combat.c
- mine/src/render.c
- mine/tests/world_test.c
- mine/tests/scenarios/free_tunnels_test.c
- mine/src/ui.c
- mine/src/sim.c
- mine/src/sim.h
- mine/tests/placement_test.c
- mine/tests/sim_test.c
- mine/tests/scenarios/
- mine/tests/render_test.c
- acceptance/mine-enrichment/ONO-034.json

## Acceptance Criteria

- Excavate from either shaft face or connected same-height drift at any reached underground depth. Require two cells high and one intact rock or ore cell immediately above and below in each column. Check lower-first and upper-first, side independence, no charge on failure, arbitrary-row light, rail, drill and cart service.

## Validation Notes

Run targeted scenarios and make -C mine coverage. Bind an independent node verdict to source, commands and evidence.

## Execution Evidence

- acceptance/mine-enrichment/ONO-034.json
