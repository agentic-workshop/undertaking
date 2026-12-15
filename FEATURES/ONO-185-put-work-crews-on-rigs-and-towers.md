# ONO-185 Put work crews on rigs and towers

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_crews
Satisfies Gates:
Owner Surface: hours-crews
Delegation Class: worker

## Summary

Hire, post, relieve and pay shifts of staff. Vacant equipment stops. Personal command and remote books agree. Show the actual crew, rates, condition and decisions.

## Why This Exists

JC requested a full native expansion across House, city, frontier and mines. Put work crews on rigs and towers.

## Dependency Notes

Depends on: ONO-170

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/hours/crews.c
- mine/campaign/hours/roster_pit.c
- mine/src/sim.c
- acceptance/undertaking-hours/crews/

## Acceptance Criteria

- Hire, post, relieve and pay shifts of staff. Vacant equipment stops. Personal command and remote books agree. Show the actual crew, rates, condition and decisions.

## Play and integration

A worker and a steward have different jobs. Show head count, vacancy, active assignment and total pay. The owner can choose which station is idle. Relieve or move a worker without erasing accumulated work or cargo.

Related work includes [ONO-186](ONO-186-fire-the-boilers-with-bought-or-mined-coal.md), [ONO-191](ONO-191-make-permanent-machinery-part-of-the-mine-tile-map.md), [ONO-220](ONO-220-make-the-field-panel-a-route-into-the-same-registers.md), [ONO-224](ONO-224-verify-paid-labour-and-fuel-by-both-clocks.md).

## Validation Notes

Compare the same drill with and without a hand. Do the same for a tower. Hire and release a second worker. Compare payroll and banked mine state with motion visible.

Retain inputs and outcomes under `acceptance/undertaking-hours/crews/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/crews/README.md
