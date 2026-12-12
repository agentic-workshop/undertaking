# ONO-100 Carry a signed campaign between playtest builds

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: transfer
Satisfies Gates:
Owner Surface: campaign-transfer
Delegation Class: worker

## Summary

Carry a signed campaign between playtest builds for the Undertaking campaign.

## Why This Exists

JC is testing the fixed 0e8d9167 cartridge while the next build evolves. Evidence must distinguish a compatible save from assumptions about retention during re-flashing.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- mine/

## Write Scope

- acceptance/undertaking-campaign/transfer/
- acceptance/undertaking-campaign/transfer/

## Acceptance Criteria

- Load each stored shift across versions both ways with real SRAM images. Preserve field cargo, delayed reports, holdings and an in-flight agreement. Import a cartridge save in the standalone player, re-export, and load its advancement on a cold cartridge boot.

## Validation Notes

Compare actual 8192-byte battery saves to a native control under identical orders. Report any legitimate version differences, exact ROM identities and limits of emulator-only testing.

## Execution Evidence

- acceptance/undertaking-campaign/transfer/ONO-100.json
