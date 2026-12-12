# ONO-079 Keep the shaft visible while loaded freight moves

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: continuity
Satisfies Gates:
Owner Surface: campaign-continuity
Delegation Class: worker

## Summary

Keep the shaft visible while loaded freight moves for the Undertaking campaign.

## Why This Exists

Simultaneous movement updates more tiles than the original overlap queue. A valid busy shift must not become a blank field.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- mine/

## Write Scope

- mine/src/hal.c
- mine/src/zoom_render.c
- mine/campaign/continuity_test.py
- acceptance/undertaking-campaign/continuity/

## Acceptance Criteria

- Keep the mine in view after entering a crowded shift at 3x. Exercise the east and west galleries with cargo in flight and the deep lift at multiple heights.

## Validation Notes

Cold boot the deep route and hold the pad after the photographed stops. Count flat fields and check anchored images, movement and scanline limits.

## Execution Evidence

- acceptance/undertaking-campaign/continuity/ONO-079.json
