# ONO-255 Budget the menu overlay and preserve journal compatibility

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_memory
Satisfies Gates:
Owner Surface: hours-nav-memory
Delegation Class: worker

## Summary

Store view settings and short-lived reading state without losing previous journals.

## Why This Exists

The two journal slots and banked field state have tight limits.

## Dependency Notes

Depends on: ONO-253

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/campaign/album.h
- mine/campaign/hours/build.mk
- mine/campaign/menu/layout.h
- mine/campaign/journal.c
- acceptance/undertaking-navigation/memory/

## Acceptance Criteria

- Offer three menu profiles with a usable default. Test save, restart, legacy import and an invalid preference.
- Account for every new byte and verify fixed, switchable and stack budgets.

## Validation Notes

Build with the cartridge verifier and compare saved campaign fields after reopening.

## Execution Evidence

- acceptance/undertaking-navigation/journal/README.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
