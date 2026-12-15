# ONO-232 Authorise coal deliveries at a price ceiling

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_colliery
Satisfies Gates:
Owner Surface: hours-colliery
Delegation Class: worker

## Summary

Give each owned pit a voluntary ceiling for four sacks of coal. Show the trigger, price, local supply, last order and protected House balance. Allow immediate withdrawal.

## Why This Exists

A mine that can afford coal should not demand a repeated visit to buy the same lot. The paired balance study saw better uptime when the owner could delegate cheap purchases.

## Dependency Notes

Depends on: ONO-181, ONO-182, ONO-184, ONO-185, ONO-186, ONO-224

## Read Scope

- mine/
- acceptance/undertaking-hours/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/hours/fuel.c
- mine/campaign/hours/fuel.h
- mine/campaign/hours/coal.inc
- mine/campaign/hours/clock.c
- mine/campaign/hours/hours.c
- mine/campaign/hours/signing.c
- mine/campaign/shifts.c
- acceptance/undertaking-hours/colliery/

## Acceptance Criteria

- Compare a declined, revised, withdrawn and signed instruction. Only the signature consumes time. Test empty, cold, productive and unstaffed claims. Enforce price, pay, debt and reserve limits. Restore the order and spend record after a cold load. Retest on the paired cohort.

## Validation Notes

Compare a declined, revised, withdrawn and signed instruction. Only the signature consumes time. Test empty, cold, productive and unstaffed claims. Enforce price, pay, debt and reserve limits. Restore the order and spend record after a cold load. Retest on the paired cohort. Keep the receipt under acceptance/undertaking-hours/colliery/ and label the tested edition.

## Execution Evidence

- acceptance/undertaking-hours/colliery/README.md
