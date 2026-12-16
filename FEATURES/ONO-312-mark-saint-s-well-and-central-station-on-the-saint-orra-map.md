# ONO-312 Mark Saint's Well and Central Station on the Saint Orra map

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_navigation_well
Satisfies Gates:
Owner Surface: hours-navigation-well
Delegation Class: worker

## Summary

Give both sites a permanent distinct streetscape, plan symbol, reticle identity and directory locator. Preserve earlier journal blocks, road and canal continuity, rents and concessions.

## Why This Exists

JC wants one continuous Saint Orra and recognisable controls from the first journey through the final investigation.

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

- mine/campaign/streets.h
- mine/campaign/cityscape.c
- mine/campaign/cityscape.h
- mine/campaign/scenery/city.mjs
- mine/campaign/blocks.c
- mine/campaign/menu/places.c
- acceptance/undertaking-edition/well/map/

## Acceptance Criteria

- Give both sites a permanent distinct streetscape, plan symbol, reticle identity and directory locator. Preserve earlier journal blocks, road and canal continuity, rents and concessions.
- Check the layout for all seed bit patterns, verify both lenses, a remote city view and a local visit without acquiring or moving any block.

## Validation Notes

Check the layout for all seed bit patterns, verify both lenses, a remote city view and a local visit without acquiring or moving any block.

## Execution Evidence

- acceptance/undertaking-edition/well/map/replay.py
- acceptance/undertaking-edition/release/verification.json
