# ONO-261 Animate filled curved tabs on context changes

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_tabs
Satisfies Gates:
Owner Surface: hours-nav-tabs
Delegation Class: worker

## Summary

Show distinct, named contexts on a curved tab strip. Animate only a context transition.

## Why This Exists

Punctuation and hidden leaves looked like more actions.

## Dependency Notes

Depends on: ONO-259

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/campaign/menu/tabs.c
- mine/campaign/menu/tabs.h

## Acceptance Criteria

- Give each tab a filled background, rounded silhouette and visible active state. Left and Right change context.
- Vertical navigation never changes category. No animation may lose a press or charge time.

## Validation Notes

Capture adjacent transition frames and exercise repeated tab changes.

## Execution Evidence

- acceptance/undertaking-navigation/audit/responsiveness/README.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
