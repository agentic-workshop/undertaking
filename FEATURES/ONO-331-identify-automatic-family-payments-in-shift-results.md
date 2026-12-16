# ONO-331 Identify automatic family payments in shift results

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: steward_loans
Satisfies Gates:
Owner Surface: hours-loans
Delegation Class: worker

## Summary

Explain automatic payment before and after signing. Identify the family and its return separately from the change in House cash. Keep the right result for several shifts, several notes and no note. Keep the save format and the existing economics.

## Why This Exists

A player had to repeat four shifts without a loan to distinguish a $37 repayment from the $80 change in House cash.

## Dependency Notes

Depends on: ONO-328, ONO-329

## Read Scope

- mine/campaign/
- acceptance/undertaking-stewards/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/desk.c
- mine/campaign/directory.c
- mine/campaign/navigation.c
- mine/campaign/hours/finance.inc
- mine/campaign/hours/signing.c
- mine/campaign/hours/statements.inc
- mine/campaign/album.h
- mine/campaign/council.c
- mine/campaign/hours/hours_pages.c
- mine/campaign/finance.c
- mine/campaign/menu/entries/civic.json
- acceptance/undertaking-stewards/journeys/family_loan.py
- acceptance/undertaking-stewards/journeys/repayments.py

## Acceptance Criteria

- Drive the loan from opening through maturity and a further shift. Verify payment, profit, timing, on-screen label and a matched cancellation. Include multi-note and multi-shift cases.

## Validation Notes

Drive the loan from opening through maturity and a further shift. Verify payment, profit, timing, on-screen label and a matched cancellation. Include multi-note and multi-shift cases.

## Execution Evidence

- mine/campaign/desk.c
- mine/campaign/navigation.c
- mine/campaign/council.c
- mine/campaign/directory.c
- mine/campaign/hours/navigation.inc
- mine/campaign/hours/standing.h
- mine/campaign/hours/finance.inc
- acceptance/undertaking-navigation/cash/lease.py
- acceptance/undertaking-stewards/journeys/family_loan.py
- acceptance/undertaking-stewards/journeys/repayments.py
- acceptance/undertaking-stewards/journeys/evidence.py
- acceptance/undertaking-stewards/journeys/review/verify_receipts.py
- acceptance/undertaking-stewards/qualification/lending.json
- acceptance/undertaking-stewards/qualification/repayments.json
- acceptance/undertaking-stewards/qualification/browser-receipts.json
- acceptance/undertaking-stewards/qualification/lcd/loan-offers.png
- acceptance/undertaking-stewards/qualification/lcd/loan-control.png
- acceptance/undertaking-stewards/qualification/lcd/partial-loss.png
- acceptance/undertaking-stewards/qualification/lcd/four-family-repayments-restored.png
- acceptance/undertaking-stewards/qualification/lcd/renewal-loss-repayment.png
