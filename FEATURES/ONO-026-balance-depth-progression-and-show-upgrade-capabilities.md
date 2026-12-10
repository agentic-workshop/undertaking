# ONO-026 Balance depth progression and show upgrade capabilities

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: mine-enrichment
Lane: economy-research
Satisfies Gates: MINE-ENRICHMENT
Owner Surface: economy-research-26
Delegation Class: worker

## Summary

Tune costs, paid upgrades and readiness for deeper work. Expose current capability, next unlock, what it does and price through pad menus. Prove two spending paths, viable recovery and actual freight-funded purchase.

## Why This Exists

Tune costs, paid upgrades and readiness for deeper work. Expose current capability, next unlock, what it does and price through pad menus. Prove two spending paths, viable recovery and actual freight-funded purchase.

## Dependency Notes

Depends on: ONO-025

## Read Scope

- ARCHITECTURE.md
- mine/src/

## Write Scope

- mine/src/sim_research.c
- mine/src/sim.c
- mine/src/ui.c
- mine/tests/research_test.c
- mine/tests/scenarios/economy_paths_test.c
- mine/src/sim.h
- mine/tests/ui_test.c
- mine/src/fsm.def
- mine/src/sim_internal.h
- mine/src/sim_combat.c
- mine/src/sim_freight.c
- mine/src/world.c
- mine/src/world.h
- mine/src/placement.c
- mine/tests/sim_test.c
- mine/tests/scenarios/drill_retirement_test.c
- mine/tests/scenarios/scenario_checks.h
- acceptance/mine-enrichment/ONO-026.json
- acceptance/mine-enrichment/node-economy/

## Acceptance Criteria

- Tune costs, paid upgrades and readiness for deeper work. Expose current capability, next unlock, what it does and price through pad menus. Prove two spending paths, viable recovery and actual freight-funded purchase.
- Offer drill retirement in Site Orders after the local deposit is exhausted and outstanding ore has left the drill and its cart. The confirmation shows the sale credit, half the total amount actually paid for that installation and upgrades with rounding down once. The starter drill uses its documented base value of $12.
- A cancelled, refused or repeated order leaves the mine and accounts intact. A confirmed retirement credits the salvage ledger once, applies the regular debt settlement rule and leaves installed rail, lamp and downstream ore in place. Reuse the vacant pad and verify that shared freight and threat targets still refer to the correct machines after retirement.

## Validation Notes

Run targeted spending, salvage and shared freight scenarios and `make -C mine coverage`. Confirm active, depleted-but-waiting and clear-to-retire drill states with pad input. Bind an independent node verdict to source, commands and evidence.

## Execution Evidence

- acceptance/mine-enrichment/ONO-026.json
