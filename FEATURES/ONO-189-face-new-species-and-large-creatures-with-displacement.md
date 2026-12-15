# ONO-189 Face new species and large creatures with displacement

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_beasts
Satisfies Gates:
Owner Surface: hours-beasts
Delegation Class: worker

## Summary

Add distinct behaviours and larger dangerous forms with observable legal pushing, counterplay and bounded spawning. Preserve accounts and test collisions at boundaries.

## Why This Exists

JC requested a full native expansion across House, city, frontier and mines. Face new species and large creatures with displacement.

## Dependency Notes

Depends on: ONO-170

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/src/sim_combat.c
- mine/src/sim.h
- mine/campaign/hours/beasts.c
- acceptance/undertaking-hours/beasts/

## Acceptance Criteria

- Add distinct behaviours and larger dangerous forms with observable legal pushing, counterplay and bounded spawning. Preserve accounts and test collisions at boundaries.

## Play and integration

Differentiate movement or attacks as well as silhouettes. At least two larger forms must exert force visible in the model. Respect world limits, holes, existing occupancy, the freight state and the three-active-enemy budget.

Related work includes [ONO-185](ONO-185-put-work-crews-on-rigs-and-towers.md), [ONO-192](ONO-192-animate-miners-and-oversize-bodies-within-scanline-limits.md), [ONO-213](ONO-213-apply-engineering-patents-on-the-live-mine-clock.md), [ONO-225](ONO-225-prove-simultaneous-dense-placements-giant-motion-and-staff.md).

## Validation Notes

Use a clear target and a blocked target. Record the before and after coordinates, damage or pause, compare staffed defence and preserve all cargo. Resume with a large enemy on the field.

Retain inputs and outcomes under `acceptance/undertaking-hours/beasts/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/beasts/README.md
