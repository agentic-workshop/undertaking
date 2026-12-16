# ONO-274 Tie the mine expense line to its actual crew and debt

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_cash
Satisfies Gates:
Owner Surface: hours-nav-cash
Delegation Class: worker

## Summary

Let the player decide whether to spend the next payroll with a shared cash rule for each mine.

## Why This Exists

Two fixed reserves obscured what the mine actually owed.

## Dependency Notes

Depends on: ONO-253

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/src/sim.c
- mine/src/sim.h
- mine/campaign/hours/shift.inc
- mine/campaign/hours/plans.c
- mine/campaign/estates.c
- mine/campaign/menu/cash*
- acceptance/undertaking-navigation/cash/

## Acceptance Criteria

- Calculate local debt plus one full field payroll. Use the same spare-cash calculation for the regular manual and automatic transfers. Keep distinct House-funded bills separate.
- Allow otherwise affordable mine purchases through the old floor. Preserve affordable limits, existing credit terms and unpaid-wage consequences for each holding.

## Validation Notes

Check zero, one and many hands, debt, active sales, automatic transfers and the spending boundary from both sides.

## Execution Evidence

- acceptance/undertaking-navigation/cash/README.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
