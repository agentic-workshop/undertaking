# ONO-227 Compare signed transactions across time boundaries

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_settlement
Satisfies Gates:
Owner Surface: hours-settlement
Delegation Class: worker

## Summary

Test cash and time on service orders, cancelled tickets, large lots, interest, reputation actions, market reversals, delivery and the last crisis shift. Verify no signature advances twice and no free repeated high-value loop.

## Why This Exists

The settlement ledger must explain the interaction between travel, public prices and the clock.

## Dependency Notes

Depends on: ONO-180, ONO-181, ONO-182, ONO-183, ONO-208

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- acceptance/undertaking-hours/settlement/

## Acceptance Criteria

- Test cash and time on service orders, cancelled tickets, large lots, interest, reputation actions, market reversals, delivery and the last crisis shift. Verify no signature advances twice and no free repeated high-value loop.

## Play and integration

The settlement ledger must explain the interaction between travel, public prices and the clock.

Related work includes [ONO-180](ONO-180-let-families-and-institutions-remember-the-owner.md), [ONO-181](ONO-181-count-time-spent-doing-business-in-saint-orra.md), [ONO-182](ONO-182-trade-into-a-changing-regional-market.md), [ONO-183](ONO-183-make-frontage-and-transport-alter-the-industrial-plan.md), [ONO-208](ONO-208-make-four-types-of-danger-forecast-the-actual-incident.md).

## Validation Notes

Test cash and time on service orders, cancelled tickets, large lots, interest, reputation actions, market reversals, delivery and the last crisis shift. Verify no signature advances twice and no free repeated high-value loop.

Retain inputs and outcomes under `acceptance/undertaking-hours/settlement/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/settlement/README.md
