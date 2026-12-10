# ONO-017 Excavate and equip a mine from selected cells

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: 
Lane: 
Satisfies Gates: MINE-WORKINGS
Owner Surface: construction
Delegation Class: manual

## Summary

A short operating pilot drift and sealed lower workings become a player-built network. Sink a shaft, cut a connected gallery, install local light, extend haulage and place equipment with cash.

## Why This Exists

The first cartridge exposed four finished galleries. The overseer needs to choose where the shaft stops, which seam to pursue and how to finance a connected route to the lift.

## Dependency Notes

Depends on: ONO-006

## Read Scope

- none

## Write Scope

- mine/src/world.c
- mine/src/world.h
- mine/src/placement.c
- mine/src/sim.c
- mine/src/sim.h
- mine/src/sim_internal.h
- mine/src/sim_freight.c
- mine/src/sim_combat.c
- mine/src/sim_research.c
- mine/tests/placement_test.c
- mine/tests/world_test.c
- mine/tests/sim_test.c
- mine/tests/combat_test.c
- mine/tests/research_test.c
- mine/tests/scenarios/deep_exchange_test.c
- mine/tests/scenarios/drill_recovery_test.c
- mine/tests/scenarios/traffic_stress_test.c
- acceptance/mine-works/construction/
- mine/tests/scenarios/development_test.c
- gates/MINE-WORKINGS.md

## Acceptance Criteria

- Prove individual spatial debits, terrain and occupancy changes, refusals without debit, seed repeatability, alternate gallery elevations and divergent legal development on one seed.

## Validation Notes

Use the corresponding gate and retain source-bound test or emulator evidence.

## Execution Evidence

- acceptance/mine-works/construction/ONO-017.json
