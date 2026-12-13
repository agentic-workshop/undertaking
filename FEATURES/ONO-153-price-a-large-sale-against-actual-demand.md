# ONO-153 Price a large sale against actual demand

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: economy_market
Satisfies Gates:
Owner Surface: economy-market
Delegation Class: worker

## Summary

Test whether a declining Exchange bid for abundant goods can restore the choice between production and immediate liquidation.

## Why This Exists

Make the economic playtest and its results reproducible on the game that players receive.

## Dependency Notes

Depends on: ONO-146, ONO-143

## Read Scope

- mine/
- acceptance/undertaking-survey/

## Write Scope

- acceptance/undertaking-balance/market/

## Acceptance Criteria

- Model signed lots, repeated single sales, store capacity, daily clearing, freight orders, and the incentive to use raw samples. Compare unchanged R8 with candidate quotes in host tests only. Include a wage-funded alternative and a manufacturer.

## Validation Notes

Check exact integer proceeds, rejection and lot splitting, and match the unmodified baseline before interpreting the variants.

## Execution Evidence

- acceptance/undertaking-balance/market/README.md
- acceptance/undertaking-balance/market/results.json
