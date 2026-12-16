# ONO-301 Keep the same Core tabs and destinations from every live screen

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_navigation_hub
Satisfies Gates:
Owner Surface: hours-navigation-hub
Delegation Class: worker

## Summary

Keep the same tab labels, order, destinations and locations within each tab. Route local subjects to canonical pages. Let players choose a mine when needed.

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

- mine/campaign/hours/cabinet.c
- mine/campaign/hours/cabinet.h
- mine/campaign/menu/
- mine/campaign/hours/hours_pages.c
- mine/campaign/navigation.c
- mine/campaign/album.h

## Acceptance Criteria

- Keep the same tab labels, order, destinations and locations within each tab. Route local subjects to canonical pages. Let players choose a mine when needed.
- Compare identical master entries from a working pit, street, world, remote site and record. Explain inaccessible duties and never move the party for free.

## Validation Notes

Compare identical master entries from a working pit, street, world, remote site and record. Explain inaccessible duties and never move the party for free.

## Execution Evidence

- acceptance/undertaking-edition/context/core/replay.py
- acceptance/undertaking-edition/release/verification.json
