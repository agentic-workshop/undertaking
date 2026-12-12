# ONO-074 Play the working shaft on a second CGB core

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: secondcore
Satisfies Gates:
Owner Surface: campaign-secondcore
Delegation Class: worker

## Summary

Play the working shaft on a second CGB core for the Undertaking campaign.

## Why This Exists

Exercise the detailed sprite fix on a second clock and a different implementation of the Game Boy LCD.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- mine/

## Write Scope

- acceptance/undertaking-campaign/hardware/
- acceptance/undertaking-campaign/secondcore/

## Acceptance Criteria

- Reproduce in-game camera and mine behavior on an independent emulator, or isolate the specific differences that limit replay. Distinguish emulation from physical qualification.

## Validation Notes

Record the source core, boot, controller route, native frames and actual timing or rendering differences.

## Execution Evidence

- acceptance/undertaking-campaign/secondcore/ONO-074.json
