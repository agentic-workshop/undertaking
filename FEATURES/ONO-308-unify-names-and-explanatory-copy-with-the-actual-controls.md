# ONO-308 Unify names and explanatory copy with the actual controls

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_navigation_language
Satisfies Gates:
Owner Surface: hours-navigation-language
Delegation Class: worker

## Summary

Remove obsolete instructions in the opening, books, mine and Codex. Name subjects and consequences consistently and make the next button clear.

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

- mine/campaign/
- mine/src/ui.c
- mine/house/screen.c
- acceptance/undertaking-edition/copy/

## Acceptance Criteria

- Remove obsolete instructions in the opening, books, mine and Codex. Name subjects and consequences consistently and make the next button clear.
- Inspect source and generated reader, exam labels at cartridge width and play help links through Back.

## Validation Notes

Inspect source and generated reader, exam labels at cartridge width and play help links through Back.

## Execution Evidence

- acceptance/undertaking-edition/station/links/replay.py
- acceptance/undertaking-edition/release/verification.json
