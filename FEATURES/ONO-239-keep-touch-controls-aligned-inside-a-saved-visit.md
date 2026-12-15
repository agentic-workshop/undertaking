# ONO-239 Keep touch controls aligned inside a saved visit

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_touch
Satisfies Gates:
Owner Surface: hours-touch
Delegation Class: worker

## Summary

Touch the journal, export, pause, scale and sound controls in an embedded visit. Keep simultaneous game buttons and the normal keyboard mapping intact.

## Why This Exists

At 320 pixels the browser delivered a touch to the correct control and sent its generated mouse click to the canvas. In twelve offline configurations the original book could not be opened by tapping its icon.

## Dependency Notes

Depends on: ONO-206, ONO-230

## Read Scope

- mine/campaign/
- acceptance/undertaking-hours/
- FEATURES/
- dispatch/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- acceptance/undertaking-hours/companion/touch/

## Acceptance Criteria

- Reproduce the failure with a fresh browser profile. Verify both ordinary and mobile emulation in the four tested viewport sizes.
- Make a single tap invoke one action. Check cancellation and more than one touch alongside mouse, keyboard and simultaneous game buttons.
- Preserve storage isolation, the unmodified embedded cartridge and the original 16 signed visits. Export the original and a new journal.

## Validation Notes

Use an isolated offline browser profile for the prior and repaired guides. Probe the actual visit controls and the journal exported from the game. Record the browser, viewport, cartridge identity, hashes and result.

## Execution Evidence

- acceptance/undertaking-hours/companion/touch/README.md
- acceptance/undertaking-hours/companion/touch/controls.js
- acceptance/undertaking-hours/companion/touch/check.py
- acceptance/undertaking-hours/companion/qa/evidence/touch.json
- acceptance/undertaking-hours/companion/qa/evidence/visits.json
