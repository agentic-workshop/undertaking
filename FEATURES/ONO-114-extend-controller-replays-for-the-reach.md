# ONO-114 Extend controller replays for the Reach

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: replay
Satisfies Gates:
Owner Surface: reach-replay
Delegation Class: worker

## Summary

Revisit pre-existing campaign paths and time-sensitive input tests on the new cartridge.

## Why This Exists

JC asked for a growing city, a larger explorable region, railway networks and a tutorial that follows play.

## Dependency Notes

Depends on: ONO-096

## Read Scope

- mine/
- acceptance/

## Write Scope

- mine/campaign/*test.py
- mine/campaign/qualify.py
- acceptance/undertaking-campaign/
- acceptance/undertaking-reach/

## Acceptance Criteria

- Keep legacy functionality under test with authentic controls and generated map coordinates. Preserve all endings and the opening debt requirement. Report any real regressions.

## Validation Notes

Check the relevant host rules and real controller paths against the reviewed cartridge. Retain evidence under acceptance/undertaking-reach/.

## Execution Evidence

- acceptance/undertaking-reach/ONO-114.json
