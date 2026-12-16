# ONO-298 Trace the active views and the last change to each surface

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_navigation_lineage
Satisfies Gates:
Owner Surface: hours-navigation-lineage
Delegation Class: worker

## Summary

Record each page, entrance, screen owner, era, alias, revision and any local changes. Separate historical cartridge code from paths a current player reaches.

## Why This Exists

JC identified incompatible controls and missing contextual routes during play. The menu is the main way to play Undertaking.

## Dependency Notes

Depends on: ONO-291

## Read Scope

- mine/campaign/
- mine/src/
- mine/house/
- acceptance/undertaking-navigation/
- acceptance/undertaking-edition/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- acceptance/undertaking-edition/history/

## Acceptance Criteria

- Record each page, entrance, screen owner, era, alias, revision and any local changes. Separate historical cartridge code from paths a current player reaches.
- Prove coverage against the active page enum, include the opening, both mine views and non-page overlays, and pin the source snapshot.

## Validation Notes

Prove coverage against the active page enum, include the opening, both mine views and non-page overlays, and pin the source snapshot.

## Execution Evidence

- acceptance/undertaking-edition/history/VIEWS.md
