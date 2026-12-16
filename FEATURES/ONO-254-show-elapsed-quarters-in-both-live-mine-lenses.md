# ONO-254 Show elapsed quarters in both live mine lenses

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_dial
Satisfies Gates:
Owner Surface: hours-nav-dial
Delegation Class: worker

## Summary

Advance the brass dial through all four quarters of the running mine shift.

## Why This Exists

The old dial showed time spent signing orders while the live mine moved on.

## Dependency Notes

Depends on: ONO-253

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/src/hud.c
- mine/campaign/letters.c
- mine/campaign/hours/shift_dial.c
- mine/campaign/hours/shift_dial.h
- mine/campaign/hours/dial.mjs
- acceptance/undertaking-navigation/clock/

## Acceptance Criteria

- Show the same elapsed mine time at both scales. Check each boundary, wrap, number change, pause and lens switch.
- Keep signed order time independent and unchanged on return. Stay within VRAM, OAM and timing budgets.

## Validation Notes

Compare native dial crops with live field ticks and verify the order clock before and after.

## Execution Evidence

- acceptance/undertaking-navigation/clock/report-final.json
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
- acceptance/undertaking-navigation/clock/README.md
