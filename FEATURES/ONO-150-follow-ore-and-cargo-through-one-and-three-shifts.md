# ONO-150 Follow ore and cargo through one and three shifts

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: pit_shifts
Satisfies Gates:
Owner Surface: pit-shifts
Delegation Class: worker

## Summary

Verify that a working crew can lower a reserve while delivery raises a separate inventory quantity.

## Why This Exists

An owner saw Ichor fall each shift and could not tell whether the warehouse was losing goods.

## Dependency Notes

Depends on: ONO-135

## Read Scope

- mine/
- acceptance/undertaking-survey/

## Write Scope

- acceptance/undertaking-pit-books/shifts/

## Acceptance Criteria

- Check one and three shifts, a same-pit visit, mail delays and a disconnected or exhausted rig. Verify the signed statement and warehouse without changing the rules. Include real pad screenshots.

## Validation Notes

Run the ordinary R8 reference and candidate with the same controller route. Check the balances, timestamps and ore accounting and compare the visible result.

## Execution Evidence

- acceptance/undertaking-pit-books/shifts/README.md
- acceptance/undertaking-pit-books/shifts/receipt.json
