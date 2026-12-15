# ONO-181 Count time spent doing business in Saint Orra

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_clock
Satisfies Gates:
Owner Surface: hours-clock
Delegation Class: worker

## Summary

Charge displayed fractions for successful urban signatures and full shifts once. Protect inspection, failure and cancellation. Carry remainders, deliveries and crisis deadlines through saves.

## Why This Exists

JC requested a full native expansion across House, city, frontier and mines. Count time spent doing business in Saint Orra.

## Dependency Notes

Depends on: ONO-170

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/hours/clock.c
- acceptance/undertaking-hours/clock/

## Acceptance Criteria

- Charge displayed fractions for successful urban signatures and full shifts once. Protect inspection, failure and cancellation. Carry remainders, deliveries and crisis deadlines through saves.

## Play and integration

A quarter shift is the unit of short business. Preserve a partial turn across travel and save. Complete an economic order at its quoted price before running any shift it buys. Travel, deliberate waits and actions already stepping the clock cannot also consume fractional time.

Related work includes [ONO-182](ONO-182-trade-into-a-changing-regional-market.md), [ONO-193](ONO-193-keep-a-casebook-of-interlocking-frontier-histories.md), [ONO-227](ONO-227-compare-signed-transactions-across-time-boundaries.md).

## Validation Notes

Try at three quarters with mail, an invoice and a near-expired clock. Cancel, fail and sign separately. Verify that every actual shift triggers exactly one cycle of economy and politics.

Retain inputs and outcomes under `acceptance/undertaking-hours/clock/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/clock/README.md
- acceptance/undertaking-hours/clock/tickets.json
