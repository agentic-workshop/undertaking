# ONO-290 Let posted hands protect the mine on away shifts

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_away
Satisfies Gates:
Owner Surface: hours-nav-away
Delegation Class: worker

## Summary

Let eligible posted hands reduce harm from the Wilds during office shifts through existing incident resolution.

## Why This Exists

A paid team should offer some protection without a tower when the player visits the city.

## Dependency Notes

Depends on: ONO-286, ONO-287

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/campaign/shifts.c
- mine/campaign/hours/risk.h
- mine/campaign/hours/risk.c
- mine/campaign/hours/watch.c
- mine/campaign/menu/entries/study.json
- mine/campaign/menu/entries/civic.json
- acceptance/undertaking-navigation/response/away/

## Acceptance Criteria

- Require a staffed intact drill, a funded payroll, no debt and no working tower cover. Reduce severity by at most one, at a rank-dependent threshold. No extra random draw, field tick or wage.
- Explain the limit and rank in the risk sheet and linked notes. Never disclose an undispatched result. No changes to the other three hazards, city or transport sites.

## Validation Notes

Test the six ranks, gate conditions, other hazards, receipts, deterministic replay and ordinary save compatibility.

## Execution Evidence

- acceptance/undertaking-navigation/response/away/report.json
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
- acceptance/undertaking-navigation/response/away/README.md
