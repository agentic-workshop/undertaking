# ONO-267 Carry the reading controls through the illustrated Codex

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_library
Satisfies Gates:
Owner Surface: hours-nav-library
Delegation Class: worker

## Summary

Bring long-form help into the same controller contract as contextual definitions.

## Why This Exists

Two readers with different conventions make nested help unpredictable.

## Dependency Notes

Depends on: ONO-263

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/campaign/reader/
- mine/campaign/codex/
- mine/campaign/hours/codex.mjs
- mine/campaign/menu/library*

## Acceptance Criteria

- Use selectable keywords and uninterrupted scrolling in long-form help. Restore the precise article, position and originating menu.
- Preserve access to illustrations, the index, campaign help and the exit gesture.

## Validation Notes

Audit the help corpus and replay cross-article, back and held-exit paths.

## Execution Evidence

- acceptance/undertaking-navigation/writing/library.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
- acceptance/undertaking-navigation/writing/lessons.md
