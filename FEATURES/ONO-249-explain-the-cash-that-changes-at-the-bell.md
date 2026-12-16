# ONO-249 Explain the cash that changes at the bell

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_accounts
Satisfies Gates:
Owner Surface: hours-accounts
Delegation Class: worker

## Summary

Reconcile the first sale, trade receipts, wages and remote coal orders where the player spends.

## Why This Exists

Sales, remittances and fuel orders can change the apparently simple result of a decision.

## Dependency Notes

Depends on: ONO-244

## Read Scope

- mine/campaign/
- mine/house/
- mine/src/
- acceptance/undertaking-first-shift/
- acceptance/undertaking-hours/
- PRD.md
- ARCHITECTURE.md
- FEATURES/

## Write Scope

- mine/campaign/exchange.c
- mine/campaign/letters.c
- mine/campaign/hours/
- mine/campaign/land.c
- mine/campaign/finance.c
- mine/campaign/desk.c
- acceptance/undertaking-shift-clock/accounts/
- acceptance/undertaking-shift-clock/playtest/first-shift/paid-work/

## Acceptance Criteria

- Distinguish the price signed from available cash after settlement. Give the first haul and follow-up receipts a visible explanation.
- Show what is needed to fund a standing bid. Retain the selected mine through remote checks and make safer paths easier to find.
- Preserve economic rules and the difference between timestamps, goods in stock and ore underground.

## Validation Notes

Clock Edition `546c5bca` · 16 December 2026. Reconciled the first six ore, the $37 draw, one-dollar remittance, $24 coal funding floor and the signed and settled Exchange purses. Added a warning to a valid last-quarter pit deposit. At 3/4 the test pit sold ore and returned to $28. The next deposit at 0/4 left $52. Two paid work routes and both Vesna returns passed.

## Execution Evidence

- acceptance/undertaking-shift-clock/accounts/README.md
- acceptance/undertaking-shift-clock/accounts/observed.json
- acceptance/undertaking-shift-clock/playtest/first-shift/paid-work/README.md
- acceptance/undertaking-shift-clock/playtest/first-shift/paid-work/observed.json
- acceptance/undertaking-shift-clock/playtest/lessons/baths-return/observed.json
