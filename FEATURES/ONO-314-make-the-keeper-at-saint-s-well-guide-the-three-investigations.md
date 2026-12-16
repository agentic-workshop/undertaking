# ONO-314 Make the keeper at Saint's Well guide the three investigations

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_navigation_casework
Satisfies Gates:
Owner Surface: hours-navigation-casework
Delegation Class: worker

## Summary

Keep the original mask, show the Old Gods' motives, current progress and live next cases. Link to the actual Bell, Stag and Moth evidence, hearings and rewards.

## Why This Exists

JC wants one continuous Saint Orra and recognisable controls from the first journey through the final investigation.

## Dependency Notes

Depends on: ONO-312, ONO-303

## Read Scope

- mine/campaign/
- mine/src/
- mine/house/
- acceptance/undertaking-navigation/
- acceptance/undertaking-edition/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/menu/landmarks.c
- mine/campaign/menu/landmarks.h
- mine/campaign/hours/casebook.c
- mine/campaign/hours/hours_pages.c
- mine/campaign/navigation.c
- acceptance/undertaking-edition/well/keeper/

## Acceptance Criteria

- Keep the original mask, show the Old Gods' motives, current progress and live next cases. Link to the actual Bell, Stag and Moth evidence, hearings and rewards.
- Test controller progress, active and solved case paths, family identity after a detour, back to the same square and zero unearned actions.

## Validation Notes

Test controller progress, active and solved case paths, family identity after a detour, back to the same square and zero unearned actions.

## Execution Evidence

- acceptance/undertaking-edition/well/keeper/replay.py
- acceptance/undertaking-edition/release/verification.json
- acceptance/undertaking-edition/well/travel/replay.py
