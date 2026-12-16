# ONO-329 Explain sale deductions and settled mine debt

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: steward_cash_records
Satisfies Gates:
Owner Surface: hours-cash_records
Delegation Class: worker

## Summary

Show when a creditor still takes money. Distinguish the latest recorded costs from all payments during a live shift.

## Why This Exists

A cleared note still displayed the old deduction rule. A sale after a shift bell could show zero costs after wages had been paid and recorded earlier.

## Dependency Notes

Depends on: ONO-317, ONO-328

## Read Scope

- mine/campaign/
- mine/src/
- acceptance/undertaking-edition/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/land.c
- mine/campaign/hours/sheets.c
- mine/campaign/hours/statements.inc
- mine/campaign/menu/entries/estate.json
- acceptance/undertaking-stewards/journeys/first_income.py
- acceptance/undertaking-stewards/qualification/
- acceptance/undertaking-edition/after/mine/replay.py
- acceptance/undertaking-hours/help_checks/targets.py
- mine/campaign/menu/entries/controls.json

## Acceptance Criteria

- Use the visible note and the pit statement to explain which account pays the bank and when charges stop. Check that a separately recorded payroll cannot be mistaken for a free shift.
- Start a fresh deed, cancel a transfer that risks wages, settle the note with two truck sales, reload and verify the third sale pays no share. Check the signed balance, visible labels and guide links.

## Validation Notes

Start a fresh deed, cancel a transfer that risks wages, settle the note with two truck sales, reload and verify the third sale pays no share. Check the signed balance, visible labels and guide links.

## Execution Evidence

- acceptance/undertaking-stewards/journeys/first_income.py
- acceptance/undertaking-stewards/qualification/lcd/before-paid-agreement.png
- acceptance/undertaking-stewards/qualification/lcd/first-truck-bank-deduction.png
- acceptance/undertaking-stewards/qualification/lcd/sale-interval.png
- acceptance/undertaking-stewards/qualification/lcd/clear-the-founding-debt.png
- acceptance/undertaking-stewards/qualification/lcd/keep-the-next-truck-sale.png
- acceptance/undertaking-stewards/qualification/README.md
- acceptance/undertaking-stewards/release/guide-check.json
- acceptance/undertaking-stewards/release/Undertaking-Build-002.pdf
