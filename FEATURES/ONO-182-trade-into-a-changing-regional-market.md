# ONO-182 Trade into a changing regional market

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_market
Satisfies Gates:
Owner Surface: hours-market
Delegation Class: worker

## Summary

Use deed, demand shocks, scarce supply, freight and public orders to move prices. Explain causes, quote whole lots, avoid arbitrage and settle fuel at a visible price.

## Why This Exists

JC requested a full native expansion across House, city, frontier and mines. Trade into a changing regional market.

## Dependency Notes

Depends on: ONO-170

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/trade.c
- mine/campaign/exchange.c
- mine/campaign/hours/market.c
- acceptance/undertaking-hours/market/

## Acceptance Criteria

- Use deed, demand shocks, scarce supply, freight and public orders to move prices. Explain causes, quote whole lots, avoid arbitrage and settle fuel at a visible price.

## Play and integration

Let high stock depress bids and shortages drive buying interest. Expose an identifiable market event and its duration. Refined goods should have a use other than instant resale. Coal can be bought consistently with the public rate.

Related work includes [ONO-181](ONO-181-count-time-spent-doing-business-in-saint-orra.md), [ONO-183](ONO-183-make-frontage-and-transport-alter-the-industrial-plan.md), [ONO-186](ONO-186-fire-the-boilers-with-bought-or-mined-coal.md), [ONO-227](ONO-227-compare-signed-transactions-across-time-boundaries.md).

## Validation Notes

Quote 21 Ichor in one lot and as 11 plus 10 at the same instant. Reprice after supply or time actually changes. Check maximum quantities, receipts, low funds and an empty shelf.

Retain inputs and outcomes under `acceptance/undertaking-hours/market/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/market/README.md
