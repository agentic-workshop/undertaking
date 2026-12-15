# ONO-186 Fire the boilers with bought or mined coal

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_fuel
Satisfies Gates:
Owner Surface: hours-fuel
Delegation Class: worker

## Summary

Consume a finite pit bunker, work accessible fuel deposits or order fuel at changing regional prices. Show receipts, shortages and recovery without duplicating fuel or ore.

## Why This Exists

JC requested a full native expansion across House, city, frontier and mines. Fire the boilers with bought or mined coal.

## Dependency Notes

Depends on: ONO-170

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/hours/fuel.c
- mine/src/sim_freight.c
- acceptance/undertaking-hours/fuel/

## Acceptance Criteria

- Consume a finite pit bunker, work accessible fuel deposits or order fuel at changing regional prices. Show receipts, shortages and recovery without duplicating fuel or ore.

## Play and integration

Protect the opening boiler. Charge subsequent consumption to the pit bunker. Buy stock or work coal with a staffed drill. A unit used as fuel cannot reach the ore truck as a second sale.

Related work includes [ONO-182](ONO-182-trade-into-a-changing-regional-market.md), [ONO-185](ONO-185-put-work-crews-on-rigs-and-towers.md), [ONO-187](ONO-187-cut-caverns-aquifers-and-hard-strata-into-the-mountain.md), [ONO-224](ONO-224-verify-paid-labour-and-fuel-by-both-clocks.md).

## Validation Notes

Run the bunker down. Test both supply choices, a poor owner and a mine without a crew. Observe movement resume, the signed price and the change in ordinary ore freight.

Retain inputs and outcomes under `acceptance/undertaking-hours/fuel/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/fuel/README.md
