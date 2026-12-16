# ONO-303 Turn every city square into a safe contextual menu

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_navigation_street
Satisfies Gates:
Owner Surface: hours-navigation-street
Delegation Class: worker

## Summary

Open relevant actions at the precise institution, workshop or parcel. Retain inspection when away. Require physical presence for local business.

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

- mine/campaign/menu/places.c
- mine/campaign/menu/places.h
- mine/campaign/blocks.c
- mine/campaign/menu/settings.c
- mine/campaign/navigation.c
- acceptance/undertaking-edition/context/town/

## Acceptance Criteria

- Open relevant actions at the precise institution, workshop or parcel. Retain inspection when away. Require physical presence for local business.
- Check named sites, owned and unclaimed blocks, roads, canals and marsh, both overlays, access at a distance and exact cancellation.

## Validation Notes

Check named sites, owned and unclaimed blocks, roads, canals and marsh, both overlays, access at a distance and exact cancellation.

## Execution Evidence

- acceptance/undertaking-edition/context/places/replay.py
- acceptance/undertaking-edition/release/verification.json
