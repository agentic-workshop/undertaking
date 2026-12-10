# ONO-013 Keep the runtime state machines graphable

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: 
Lane: 
Satisfies Gates: MINE-MODEL
Owner Surface: model
Delegation Class: worker

## Summary

Use one executable declaration of the runtime state machines to compile transition logic, draw graphs and check traces.

## Why This Exists

Keep core game transitions inspectable and verify how freight, construction, threats, research and player commands interact.

## Dependency Notes

Depends on: ONO-003

## Read Scope

- PRD.md
- ARCHITECTURE.md
- mine/src/

## Write Scope

- mine/src/fsm.h
- mine/src/fsm.c
- mine/src/fsm.def
- mine/tools/fsm_graph.py
- mine/tests/fsm_test.c
- references/mine-v1-state-machine.md
- acceptance/mine-v1/ONO-013.json
- mine/tools/model/
- mine/tools/inspect/
- acceptance/mine-v1/model/
- acceptance/mine-v1/model-snapshots/

## Acceptance Criteria

- The shared executable declaration names every core state machine, its implementation owner and its initial state. Model the freight and operating lifecycle, wave and combat lifecycle, player interaction, and adopted cross-system state transitions.
- The declaration defines states, events, guards and outcomes. Generate deterministic graph and manifest output from it. Unit fixtures reject duplicate or dangling IDs, invalid initial states, undefined transitions and guard violations.
- A contributor can regenerate the graph from `mine/src/fsm.def` after a transition change. An integrated trace checks agreement with the declared graph, reports unobserved transitions and fails on unknown transitions or state mismatch.
- Model traces name actual transition IDs and observed state at the boundary. Verify guard acceptance and guard failure against an available production transition function or a dedicated negative trace fixture. Integrated agreement between all models and running production code is checked in ONO-011.

## Validation Notes

Run the model fixture and `python3 mine/tools/fsm_graph.py` with documented options. Preserve graph, manifest, trace and any identified missing transitions. Record commands, observed results and actual reviewer in `acceptance/mine-v1/ONO-013.json`. Verify integrated models in ONO-011.

## Execution Evidence

- acceptance/mine-v1/ONO-013.json
