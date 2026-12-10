# ONO-004 Generate the seeded mine section

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: 
Lane: 
Satisfies Gates: MINE-WORLD
Owner Surface: world
Delegation Class: worker

## Summary

Generate the vertical mine layout, ordered strata, ore deposits and initial facilities.

## Why This Exists

Give every run a coherent start, distinct seeded deposits, and a fixed navigable shaft at every depth.

## Dependency Notes

Depends on: ONO-003

## Read Scope

- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/src/world.c
- mine/src/world.h
- mine/tests/world_test.c
- acceptance/mine-v1/ONO-004.json

## Acceptance Criteria

- World state contains exactly 1,280 cells. The protected central shaft connects the surface and the adopted worked levels, including the deepest gallery. Fixture assertions cover both horizontal edges and rows 0 and 63.
- Reinitializing with one seed yields identical cell deposits, amount, topology and starting facilities. The fixture includes supported seed boundary cases and at least one pair of seeds with different ore layouts.
- A fresh mine starts with the base mine facilities and an available surface dispatch point. Deeper strata expose the adopted richer material progression and at least one drillable deposit per worked level. Every deposit, facility, and service route fits the grid.
- World generation uses bounded memory and time. Runtime edits preserve the generated ore table and initial seed for replay diagnostics.

## Validation Notes

Run the world fixture through the native path and compare generator signatures against a fixed seed table. Save signatures and representative map slices. Record the commands, observed results, evidence paths and actual reviewer in `acceptance/mine-v1/ONO-004.json`. Own the subsystem fixture and use the frozen interfaces and test doubles when peer implementations are in progress. Recheck together against the real implementations in ONO-011.

## Execution Evidence

- acceptance/mine-v1/ONO-004.json
