# ONO-060 Audit campaign compatibility with the supplied Codex cartridge

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: hardware
Satisfies Gates:
Owner Surface: campaign-hardware
Delegation Class: worker

## Summary

Audit campaign compatibility with the supplied Codex cartridge for the Undertaking campaign.

## Why This Exists

Identify cartridge assumptions and isolate hardware risks that can be tested in Cloud.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- mine/

## Write Scope

- references/undertaking/codex-cartridge.md
- acceptance/undertaking-campaign/hardware/

## Acceptance Criteria

- Bound flash, video, memory, mapper and power on assumptions with sources. Distinguish emulator observations and unresolved physical properties.

## Validation Notes

Read the actual headers, check WRAM and save behavior, exercise uncertain boot state, and document hardware checks for Player 01.

## Execution Evidence

- acceptance/undertaking-campaign/hardware/ONO-060.json
