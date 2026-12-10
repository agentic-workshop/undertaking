# ONO-018 Operate a compact site palette and mine office

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: 
Lane: 
Satisfies Gates: MINE-OVERLAY
Owner Surface: interface
Delegation Class: manual

## Summary

A opens a short site-specific order palette. Select opens mine-wide research and accounts. A compact window, focus indicator, prices and branching pages leave the selected location visible.

## Why This Exists

On the 160 × 144 display the overseer needs to see the work face while ordering. Select gives the same route to the accounts and research from every site. A presents the tools and operations that belong at the reticle.

## Dependency Notes

Depends on: ONO-010

## Read Scope

- none

## Write Scope

- mine/src/ui.c
- mine/src/ui.h
- mine/src/fsm.def
- mine/src/render.c
- mine/src/render.h
- mine/src/hal.c
- mine/src/hal.h
- mine/tests/ui_test.c
- mine/tests/render_test.c
- mine/tests/art/capture.c
- mine/tests/scenarios/interruption_test.c
- mine/assets/
- acceptance/mine-works/interface/
- gates/MINE-OVERLAY.md
- references/mine-works-state-machine.md

## Acceptance Criteria

- Verify each site category using pad inputs, disabled reasons, confirmed quotes, cancel/back, viewport positioning, published FSM edges and visible menu input latency.

## Validation Notes

Use the corresponding gate and retain source-bound test or emulator evidence.

## Execution Evidence

- acceptance/mine-works/interface/ONO-018.json
