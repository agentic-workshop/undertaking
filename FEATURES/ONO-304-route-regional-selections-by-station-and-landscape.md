# ONO-304 Route regional selections by station and landscape

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_navigation_region
Satisfies Gates:
Owner Surface: hours-navigation-region
Delegation Class: worker

## Summary

Use a regional selection to open appropriate holdings, visits, rail planning, route costs and records. Handle the current location and wild land explicitly.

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
- mine/campaign/land.c
- mine/campaign/navigation.c
- acceptance/undertaking-edition/context/region/

## Acceptance Criteria

- Use a regional selection to open appropriate holdings, visits, rail planning, route costs and records. Handle the current location and wild land explicitly.
- Check local and remote sites, an unowned lease, unnamed country, a rail pair and a rejected endpoint. Keep the reticle and anchor on back. No time passes before departure.

## Validation Notes

Check local and remote sites, an unowned lease, unnamed country, a rail pair and a rejected endpoint. Keep the reticle and anchor on back. No time passes before departure.

## Execution Evidence

- acceptance/undertaking-edition/context/places/replay.py
- acceptance/undertaking-edition/release/verification.json
