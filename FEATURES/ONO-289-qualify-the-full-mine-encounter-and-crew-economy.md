# ONO-289 Qualify the full mine encounter and crew economy

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_encounters
Satisfies Gates:
Owner Surface: hours-nav-encounters
Delegation Class: worker

## Summary

Test speech, crew defence, research, equipment and new monsters as one playable sequence.

## Why This Exists

The scene must still read when all the systems are active.

## Dependency Notes

Depends on: ONO-283, ONO-285, ONO-287, ONO-288, ONO-279, ONO-290

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- acceptance/undertaking-navigation/response/
- acceptance/undertaking-navigation/otherworld/
- acceptance/undertaking-navigation/voices/
- acceptance/undertaking-navigation/audit/
- mine/campaign/speech_check.py
- mine/campaign/camera_test.py
- mine/src/render.c
- acceptance/undertaking-navigation/audit/overview/
- acceptance/undertaking-navigation/audit/raster/
- acceptance/undertaking-navigation/warnings/pacing.py
- acceptance/undertaking-hours/qualification/pacing/replay.py

## Acceptance Criteria

- Compare survival, time lost, damage and wages in reproducible trials. Include busy and quiet mines, both scales and suspended books.
- Keep the story and journal stable and preserve controller and field budgets. Record any fixture assumptions.

## Validation Notes

Run native, host and offline tests, inspect exact art and revise wording and balance before release.

## Execution Evidence

- acceptance/undertaking-navigation/response/README.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
- acceptance/undertaking-navigation/response/film/natural.json
- acceptance/undertaking-navigation/response/integration/comparison.md
- acceptance/undertaking-navigation/response/practice/report.json
- acceptance/undertaking-navigation/release/kit-qa.json
