# ONO-302 Act on the selected machine in either mine lens

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_navigation_pit
Satisfies Gates:
Owner Surface: hours-navigation-pit
Delegation Class: worker

## Summary

Make relevant staffing, fuel, repair, improvement and information available directly at the reticle. Use the real pit and machine slot. Preserve onsite prices and warnings.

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

- mine/src/ui.c
- mine/src/ui.h
- mine/campaign/hours/field.c
- mine/campaign/hours/field.h
- mine/campaign/hours/roster_pit.c
- mine/campaign/hours/build.mk
- acceptance/undertaking-edition/context/pit/

## Acceptance Criteria

- Make relevant staffing, fuel, repair, improvement and information available directly at the reticle. Use the real pit and machine slot. Preserve onsite prices and warnings.
- Check hired, posted, vacant and damaged machines, an exhausted drill, boilers, rail, ground, creatures and return with both lenses. Bound every action list.

## Validation Notes

Check hired, posted, vacant and damaged machines, an exhausted drill, boilers, rail, ground, creatures and return with both lenses. Bound every action list.

## Execution Evidence

- acceptance/undertaking-edition/context/pit/replay.py
- acceptance/undertaking-edition/release/verification.json
- acceptance/undertaking-edition/context/stations/replay.py
- acceptance/undertaking-edition/context/patrol/replay.py
