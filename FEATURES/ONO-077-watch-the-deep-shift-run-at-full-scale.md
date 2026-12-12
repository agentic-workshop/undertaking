# ONO-077 Watch the deep shift run at full scale

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: motion
Satisfies Gates:
Owner Surface: campaign-motion
Delegation Class: worker

## Summary

Watch the deep shift run at full scale for the Undertaking campaign.

## Why This Exists

The detail camera needs to hold up as the freight moves through a busy level.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- mine/

## Write Scope

- mine/campaign/reel.py
- acceptance/undertaking-campaign/motion/

## Acceptance Criteria

- Record original movement from the cartridge using the deep test stream. Include the reported depth and completed grade three freight.

## Validation Notes

Replay from boot with buttons only. Keep the pixels square and ensure output frames are identified by their native indices.

## Execution Evidence

- acceptance/undertaking-campaign/motion/ONO-077.json
