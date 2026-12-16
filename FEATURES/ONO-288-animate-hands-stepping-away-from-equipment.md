# ONO-288 Animate hands stepping away from equipment

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_stand
Satisfies Gates:
Owner Surface: hours-nav-stand
Delegation Class: worker

## Summary

Show the assigned hand taking part in a creature encounter at their real station.

## Why This Exists

A silent number change cannot explain a paused drill or show who helped.

## Dependency Notes

Depends on: ONO-282, ONO-286

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/campaign/hours/machinery.c
- mine/campaign/hours/machines.mjs
- mine/campaign/hours/machinery.h
- mine/campaign/menu/defender*
- acceptance/undertaking-navigation/response/
- mine/campaign/score.c
- mine/src/zoom_render.c

## Acceptance Criteria

- Make the hand leave the normal pose, signal a small sidearm response with a brief flash and return. Mark the actual hit separately from damage to plant.
- Use a tile-based fallback in crowds. Never hide a turret, drill, reticle or large hostile. Preserve charges, wages and permanent assignments.
- Use the score's noise channel for one distinct accent per contact tick. Prioritise damage to plant. Keep mute, inspection, pause and the bell intact.

## Validation Notes

Compare attack and recovery on both lenses and check loaded object and tile budgets.

## Execution Evidence

- acceptance/undertaking-navigation/response/animation/README.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
- acceptance/undertaking-navigation/response/audio/report.json
- acceptance/undertaking-navigation/response/animation/results.json
