# ONO-284 Write and fit the voices of assigned mine hands

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_barks
Satisfies Gates:
Owner Surface: hours-nav-barks
Delegation Class: worker

## Summary

Give workers a distinctive voice as a shift changes from calm to pressure, contact, panic and relief.

## Why This Exists

The mine feels inhabited when the people working it can react to their circumstances.

## Dependency Notes

Depends on: ONO-253

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/campaign/menu/hands*
- mine/campaign/menu/speech*
- acceptance/undertaking-navigation/voices/
- mine/campaign/menu/voices*
- mine/campaign/hours/crews.c
- mine/campaign/hours/workers.h

## Acceptance Criteria

- Author short clear lines for work and real financial, fuel, machine and creature conditions. Distinguish the seven intruders and the hands facing them.
- Only speak for a present posted hand. No false bill, danger, hidden patron or unearned event. Avoid repetitive lines.

## Validation Notes

Validate width and trigger vocabulary, then inspect natural sequences on the LCD.

## Execution Evidence

- acceptance/undertaking-navigation/voices/lines/README.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
- acceptance/undertaking-navigation/voices/lines/calm-shift.json
