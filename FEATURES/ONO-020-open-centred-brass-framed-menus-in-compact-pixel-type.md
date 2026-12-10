# ONO-020 Open centred brass-framed menus in compact pixel type

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar:
Lane:
Satisfies Gates: MINE-FLOATING-UI
Owner Surface: interface
Delegation Class: manual

## Summary

All cartridge menus open in a centred engraved frame with a visible reveal. Both the menus and the fixed field HUD use the same compact pixel font and spacing.

## Why This Exists

The player wants a classic handheld contextual window after selecting a site, with more information in less space.

## Dependency Notes

Depends on: ONO-019

## Read Scope

- none

## Write Scope

- mine/src/
- mine/assets/
- mine/tools/
- mine/tests/
- mine/build/
- mine/README.md
- references/
- acceptance/mine-panels/
- gates/MINE-FLOATING-UI.md

## Acceptance Criteria

- Observe the intermediate and final bounds, all four textured borders, readable menu and HUD text using identical glyph metrics, 30-character menu rows, A and Select entry paths, cancel/confirm and freight preservation. Verify the exact cartridge, browser, frame timing, model and both 90 percent coverage thresholds.

## Validation Notes

Run the native playtest, model and coverage gates and both browser modes. Preserve exact-build captures of the opening animation and settled panel.

## Execution Evidence

- acceptance/mine-panels/ONO-020.json
