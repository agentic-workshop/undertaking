# ONO-272 Repeat the four journeys on the menu release

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_retest
Satisfies Gates:
Owner Surface: hours-nav-retest
Delegation Class: worker

## Summary

Let fresh playtesters check the same tasks on the integrated game.

## Why This Exists

A changed screenshot cannot establish a usable return path.

## Dependency Notes

Depends on: ONO-254, ONO-271

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- acceptance/undertaking-navigation/after/
- acceptance/undertaking-navigation/after/house/revisit/

## Acceptance Criteria

- Record the observed route and recovery for the mine, appointment, market and council journeys.
- Test held exit, exact return, contexts and inline terms. Repeat any failures after correction.

## Validation Notes

Verify native captures, actual charges, controller routes and independent reports.

## Execution Evidence

- acceptance/undertaking-navigation/after/README.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
- acceptance/undertaking-navigation/before/README.md
- acceptance/undertaking-navigation/after/house/revisit/fixed/direct/report.json
