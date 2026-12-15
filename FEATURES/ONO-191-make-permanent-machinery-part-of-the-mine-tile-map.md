# ONO-191 Make permanent machinery part of the mine tile map

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_machines
Satisfies Gates:
Owner Surface: hours-machines
Delegation Class: worker

## Summary

Move placed objects and staffed appearances into background layers. Prevent dense placement loss and stale cells. Preserve movement, palettes and 1x and 3x consistency.

## Why This Exists

JC requested a full native expansion across House, city, frontier and mines. Make permanent machinery part of the mine tile map.

## Dependency Notes

Depends on: ONO-170

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/src/render.c
- mine/src/zoom_render.c
- mine/campaign/hours/machines.mjs
- mine/campaign/hours/machinery.c
- acceptance/undertaking-hours/machines/

## Acceptance Criteria

- Move placed objects and staffed appearances into background layers. Prevent dense placement loss and stale cells. Preserve movement, palettes and 1x and 3x consistency.

## Play and integration

A permanent machine must be legible without winning a slot in the moving-object list. Compose the actual equipment, base and rail in the background. Preserve the worker cue when present, with a clear vacancy in its absence.

Related work includes [ONO-185](ONO-185-put-work-crews-on-rigs-and-towers.md), [ONO-188](ONO-188-paint-the-deep-rocks-and-light-rare-seams.md), [ONO-190](ONO-190-reproduce-missing-equipment-at-high-density.md), [ONO-192](ONO-192-animate-miners-and-oversize-bodies-within-scanline-limits.md), [ONO-225](ONO-225-prove-simultaneous-dense-placements-giant-motion-and-staff.md).

## Validation Notes

Use the density fixture under maximum object traffic. Check revisions after adding and removing, animated state, pan and zoom, and stationary parts after a train passes.

Retain inputs and outcomes under `acceptance/undertaking-hours/machines/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/machines/README.md
