# ONO-007 Run capped deep threats and mine defence

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: 
Lane: 
Satisfies Gates: MINE-DEFENCE
Owner Surface: simulation
Delegation Class: worker

## Summary

Spawn depth threats on the adopted schedule and resolve their damage, counters and loss conditions.

## Why This Exists

Make expanding and protecting working freight lines compete for labour, equipment, steam and money.

## Dependency Notes

Depends on: ONO-003

## Read Scope

- PRD.md
- ARCHITECTURE.md
- mine/src/world.h
- mine/src/sim.h
- mine/src/fsm.def

## Write Scope

- mine/src/sim_combat.c
- mine/tests/combat_test.c
- acceptance/mine-v1/ONO-007.json

## Acceptance Criteria

- A deterministic run produces the documented first wave and subsequent waves. Exercise each committed fungoid, plant or ooze behaviour and its route or interference rule.
- Defences have a documented range, fire cadence, damage, and conditions for firing. A single threat can be defeated. An undefended fixture reaches the adopted damage or failure state.
- Exercise the maximum count, repeated spawn pressure, damage to active infrastructure, and wave cleanup. Entity counts remain bounded and failed or blocked spawns follow the documented rule.
- Combat damage feeds the appropriate route, cost, armour or repair state, and produces a readable threat and outcome signal.

## Validation Notes

Replay successful and failed defences with event traces covering spawn cap, target choice, damage, recovery or loss. Record the commands, observed results, evidence paths and actual reviewer in `acceptance/mine-v1/ONO-007.json`. Own the subsystem fixture and use the frozen interfaces and test doubles when peer implementations are in progress. Recheck together against the real implementations in ONO-011.

## Execution Evidence

- acceptance/mine-v1/ONO-007.json
