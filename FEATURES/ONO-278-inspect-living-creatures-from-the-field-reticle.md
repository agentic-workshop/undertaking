# ONO-278 Inspect living creatures from the field reticle

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_creatures
Satisfies Gates:
Owner Surface: hours-nav-creatures
Delegation Class: worker

## Summary

Make a selected creature in Info mode open an illustrated card explaining behaviour and useful responses.

## Why This Exists

Players should recognise what just damaged equipment and what to do about it.

## Dependency Notes

Depends on: ONO-253

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/campaign/menu/bestiary*
- mine/campaign/menu/entries/creatures.json
- mine/campaign/hours/field.c
- mine/src/ui.c
- acceptance/undertaking-navigation/creatures/

## Acceptance Criteria

- Cover all seven species, including the two large forms. Use the actual target under the pointer, disambiguate shared squares and show the right picture and explanation.
- Opening and reading freeze the mine. Back restores the pointer, lens and live view. Preserve inspection when no creature is present.

## Validation Notes

Test with moving creatures and equipment under the same pointer in both lenses. Check examples against combat code.

## Execution Evidence

- acceptance/undertaking-navigation/field/input/README.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
- acceptance/undertaking-navigation/creatures/lcd.json
