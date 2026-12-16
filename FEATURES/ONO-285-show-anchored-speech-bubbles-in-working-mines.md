# ONO-285 Show anchored speech bubbles in working mines

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_speech
Satisfies Gates:
Owner Surface: hours-nav-speech
Delegation Class: worker

## Summary

Present timed speech beside the speaker in both lenses without obscuring play.

## Why This Exists

Speech needs to belong to a particular worker and be readable without blocking the next action.

## Dependency Notes

Depends on: ONO-284

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/src/render.c
- mine/src/zoom_render.c
- mine/campaign/menu/speech*
- mine/campaign/menu/voices*
- mine/campaign/menu/chatter*
- mine/campaign/menu/build.mk
- acceptance/undertaking-navigation/voices/
- mine/src/game.c

## Acceptance Criteria

- Display actual words and a tail in open space. Throttle repeats. Clear cleanly across camera moves, menus, lens changes, reassignment and exits.
- Keep player controls, dial, cash and actual attack signals visible. No extra peril, expense or simulation delay.

## Validation Notes

Inspect normal, stressed, dangerous, quiet and crowded shifts. Check LCD timing and underlying tile restoration.

## Execution Evidence

- acceptance/undertaking-navigation/voices/render/results.json
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
- acceptance/undertaking-navigation/voices/render/README.md
- acceptance/undertaking-navigation/audit/raster/objects.md
