# ONO-048 Flash the qualified Undertaking zoom build to Player 01

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-zoom
Lane: deployment
Satisfies Gates: 
Owner Surface: cartridge
Delegation Class: prime

## Summary

Program the connected Player 01 cartridge with the qualified Undertaking 3× ROM.

## Why This Exists

JC requested the new zoom build for play on the physical Chromatic.

## Dependency Notes

Depends on: ONO-046

## Read Scope

- acceptance/undertaking-zoom/

## Write Scope

- acceptance/undertaking-zoom/hardware/

## Acceptance Criteria

- Match the inspected ROM to the qualified size and digest, identify Player 01, and record the original write and its outcome. Identify which verification the programmer performed.

## Validation Notes

Check USB selection, the ROM identity, and the terminal result of the original flash operation.

## Execution Evidence

- acceptance/undertaking-zoom/hardware/player-01-flash.json
