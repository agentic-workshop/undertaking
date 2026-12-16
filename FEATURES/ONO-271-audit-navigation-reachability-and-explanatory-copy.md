# ONO-271 Audit navigation reachability and explanatory copy

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_coverage
Satisfies Gates:
Owner Surface: hours-nav-coverage
Delegation Class: worker

## Summary

Exercise screens across saved campaigns, settings and long explanations.

## Why This Exists

A shared renderer can hide an unselected option or a continuation.

## Dependency Notes

Depends on: ONO-256, ONO-258, ONO-262, ONO-263, ONO-264, ONO-265, ONO-266, ONO-267, ONO-268, ONO-269, ONO-270

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- acceptance/undertaking-navigation/audit/
- mine/campaign/menu/coverage*

## Acceptance Criteria

- Report missing actions, bad links, orphaned leaves, truncation, misleading prompts and overlapping focus. Repair failures before acceptance.
- Distinguish scripted, unavailable and terminal surfaces from freely navigable pages.

## Validation Notes

Run host checks, controller sweeps and independent LCD inspections with repeatable inputs.

## Execution Evidence

- acceptance/undertaking-navigation/audit/routes/README.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
- acceptance/undertaking-navigation/release/verification.json
