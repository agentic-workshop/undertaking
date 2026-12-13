# ONO-143 Compare mining income with rival investments

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: economy_returns
Satisfies Gates:
Owner Surface: economy-returns
Delegation Class: worker

## Summary

Test whether a second mine removes the cost of town purchases under the ordinary opening rules.

## Why This Exists

Measure how the House can outgrow its first pit while preserving tradeoffs in money and attention.

## Dependency Notes

Depends on: ONO-135

## Read Scope

- mine/
- acceptance/undertaking-survey/

## Write Scope

- acceptance/undertaking-balance/returns/

## Acceptance Criteria

- Use reproducible native campaigns to compare one and two developed mines with alternative investments and waiting. Count cash, time, payments, capital and failed orders at matched horizons. Include the seven reference deeds and publish summaries and reproducible data.

## Validation Notes

Rebuild against the unchanged C rules. Check legal orders, reproducible aggregates and resource conservation.

## Execution Evidence

- acceptance/undertaking-balance/returns/README.md
- acceptance/undertaking-balance/returns/results.json
