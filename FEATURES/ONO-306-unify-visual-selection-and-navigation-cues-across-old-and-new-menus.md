# ONO-306 Unify visual selection and navigation cues across old and new menus

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_navigation_finish
Satisfies Gates:
Owner Surface: hours-navigation-finish
Delegation Class: worker

## Summary

Use a common highlight, controller names and visual hierarchy for lists, compact commands, choices, linked readings and operational panels. Reserve space for the clock.

## Why This Exists

JC identified incompatible controls and missing contextual routes during play. The menu is the main way to play Undertaking.

## Dependency Notes

Depends on: ONO-300

## Read Scope

- mine/campaign/
- mine/src/
- mine/house/
- acceptance/undertaking-navigation/
- acceptance/undertaking-edition/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/src/render.c
- mine/src/zoom_render.c
- mine/src/*.h
- mine/campaign/menu/
- mine/campaign/display.c
- mine/campaign/hours/scroll.c
- mine/campaign/art/works.mjs
- mine/campaign/campaign.mk
- mine/campaign/
- mine/house/
- acceptance/undertaking-edition/style/

## Acceptance Criteria

- Use a common highlight, controller names and visual hierarchy for lists, compact commands, choices, linked readings and operational panels. Reserve space for the clock.
- Inspect native 160 by 144 screens. Verify row bounds, animation, buttons, compact paths, both lenses, clock, no nondeterministic overdraw and no assembly budget breach.

## Validation Notes

Inspect native 160 by 144 screens. Verify row bounds, animation, buttons, compact paths, both lenses, clock, no nondeterministic overdraw and no assembly budget breach.

## Execution Evidence

- acceptance/undertaking-edition/style/field/replay.py
- acceptance/undertaking-edition/release/verification.json
