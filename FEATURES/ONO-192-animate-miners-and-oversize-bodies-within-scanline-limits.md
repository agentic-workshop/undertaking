# ONO-192 Animate miners and oversize bodies within scanline limits

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_actors
Satisfies Gates:
Owner Surface: hours-actors
Delegation Class: worker

## Summary

Show occupants, new monsters and visible displacement with stable silhouettes. Leave sprite capacity for moving freight, reticle and combat. Exercise crowded scenes, pan and zoom.

## Why This Exists

JC requested a full native expansion across House, city, frontier and mines. Animate miners and oversize bodies within scanline limits.

## Dependency Notes

Depends on: ONO-170

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/actors.c
- mine/campaign/hours/actors.mjs
- mine/campaign/hours/giants.c
- acceptance/undertaking-hours/actors/

## Acceptance Criteria

- Show occupants, new monsters and visible displacement with stable silhouettes. Leave sprite capacity for moving freight, reticle and combat. Exercise crowded scenes, pan and zoom.

## Play and integration

Reserve moving-object capacity for reticle, lift, freight and real threats. Treat the body as one admission decision. A large form must occupy visibly more space at both scales. Staff silhouettes should agree with the roster.

Related work includes [ONO-185](ONO-185-put-work-crews-on-rigs-and-towers.md), [ONO-189](ONO-189-face-new-species-and-large-creatures-with-displacement.md), [ONO-191](ONO-191-make-permanent-machinery-part-of-the-mine-tile-map.md), [ONO-225](ONO-225-prove-simultaneous-dense-placements-giant-motion-and-staff.md).

## Validation Notes

Compare native frames before and after contact. Check edge clipping, no orphan heads or feet, assignment feedback and the maximum line count under simultaneous motion.

Retain inputs and outcomes under `acceptance/undertaking-hours/actors/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/actors/README.md
