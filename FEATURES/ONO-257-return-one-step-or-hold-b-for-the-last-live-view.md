# ONO-257 Return one step or hold B for the last live view

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_trail
Satisfies Gates:
Owner Surface: hours-nav-trail
Delegation Class: worker

## Summary

Keep page, selection, focus, context tab and scroll for a short Back. A long Back exits the menu stack.

## Why This Exists

Nested pages previously lost origin or grew in circles.

## Dependency Notes

Depends on: ONO-255

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/campaign/navigation.c
- mine/campaign/menu/trail.c
- mine/campaign/menu/trail.h

## Acceptance Criteria

- Tap restores the exact parent. Holding B exits to the last live mine, region or city with the right lens or lot and consumes release.
- No lost purchases, automatic confirmation, duplicate charge, accidental exit on A+B or stale order after a detour.

## Validation Notes

Test tap, hold, repeated entry, stack boundaries, cancelled orders and live map movement.

## Execution Evidence

- acceptance/undertaking-navigation/audit/detours/README.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
