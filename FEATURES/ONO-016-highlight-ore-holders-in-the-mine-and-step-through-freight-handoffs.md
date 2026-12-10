# ONO-016 Highlight ore holders in the mine and step through freight handoffs

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: 
Lane: 
Satisfies Gates: MINE-HANDOFF-STEP
Owner Surface: browser-preview
Delegation Class: manual

## Summary

Mark the current ore holders directly on the mine canvas. Let a player freeze the running mine, advance through individual observed transfers and resume normal play.

## Why This Exists

Connect a load in the graph to the moving equipment the player sees, including partial crane batches.

## Dependency Notes

Depends on: ONO-015

## Read Scope

- mine/src/
- mine/build/

## Write Scope

- mine/tools/preview/
- mine/tests/preview/
- acceptance/handoff-view/
- gates/MINE-HANDOFF-STEP.md
- mine/README.md
- ARCHITECTURE.md
- FEATURE_DECOMPOSITION.md

## Acceptance Criteria

- Source drill, moving cart, moving lift, crane and docked truck markers use the same snapshot and load as the graph. Split and uncertain quantities are explicit. The HUD, sold ore and offscreen machines never receive a false on-map marker.
- Single steps stop at each observed transfer, including a lift discharge and a crane batch in the same tick. The original emulation, ledger and controller resume from that point. Distinguish an intermediate custody view sharing a native frame.

## Validation Notes

Drive the native preview through a complete stopped and stepped load to surface sale. Verify frozen ticks and visible holder quantities at each stop, resume and live-mode regression in the browser and real Binjgb replay.

## Execution Evidence

- acceptance/handoff-view/ONO-016.json
