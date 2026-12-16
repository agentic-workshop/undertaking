# ONO-297 Flash and identify Build 001 on Player 01

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_build_hardware
Satisfies Gates:
Owner Surface: hours-build-hardware
Delegation Class: worker

## Summary

Write the exact new build requested by JC to the connected handheld.

## Why This Exists

The user needs to identify the title and verify which build is on the console.

## Dependency Notes

Depends on: ONO-296

## Read Scope

- mine/campaign/
- mine/src/
- acceptance/undertaking-navigation/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- acceptance/undertaking-edition/hardware/

## Acceptance Criteria

- Inspect the exact matching ROM. Confirm the single intended device. Verify the original operation and cartridge header after the write, without a separate save wipe.
- Preserve the vendor receipt and distinguish physical header inspection from unobserved game input or playback.

## Validation Notes

Preserve the vendor receipt and distinguish physical header inspection from unobserved game input or playback.

## Execution Evidence

- acceptance/undertaking-edition/hardware/player-01.json
- acceptance/undertaking-edition/hardware/README.md
- acceptance/undertaking-edition/qualification/commit.json
