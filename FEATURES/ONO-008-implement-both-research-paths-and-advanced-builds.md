# ONO-008 Implement both research paths and advanced builds

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: 
Lane: 
Satisfies Gates: MINE-RESEARCH
Owner Surface: simulation
Delegation Class: worker

## Summary

Apply movement and extraction research, armour and firepower research, and their adopted advanced construction requirements.

## Why This Exists

Offer distinct investment routes and make new equipment change the economy and defence.

## Dependency Notes

Depends on: ONO-003

## Read Scope

- PRD.md
- ARCHITECTURE.md
- mine/src/world.h
- mine/src/sim.h
- mine/src/fsm.def

## Write Scope

- mine/src/sim_research.c
- mine/tests/research_test.c
- acceptance/mine-v1/ONO-008.json

## Acceptance Criteria

- Exercise an upgrade from each branch against a comparable fixed workload. Report the measured movement or extraction effect and the measured protection or firepower effect.
- Research with insufficient funds or unmet prerequisites leaves cash, unlocks and effects unchanged. Successful purchases apply their effect once and expose the correct menu and placement availability.
- Complete at least one advanced multi-cell installation using the adopted requirements, demonstrate its effect on the mine, and verify that missing prerequisites or blocked footprints prevent the entire installation.
- Research order, cost, and gameplay effects match the adopted branch table and its cross-branch rules.

## Validation Notes

Save paired replay traces before and after purchases, change measurements and construction outcome checks. Record the commands, observed results, evidence paths and actual reviewer in `acceptance/mine-v1/ONO-008.json`. Own the subsystem fixture and use the frozen interfaces and test doubles when peer implementations are in progress. Recheck together against the real implementations in ONO-011.

## Execution Evidence

- acceptance/mine-v1/ONO-008.json
