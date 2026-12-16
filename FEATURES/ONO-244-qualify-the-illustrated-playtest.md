# ONO-244 Qualify the illustrated playtest

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_reissue
Satisfies Gates:
Owner Surface: hours-reissue
Delegation Class: worker

## Summary

Qualify the illustrated cartridge and a matching offline campaign for local play. Preserve the previous release.

## Why This Exists

A new face changes the screen digest and can affect the player that reconstructs a visit. It also changes the ROM layout.

## Dependency Notes

Depends on: ONO-242, ONO-241

## Read Scope

- mine/campaign/
- mine/house/
- acceptance/undertaking-hours/
- PRD.md
- ARCHITECTURE.md
- FEATURES/

## Write Scope

- acceptance/undertaking-first-shift/playtest/
- acceptance/undertaking-first-shift/release/
- mine/campaign/hours/portraits.c
- mine/campaign/hours/portraits_reach.c

## Acceptance Criteria

- Rebuild twice and check the header, mapper, bank capacity and save compatibility. Exercise field timing and actual interview screens on the linked cartridge.
- Replay the recorded campaign on both cores, compare controller and journal results with the previous edition and document every changed display.
- Rebuild the local journal and campaign with current fingerprints. Check the extracted package, opening controls, representative live visits and separate saving.

## Validation Notes

Keep the existing Hours record intact. Use per-build directories, recorded commands, two-core evidence and an inventory with hashes.

## Execution Evidence

- acceptance/undertaking-first-shift/playtest/README.md
- acceptance/undertaking-first-shift/playtest/qualification.json
- acceptance/undertaking-first-shift/playtest/release-pair.json
- acceptance/undertaking-first-shift/release/README.md
- acceptance/undertaking-first-shift/release/bundle.json
- acceptance/undertaking-first-shift/playtest/offline/verified-start.json
- acceptance/undertaking-first-shift/playtest/offline/verified-controls.json
- acceptance/undertaking-first-shift/playtest/offline/verified-examples.json
- acceptance/undertaking-first-shift/lessons/browser.json
