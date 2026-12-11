# ONO-047 Program the Undertaking opening cartridge in Player 01

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-opening
Lane: deployment
Satisfies Gates:
Owner Surface: cartridge
Delegation Class: prime

## Summary

Flash the exact Undertaking homebrew image to the connected Player 01 cartridge with the ModRetro programmer.

## Why This Exists

JC requested the new title, reader and atmosphere on the physical cartridge.

## Dependency Notes

Depends on: ONO-039

## Read Scope

- acceptance/undertaking-opening/

## Write Scope

- acceptance/undertaking-opening/hardware/

## Acceptance Criteria

- Match the inspected digest and byte count to the frozen ROM, identify the connected Player 01, and record the original write operation and its terminal vendor result. Record physical boot observation separately.

## Validation Notes

Check plugin inspection, USB identity, final operation status and durable write receipt.

## Execution Evidence

- acceptance/undertaking-opening/hardware/player-01-flash.json
