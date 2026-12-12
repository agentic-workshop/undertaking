# ONO-064 Reduce detailed camera latency during a shift

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: motion
Satisfies Gates:
Owner Surface: campaign-motion
Delegation Class: worker

## Summary

Reduce detailed camera latency during a shift for the Undertaking campaign.

## Why This Exists

An industrial skyline should keep its detail and remain responsive on a handheld.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- mine/

## Write Scope

- mine/src/zoom_render.c
- mine/src/render.c
- mine/campaign/mine/elevation.inc
- mine/src/hal.c
- acceptance/undertaking-campaign/motion/

## Acceptance Criteria

- Compare a precise pan and scale change to the campaign baseline. Adopt measured improvements only with intact rendering, command equivalence and cartridge limits.

## Validation Notes

Repeat the ONO-062 camera suite and inspect captured native frames before and after the candidate change.

## Execution Evidence

- acceptance/undertaking-campaign/motion/ONO-064.json
