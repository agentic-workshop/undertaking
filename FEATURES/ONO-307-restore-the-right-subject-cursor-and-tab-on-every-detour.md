# ONO-307 Restore the right subject cursor and tab on every detour

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_navigation_return
Satisfies Gates:
Owner Surface: hours-navigation-return
Delegation Class: worker

## Summary

Resolve repeated pages without losing the selected row or opening an unrelated tab. Distinguish automatic tips from normal readings. Hold B exits without signing.

## Why This Exists

JC identified incompatible controls and missing contextual routes during play. The menu is the main way to play Undertaking.

## Dependency Notes

Depends on: ONO-300

## Read Scope

- mine/campaign/
- mine/src/
- mine/house/
- acceptance/undertaking-navigation/
- acceptance/undertaking-edition/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/navigation.c
- mine/campaign/menu/
- mine/campaign/hours/navigation.inc
- mine/campaign/hours/
- mine/campaign/album.h
- mine/campaign/tutorial.c
- mine/src/ui.c
- acceptance/undertaking-edition/returns/

## Acceptance Criteria

- Resolve repeated pages without losing the selected row or opening an unrelated tab. Distinguish automatic tips from normal readings. Hold B exits without signing.
- Exercise statement and security, tutorial dismissal, map anchors, mine interruptions, repeated Core and Journal visits, old and new quotes, gestures across delayed redraws.

## Validation Notes

Exercise statement and security, tutorial dismissal, map anchors, mine interruptions, repeated Core and Journal visits, old and new quotes, gestures across delayed redraws.

## Execution Evidence

- acceptance/undertaking-edition/audit/routes/witness.py
- acceptance/undertaking-edition/release/verification.json
