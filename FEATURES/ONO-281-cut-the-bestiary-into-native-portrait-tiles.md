# ONO-281 Cut the bestiary into native portrait tiles

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_reliquary
Satisfies Gates:
Owner Surface: hours-nav-reliquary
Delegation Class: worker

## Summary

Convert the concept artwork into expressive 48 by 48 pixel portraits with legible profiles and field cues.

## Why This Exists

A decorative monster card should also identify the exact thing in the shaft.

## Dependency Notes

Depends on: ONO-280

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/campaign/menu/bestiary.mjs
- mine/campaign/menu/bestiary/
- mine/campaign/menu/entries/creatures.json
- acceptance/undertaking-navigation/otherworld/plates/
- acceptance/undertaking-navigation/creatures/

## Acceptance Criteria

- Each base species has a distinct matching form. Use real 2bpp pixels and per-tile palettes. Preserve usable links, health and exact back.
- Use light, voids, masks and ritual materials. Reserve bold features at the smallest sizes and distinct monumental giant forms.

## Validation Notes

Check the native plates against the concepts and every living card in both lenses.

## Execution Evidence

- acceptance/undertaking-navigation/creatures/art-check.json
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
- acceptance/undertaking-navigation/creatures/lcd.json
- acceptance/undertaking-navigation/otherworld/plates/proof.png
