# ONO-252 Trace four controller journeys before changing menus

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_journeys
Satisfies Gates:
Owner Surface: hours-nav-journeys
Delegation Class: worker

## Summary

Follow a mine, a stewardship, a trade and a civic case using independent controller sessions.

## Why This Exists

A path that looks clear in source can lose the player after one button.

## Dependency Notes

Depends on: ONO-250

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- acceptance/undertaking-navigation/before/

## Acceptance Criteria

- Record goals, button sequences, expected destinations, outcomes and recovery. Bind the four reports to the original Clock ROM.
- Preserve reproducible inputs and native screen evidence for each finding.

## Validation Notes

Replay the pad traces and compare native screen captures.

## Execution Evidence

- acceptance/undertaking-navigation/before/README.md
- acceptance/undertaking-navigation/before/mine/report.md
- acceptance/undertaking-navigation/before/house/report.md
- acceptance/undertaking-navigation/before/trade/report.md
- acceptance/undertaking-navigation/before/civic/report.md
