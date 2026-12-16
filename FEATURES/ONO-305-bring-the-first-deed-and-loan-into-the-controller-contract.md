# ONO-305 Bring the first deed and loan into the controller contract

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_navigation_opening
Satisfies Gates:
Owner Surface: hours-navigation-opening
Delegation Class: worker

## Summary

Preserve the real opening sequence and choices. Use Core and Journal for orientation before the House is operational, with clear limits. Match focus, axis and exit rules.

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

- mine/house/screen.c
- mine/house/story.c
- mine/house/house.h
- mine/campaign/codex/reader/reader.c
- mine/campaign/menu/
- mine/campaign/navigation.c
- mine/src/ui.c
- mine/campaign/tutorial.c
- acceptance/undertaking-edition/opening/

## Acceptance Criteria

- Preserve the real opening sequence and choices. Use Core and Journal for orientation before the House is operational, with clear limits. Match focus, axis and exit rules.
- Play from title to working lift, check pre-repair restrictions, verify advice, creditor choice, pause, retreat and no skipped mandatory steps.

## Validation Notes

Play from title to working lift, check pre-repair restrictions, verify advice, creditor choice, pause, retreat and no skipped mandatory steps.

## Execution Evidence

- acceptance/undertaking-edition/opening/story/replay.py
- acceptance/undertaking-edition/release/verification.json
