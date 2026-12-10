# ONO-015 Follow a live ore shipment alongside the cartridge

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: 
Lane: 
Satisfies Gates: MINE-LIVE-FREIGHT
Owner Surface: browser-preview
Delegation Class: manual

## Summary

Display the playable cartridge and its live freight state graph together. Follow one observed load from a drill to a paid surface truck using coherent, read-only samples of that emulator.

## Why This Exists

Let the player see which machine holds their ore, what triggered each handoff and when revenue was earned.

## Dependency Notes

Depends on: ONO-011, ONO-013

## Read Scope

- mine/src/
- mine/build/

## Write Scope

- mine/tools/preview/
- mine/tests/preview/
- acceptance/live-freight/
- mine/README.md
- ARCHITECTURE.md
- FEATURE_DECOMPOSITION.md

## Acceptance Criteria

- The exact native ROM and matching symbols identify the live emulator layout. Menus, held freight and new shifts do not fabricate movement. The browser highlights custody transitions and retains one completed shipment receipt.
- Verify the first real six-unit load, each holder, the surface sale and cash versus gross, plus input and graph behavior at desktop and side-panel widths.

## Validation Notes

Run the tracker scenarios and the browser-emulator replay. Inspect the playable side-by-side view in the in-app browser and record results in acceptance/live-freight/.

## Execution Evidence

- acceptance/live-freight/ONO-015.json
