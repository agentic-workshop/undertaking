# ONO-251 Reflash the illustrated roster on Player 01

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_portrait_flash
Satisfies Gates:
Owner Surface: hours-portrait_flash
Delegation Class: worker

## Summary

Write the existing First Shift portrait release to the reconnected Player 01.

## Why This Exists

The handheld playtest must remain on the requested portrait build while the clock edition is developed.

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

- acceptance/undertaking-shift-clock/hardware/

## Acceptance Criteria

- Match the selected player and inspected ROM against the approved 185fe5a6 release. Record the returned vendor digest and closure. Keep write, save retention and gameplay verification distinct.

## Validation Notes

Read the original operation. Check the inspected ROM, device and vendor SHA-256. Do not repeat an unresolved write.

## Execution Evidence

- acceptance/undertaking-shift-clock/hardware/README.md
- acceptance/undertaking-shift-clock/hardware/player-01.json
