# ONO-256 Reach House Holdings City and Region from Core

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_core
Satisfies Gates:
Owner Surface: hours-nav-core
Delegation Class: worker

## Summary

Put four labelled destinations at the top of a full-screen Core menu on Select.

## Why This Exists

Old navigation hid the House behind local mine commands and mixed remote access with travel.

## Dependency Notes

Depends on: ONO-255

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/campaign/hours/cabinet.c
- mine/campaign/hours/cabinet.h
- mine/campaign/hours/hours_pages.c
- mine/campaign/menu/core.c

## Acceptance Criteria

- Every open campaign context has an obvious Core route. The first tab gives all four destinations, even away from the city.
- Preserve the local map, offer a route before paid travel and avoid duplicate hubs.

## Validation Notes

Open all four from a pit, a city, a region and a nested menu. Test repeated Select and B.

## Execution Evidence

- acceptance/undertaking-navigation/player/README.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
- acceptance/undertaking-navigation/player/core-go.png
