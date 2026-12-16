# ONO-258 Connect the paused and working pit to the same menu

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_field
Satisfies Gates:
Owner Surface: hours-nav-field
Delegation Class: worker

## Summary

Bring Core, pit commands, help and settings back to the same mine.

## Why This Exists

Settings could abandon pause and a player could spend live time looking for fuel.

## Dependency Notes

Depends on: ONO-257

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/src/ui.c
- mine/campaign/hours/field.c
- mine/campaign/hours/field.h
- mine/campaign/campaign.c
- mine/campaign/menu/field.c

## Acceptance Criteria

- Select opens Core in either lens, while local commands and pause remain reachable. Restore the pointer, lens and active pit.
- Prevent time, order and control leakage through the transition. Preserve lens switching.

## Validation Notes

Compare state before and after reading from both lenses, command and pause.

## Execution Evidence

- acceptance/undertaking-navigation/field/input/README.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
- acceptance/undertaking-navigation/field/early-core.py
