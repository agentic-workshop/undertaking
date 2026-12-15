# ONO-183 Make frontage and transport alter the industrial plan

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_region
Satisfies Gates:
Owner Surface: hours-region
Delegation Class: worker

## Summary

Connect regional express routes, trade, workshop activity and targeted ward service to demand, patronage and profitable delivery opportunities with displayed cost and result.

## Why This Exists

JC requested a full native expansion across House, city, frontier and mines. Make frontage and transport alter the industrial plan.

## Dependency Notes

Depends on: ONO-170

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/tenders.c
- mine/campaign/waybill.c
- mine/campaign/hours/regional.c
- acceptance/undertaking-hours/region/

## Acceptance Criteria

- Connect regional express routes, trade, workshop activity and targeted ward service to demand, patronage and profitable delivery opportunities with displayed cost and result.

## Play and integration

Tie freight value and workshop output to an identifiable recipient. Show why a useful connection alters the gross return. A longer or more costly road should sometimes be justified by the contract or ward relationship.

Related work includes [ONO-180](ONO-180-let-families-and-institutions-remember-the-owner.md), [ONO-182](ONO-182-trade-into-a-changing-regional-market.md), [ONO-203](ONO-203-balance-opportunities-across-the-map-and-through-time.md).

## Validation Notes

Compare a route via the relay and a direct route on the same deed. Test an absent connection, delivery at the sixth bell, no stock and repeat payment. Inspect the resulting market and patron.

Retain inputs and outcomes under `acceptance/undertaking-hours/region/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/region/README.md
