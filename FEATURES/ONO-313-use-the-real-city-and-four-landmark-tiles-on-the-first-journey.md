# ONO-313 Use the real city and four landmark tiles on the first journey

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_navigation_arrival
Satisfies Gates:
Owner Surface: hours-navigation-arrival
Delegation Class: worker

## Summary

Show the real Saint Orra street plan when Inez needs a new lift drum. Four distinct overlays select Exchange Bank, Cinder Club, Central Station and Saint's Well. Station takes the player home.

## Why This Exists

JC wants one continuous Saint Orra and recognisable controls from the first journey through the final investigation.

## Dependency Notes

Depends on: ONO-305, ONO-312

## Read Scope

- mine/campaign/
- mine/src/
- mine/house/
- acceptance/undertaking-navigation/
- acceptance/undertaking-edition/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/menu/arrival.h
- mine/campaign/menu/arrival.c
- mine/house/screen.c
- mine/house/story.c
- mine/campaign/tutorial.c
- acceptance/undertaking-edition/opening/arrival/

## Acceptance Criteria

- Show the real Saint Orra street plan when Inez needs a new lift drum. Four distinct overlays select Exchange Bank, Cinder Club, Central Station and Saint's Well. Station takes the player home.
- Reach all four options by direction in every arrangement, preserve the messenger, time, return focus, loans and the $12 fitting. Compare actual opening and full locations.

## Validation Notes

Reach all four options by direction in every arrangement, preserve the messenger, time, return focus, loans and the $12 fitting. Compare actual opening and full locations.

## Execution Evidence

- acceptance/undertaking-edition/opening/arrival/replay.py
- acceptance/undertaking-edition/release/verification.json
