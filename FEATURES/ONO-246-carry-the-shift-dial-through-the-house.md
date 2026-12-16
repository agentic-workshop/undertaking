# ONO-246 Carry the shift dial through the House

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_dial
Satisfies Gates:
Owner Surface: hours-dial
Delegation Class: worker

## Summary

Keep a brass four-quarter dial above the current shift number at the upper edge in active play.

## Why This Exists

A player needs to see whether a decision will close the shift before paying. The manual teaches a consistent clockwise graphic.

## Dependency Notes

Depends on: ONO-244

## Read Scope

- mine/campaign/
- mine/house/
- mine/src/
- acceptance/undertaking-first-shift/
- acceptance/undertaking-hours/
- PRD.md
- ARCHITECTURE.md
- FEATURES/

## Write Scope

- mine/campaign/
- mine/src/
- mine/house/letterpress.h
- mine/house/screen.c
- mine/house/station_street.h
- acceptance/undertaking-shift-clock/dial/
- PRD.md
- ARCHITECTURE.md
- FEATURE_DECOMPOSITION.md

## Acceptance Criteria

- Read the saved quarter and all digits of the shift directly from the campaign. Keep the card legible in the books, maps, tutorials, both mine lenses and command panels without hiding a choice, route marker, live pointer or meter.
- Use whole native pixels, a clockwise brass fill and an unlabelled number. Retain costs, deadlines, context and old report dates. Remove unnecessary repetitions of the current date.
- Check the three paid quarters and the bell, refusal, free inspection, live ticks, travel and resumed games. Keep the simulation and save format intact.

## Validation Notes

Clock Edition `546c5bca` · 16 December 2026. The dial agreed with the signed time on all 916 active archive screens. The separate controller check includes the left chart position and lower pit position. All 400 short drum cases and 32 wider cases matched the linked routines and reference. Both mine lenses, travel, restored journals and the six-frame bell passed.

## Execution Evidence

- acceptance/undertaking-shift-clock/dial/README.md
- acceptance/undertaking-shift-clock/dial/archive.json
- acceptance/undertaking-shift-clock/dial/drum/report.json
- acceptance/undertaking-shift-clock/dial/sequence/report.json
- acceptance/undertaking-shift-clock/dial/layout/host.tsv
- acceptance/undertaking-shift-clock/dial/pit/sky.json
- acceptance/undertaking-shift-clock/controls/sound/README.md
