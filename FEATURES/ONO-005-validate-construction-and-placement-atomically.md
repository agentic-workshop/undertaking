# ONO-005 Validate construction and placement atomically

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: 
Lane: 
Satisfies Gates: MINE-PLACEMENT
Owner Surface: world
Delegation Class: worker

## Summary

Check equipment footprints, connectivity, conflicts, and prerequisites before committing a build. World owns storage and committed cell writes. Simulation owns the paid transaction and live equipment registry.

## Why This Exists

Protect the shaft and working transport routes when the overseer plans a new installation.

## Dependency Notes

Depends on: ONO-003

## Read Scope

- PRD.md
- ARCHITECTURE.md
- mine/src/world.h
- mine/src/world.c
- mine/src/sim.h
- mine/src/sim.c
- mine/src/fsm.def

## Write Scope

- mine/src/placement.c
- mine/tests/placement_test.c
- acceptance/mine-v1/ONO-005.json

## Acceptance Criteria

- Exercise every placement rejection used by the game, including edge overflow, solid cells, occupied cells, protected shaft, missing support or access, missing ore, absent research, and inadequate affordability through the simulation boundary.
- Exercise one legal construction for each supported kind and every multi-cell footprint near an edge, obstruction, intersecting route, or other live occupancy. Use the same validator for preview and commit.
- For rejected and accepted footprints, assert the proposed world changes and the absence or presence of a whole-footprint commit at the world interface. ONO-011 tests the paid transaction against production simulation, with a single charge on success and no state or cash change on rejection.
- The input path reports an actionable rejection reason. Any adopted live obstruction rules cover a worker, cart or hostile inside a proposed footprint.

## Validation Notes

Run deterministic placement cases through the world and placement interfaces. Exercise negative affinity, footprint, routing and occupancy cases independently. Observe the paid transaction and user-facing feedback in the integrated ONO-011 replay. Record the commands, observed results and actual reviewer in `acceptance/mine-v1/ONO-005.json`.

## Execution Evidence

- acceptance/mine-v1/ONO-005.json
