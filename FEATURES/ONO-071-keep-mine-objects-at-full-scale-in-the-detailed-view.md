# ONO-071 Keep mine objects at full scale in the detailed view

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: sprites
Satisfies Gates:
Owner Surface: campaign-sprites
Delegation Class: worker

## Summary

Keep mine objects at full scale in the detailed view for the Undertaking campaign.

## Why This Exists

JC found that populated galleries shrink machinery, wagons and the lift to a single tile.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- mine/

## Write Scope

- mine/campaign/mine/actors.mjs
- mine/campaign/sprite_test.py
- mine/campaign/actors.c
- acceptance/undertaking-campaign/sprites/

## Acceptance Criteria

- Draw full bodies at the 24 pixel cell scale even when machines compete on the same scanline. Avoid dropping moving cues. Keep the 1x game intact.

## Validation Notes

Replay the reported scene at depth twelve plus denser and sparse layouts. Inspect actual pixels, sprite limits, camera, clipping, timing and state equality.

## Execution Evidence

- acceptance/undertaking-campaign/sprites/ONO-071.json
