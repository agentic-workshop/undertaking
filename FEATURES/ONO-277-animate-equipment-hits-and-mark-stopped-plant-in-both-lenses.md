# ONO-277 Animate equipment hits and mark stopped plant in both lenses

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_plant
Satisfies Gates:
Owner Surface: hours-nav-plant
Delegation Class: worker

## Summary

Show a brief impact on the actual equipment hit and a separate persistent offline state.

## Why This Exists

An idle machine looked too much like a working one, even after an attack.

## Dependency Notes

Depends on: ONO-253

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/campaign/hours/machinery.c
- mine/campaign/hours/machinery.h
- mine/campaign/hours/machines.mjs
- mine/src/sim_combat.c
- mine/campaign/menu/plant*
- mine/src/render.c
- mine/src/zoom_render.c
- acceptance/undertaking-navigation/plant/

## Acceptance Criteria

- Represent actual hits, not just threat proximity. Mark broken and non-operational equipment without marking a healthy waiting machine as damaged.
- Use native tiles and preserve placement capacity, maps, timing, combat rules and both lenses. Clear stale marks on recovery.

## Validation Notes

Capture impact, healthy, offline and repaired states in the emulator and verify the standard crowded mine.

## Execution Evidence

- acceptance/undertaking-navigation/plant/README.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
- acceptance/undertaking-navigation/qualification/Creature-and-Equipment.png
