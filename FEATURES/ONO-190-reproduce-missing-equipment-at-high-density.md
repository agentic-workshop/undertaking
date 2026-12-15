# ONO-190 Reproduce missing equipment at high density

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_crowding
Satisfies Gates:
Owner Surface: hours-crowding
Delegation Class: worker

## Summary

Demonstrate an actual gap or bound with a replay on the signed build. Compare state, tile map, object selection, overlaps and both scales. Retain a failing fixture for regression.

## Why This Exists

JC requested a full native expansion across House, city, frontier and mines. Reproduce missing equipment at high density.

## Dependency Notes

Depends on: ONO-170

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- acceptance/undertaking-hours/crowding/

## Acceptance Criteria

- Demonstrate an actual gap or bound with a replay on the signed build. Compare state, tile map, object selection, overlaps and both scales. Retain a failing fixture for regression.

## Play and integration

Count all twenty-four legal machine slots separately from displayed art. Retain a failure even when global object slots are available and identify any legitimate temporary occlusion by a cart.

Related work includes [ONO-191](ONO-191-make-permanent-machinery-part-of-the-mine-tile-map.md), [ONO-192](ONO-192-animate-miners-and-oversize-bodies-within-scanline-limits.md), [ONO-225](ONO-225-prove-simultaneous-dense-placements-giant-motion-and-staff.md).

## Validation Notes

Record the exact input sequence, machine coordinates, OAM and pixels. Compare the same scene on both lenses and revisit it after the compositor changes.

Retain inputs and outcomes under `acceptance/undertaking-hours/crowding/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/crowding/README.md
