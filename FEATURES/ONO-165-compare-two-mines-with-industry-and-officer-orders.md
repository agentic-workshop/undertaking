# ONO-165 Compare two mines with industry and officer orders

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: balance_workload
Satisfies Gates:
Owner Surface: balance-workload
Delegation Class: worker

## Summary

Run matched operating plans on legal deeds under each separate and combined rule set.

## Why This Exists

JC requested the recommended balance trials after the two-pit playthrough. Keep adjustments on the feature branch for review.

## Dependency Notes

Depends on: ONO-143, ONO-145, ONO-156

## Read Scope

- mine/
- acceptance/undertaking-balance/
- acceptance/undertaking-pit-books/
- acceptance/undertaking-trials/

## Write Scope

- acceptance/undertaking-trials/workload/

## Acceptance Criteria

- Record paired cash, stock, owner orders and visits, shipment horizons, deaths and breakdowns, along with capital recovery and crafting comparisons. Control for opening choices.

## Validation Notes

Use the real C model, shared seeds and the same time horizons as the earlier study. Check ordinary and grouped orders, controls and conservation.

## Execution Evidence

- acceptance/undertaking-trials/workload/README.md
- acceptance/undertaking-trials/workload/run.py
- acceptance/undertaking-trials/workload/results.json
- acceptance/undertaking-trials/workload/references.csv
