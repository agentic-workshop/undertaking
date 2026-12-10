# ONO-031 Operate, defend and recover exposed steam plant

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: mine-enrichment
Lane: boiler-plant
Satisfies Gates: MINE-ENRICHMENT
Owner Surface: boiler-plant-31
Delegation Class: worker

## Summary

Implement meaningful siting and dispatch, a legible plant readout, deterministic reachable hostile prioritisation and sustainable fallback. Trace damage, loss of output, interrupted cargo, repair and resumed sale.

## Why This Exists

Implement meaningful siting and dispatch, a legible plant readout, deterministic reachable hostile prioritisation and sustainable fallback. Trace damage, loss of output, interrupted cargo, repair and resumed sale.

## Dependency Notes

Depends on: ONO-030

## Read Scope

- ARCHITECTURE.md
- mine/src/

## Write Scope

- mine/src/sim.c
- mine/src/sim.h
- mine/src/sim_combat.c
- mine/src/ui.c
- mine/src/fsm.def
- mine/tests/combat_test.c
- mine/tests/ui_test.c
- mine/src/sim_internal.h
- acceptance/mine-enrichment/ONO-031.json

## Acceptance Criteria

- Implement meaningful siting and dispatch, a legible plant readout, deterministic reachable hostile prioritisation and sustainable fallback. Trace damage, loss of output, interrupted cargo, repair and resumed sale.

## Validation Notes

Run targeted scenarios and make -C mine coverage. Bind an independent node verdict to source, commands and evidence.

## Execution Evidence

- acceptance/mine-enrichment/ONO-031.json
