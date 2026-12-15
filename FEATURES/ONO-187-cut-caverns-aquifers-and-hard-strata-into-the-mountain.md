# ONO-187 Cut caverns, aquifers and hard strata into the mountain

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_geology
Satisfies Gates:
Owner Surface: hours-geology
Delegation Class: worker

## Summary

Generate readable geology from the lease, constrain real excavation with obstacles and water, protect starter access, reward rarer deposits and retain excavations and depletion.

## Why This Exists

JC requested a full native expansion across House, city, frontier and mines. Cut caverns, aquifers and hard strata into the mountain.

## Dependency Notes

Depends on: ONO-170

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/src/world.c
- mine/src/world_ore.c
- mine/src/world.h
- mine/campaign/hours/geology.c
- acceptance/undertaking-hours/geology/

## Acceptance Criteria

- Generate readable geology from the lease, constrain real excavation with obstacles and water, protect starter access, reward rarer deposits and retain excavations and depletion.

## Play and integration

Geology is reproducible from the lease. A cavern changes the cost or available space. Water requires a real answer. Some rock is impassable. Different strata have distinct useful seams. Preserve a route to the first sale and room for recovery.

Related work includes [ONO-184](ONO-184-commission-living-mine-plans-in-place-of-the-east-order.md), [ONO-186](ONO-186-fire-the-boilers-with-bought-or-mined-coal.md), [ONO-188](ONO-188-paint-the-deep-rocks-and-light-rare-seams.md), [ONO-213](ONO-213-apply-engineering-patents-on-the-live-mine-clock.md).

## Validation Notes

Sample shallow and deep geology over the deed space. Check blocked attempts leave the till and terrain unchanged. Drain, route around or expose obstacles and compare a loaded claim with its original.

Retain inputs and outcomes under `acceptance/undertaking-hours/geology/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/geology/README.md
