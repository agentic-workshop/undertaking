# ONO-159 Settle Exchange lots against shelf demand

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: balance_market
Satisfies Gates:
Owner Surface: balance-market
Delegation Class: worker

## Summary

Let actual public stock set a four-unit raw or sixteen-unit finished bid band.

## Why This Exists

JC requested the recommended balance trials after the two-pit playthrough. Keep adjustments on the feature branch for review.

## Dependency Notes

Depends on: ONO-151

## Read Scope

- mine/
- acceptance/undertaking-balance/
- acceptance/undertaking-pit-books/
- acceptance/undertaking-trials/

## Write Scope

- mine/campaign/trade.c
- mine/campaign/exchange.c
- mine/campaign/trial/market.inc
- acceptance/undertaking-trials/market/

## Acceptance Criteria

- Show next and marginal bids, accurate lot totals and receipts. No lot slicing advantage. Preserve cash ceilings, buy quotes, freight and the control rules.

## Validation Notes

Compare 21 Ichor to the $399 original, single and bulk settlements, stock boundaries, overflow and visible prices.

## Execution Evidence

- acceptance/undertaking-trials/market/README.md
- acceptance/undertaking-trials/market/market_test.c
- acceptance/undertaking-trials/qa/host.json
- acceptance/undertaking-trials/journeys/exchange/trace.json
