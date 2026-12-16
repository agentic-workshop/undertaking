# ONO-259 Draw readable buttons with a steady focus and scrollbar

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_frames
Satisfies Gates:
Owner Surface: hours-nav-frames
Delegation Class: worker

## Summary

Give selectable rows a distinct surface, larger hit area, legible text and a visible scroll position.

## Why This Exists

Players should recognise an order without trying it.

## Dependency Notes

Depends on: ONO-255

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/campaign/display.c
- mine/campaign/menu/paint.c
- mine/campaign/menu/paint.h
- mine/campaign/menu/icons.h

## Acceptance Criteria

- Create distinct selected and idle controls at native size with meaningful icons and unambiguous focus.
- Verify visibility at the top, middle and bottom. Avoid clipping, conflicting pointers, stale labels and dial overlap.

## Validation Notes

Inspect native captures and run width and scroll checks.

## Execution Evidence

- acceptance/undertaking-navigation/audit/pictures/README.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
