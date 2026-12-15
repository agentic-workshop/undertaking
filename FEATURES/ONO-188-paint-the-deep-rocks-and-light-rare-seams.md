# ONO-188 Paint the deep rocks and light rare seams

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_strata
Satisfies Gates:
Owner Surface: hours-strata
Delegation Class: worker

## Summary

Give water, caverns, bedrock, fuel and mineral variants distinct cuts and movement on the two lenses. Use native tile budgets and verify shimmer.

## Why This Exists

JC requested a full native expansion across House, city, frontier and mines. Paint the deep rocks and light rare seams.

## Dependency Notes

Depends on: ONO-170

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/hours/strata.mjs
- mine/campaign/hours/stone.c
- acceptance/undertaking-hours/strata/

## Acceptance Criteria

- Give water, caverns, bedrock, fuel and mineral variants distinct cuts and movement on the two lenses. Use native tile budgets and verify shimmer.

## Play and integration

Render a consistent geological key at both scales. Give uncommon minerals a bright moving edge independent of the reticle. Change sparse cells rather than invalidating an entire camera per frame.

Related work includes [ONO-187](ONO-187-cut-caverns-aquifers-and-hard-strata-into-the-mountain.md), [ONO-191](ONO-191-make-permanent-machinery-part-of-the-mine-tile-map.md), [ONO-225](ONO-225-prove-simultaneous-dense-placements-giant-motion-and-staff.md).

## Validation Notes

Observe motion over time, pan away, zoom back, exhaust a deposit. Check that stock remains readable and the old glint is gone after depletion.

Retain inputs and outcomes under `acceptance/undertaking-hours/strata/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/strata/README.md
