# ONO-276 Warn before spending into payroll or emptying the mine

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_consent
Satisfies Gates:
Owner Surface: hours-nav-consent
Delegation Class: worker

## Summary

Show cash after the order, the expense point and the risk. Allow cancellation or a deliberate commitment.

## Why This Exists

Spending the last dollar can be a useful risk, but it must be an informed action.

## Dependency Notes

Depends on: ONO-274, ONO-257

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/src/ui.c
- mine/src/ui.h
- mine/campaign/hours/signing.c
- mine/campaign/menu/warning*
- mine/campaign/hours/closing.c
- acceptance/undertaking-navigation/warnings/

## Acceptance Criteria

- Use a safe initial selection, require a fresh choice to spend below the line, and revalidate the purchase. Distinguish existing borrowing from insufficient money.
- Cancel and held exit preserve funds and the order origin. Confirm spends exactly once. Keep normal purchases free of extra warnings and make voluntary transfers explicit.

## Validation Notes

Exercise construction, essential and ordinary repair, insufficient cash, empty transfer, payroll and arrears.

## Execution Evidence

- acceptance/undertaking-navigation/warnings/README.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
- acceptance/undertaking-navigation/cash/flows.py
- acceptance/undertaking-navigation/cash/crew_guard.py
