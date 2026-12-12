# ONO-099 Show the true cost and return to the corrected order

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: receipts
Satisfies Gates:
Owner Surface: campaign-receipts
Delegation Class: worker

## Summary

Show the true cost and return to the corrected order for the Undertaking campaign.

## Why This Exists

Pad play on B71D and 9B46 exposed obsolete refusals, a second offer of an installed east drill and several quotes where held stock looked like the price.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- mine/

## Write Scope

- mine/campaign/land.c
- mine/campaign/estates.c
- mine/campaign/navigation.c
- mine/campaign/borough.c
- mine/campaign/conclusion.c
- mine/campaign/desk.c
- mine/campaign/return_test.py
- mine/campaign/risk_test.py
- mine/house/screen.c
- mine/src/book.c
- acceptance/undertaking-campaign/receipts/

## Acceptance Criteria

- Return from recovery to the actual order. State the amount consumed and stock separately. Do not resell an installed gallery or exhausted theft. Describe report-based surety, responsibilities, travel and loan obligations accurately.

## Validation Notes

Reproduce the stale rejection under a hearing deadline and after recruiting. Verify cancellations, layout extremes, paid gallery and capped action. Play through the resulting menus, including a summit.

## Execution Evidence

- acceptance/undertaking-campaign/receipts/ONO-099.json
