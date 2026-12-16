# ONO-268 Clarify Mine Works and give each mine action one route

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_works
Satisfies Gates:
Owner Surface: hours-nav-works
Delegation Class: worker

## Summary

Replace ambiguous cash rows and overlapping crew, plan and service routes.

## Why This Exists

Players need to see which account pays before signing and how to reach a register.

## Dependency Notes

Depends on: ONO-253

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/campaign/land.c
- mine/campaign/hours/roster_pit.c
- mine/campaign/hours/plans.c
- mine/campaign/hours/crews.c
- mine/campaign/hours/fuel.c
- mine/campaign/hours/statement*
- acceptance/undertaking-navigation/writing/works*

## Acceptance Criteria

- Show the exact manual transfer, balance left in the mine, automatic sale rule, arrears and unavailable deposits clearly.
- Consolidate local commands and use explicit time or quote labels for work. Preserve the same economy.

## Validation Notes

Replay the reported $52 example and inspect crew, fuel, patrol and work prompts.

## Execution Evidence

- acceptance/undertaking-navigation/cash/status.json
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
