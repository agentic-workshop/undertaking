# ONO-245 Start Player 01 on a clean House of Hours cartridge

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_hardware
Satisfies Gates:
Owner Surface: hours-hardware
Delegation Class: worker

## Summary

Deliver the signed House of Hours release documented in the existing player guides to the connected Player 01 and discard the prior cartridge save.

## Why This Exists

JC requested a clean game with the verified features while the next art was still in development.

## Dependency Notes

Depends on: ONO-241

## Read Scope

- mine/campaign/
- mine/house/
- acceptance/undertaking-hours/
- PRD.md
- ARCHITECTURE.md
- FEATURES/

## Write Scope

- acceptance/undertaking-first-shift/hardware/

## Acceptance Criteria

- Match the qualified release to a single discovered Player 01 using the ROM inspector, the original write record and the returned vendor hash.
- Record the separate Updater save erase, the absence of a backup and the limits of physical verification.

## Validation Notes

Read the original ModRetro operation to completion and confirm the exact Cart Clinic result. No automatic repeat or later replacement.

## Execution Evidence

- acceptance/undertaking-first-shift/hardware/player-01.json
- acceptance/undertaking-first-shift/hardware/README.md
