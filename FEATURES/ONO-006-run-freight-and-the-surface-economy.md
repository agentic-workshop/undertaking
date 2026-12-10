# ONO-006 Run freight and the surface economy

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: 
Lane: 
Satisfies Gates: MINE-FREIGHT
Owner Surface: simulation
Delegation Class: worker

## Summary

Move cargo through drills, carts, crane transfers, lift and surface sale while paying operating costs. Own the shared simulation interfaces and paid build transaction used by placement, research and UI.

## Why This Exists

Make physical transit, available labour and steam determine what the mine can sell and build.

## Dependency Notes

Depends on: ONO-003

## Read Scope

- PRD.md
- ARCHITECTURE.md
- mine/src/world.c
- mine/src/world.h
- mine/src/fsm.def

## Write Scope

- mine/src/sim.c
- mine/src/sim.h
- mine/src/sim_internal.h
- mine/src/sim_freight.c
- mine/tests/sim_test.c
- acceptance/mine-v1/ONO-006.json

## Acceptance Criteria

- Replay a full load through extraction, loading, horizontal cart, crane or adopted handoff, vertical lift, surface unloading and sale. Log cargo location and quantity at each transition with revenue credited exactly once after surface arrival.
- Remove labour, steam or route service in separate runs. The affected activity stalls with a visible reason, revenue stays unchanged underground, and restored service resumes documented behaviour without duplicated or lost cargo.
- Demonstrate finite cargo, queue and equipment capacities and stable handling under congestion. Save reconciliation for extracted material, inventories in transit and in storage, and quantities sold.
- Exercise insufficient cash for construction or continued operation, successful charge exactly once, and the adopted recovery or loss path. Operating charges reconcile against the defined shift intervals.
- The paid construction API consumes the ONO-005 validator and either updates the complete equipment registry and charges once, or yields a reason with no registry or cash change.

## Validation Notes

Run the simulation fixture on the fixed replay seed. Record per-step events, balances, queue limits and the handoff trace through surface sale. Record the commands, observed results, evidence paths and actual reviewer in `acceptance/mine-v1/ONO-006.json`. Own the subsystem fixture and use the frozen interfaces and test doubles when peer implementations are in progress. Recheck together against the real implementations in ONO-011.

## Execution Evidence

- acceptance/mine-v1/ONO-006.json
