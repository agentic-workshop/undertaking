# ONO-151 Qualify the clarified pit books on the cartridge

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: pit_qualification
Satisfies Gates:
Owner Surface: pit-qualification
Delegation Class: worker

## Summary

Make the new reading available for direct comparison on the shared player and cartridge.

## Why This Exists

An owner saw Ichor fall each shift and could not tell whether the warehouse was losing goods.

## Dependency Notes

Depends on: ONO-149, ONO-150

## Read Scope

- mine/
- acceptance/undertaking-survey/

## Write Scope

- acceptance/undertaking-pit-books/release/
- mine/campaign/player_test.py
- .gitattributes

## Acceptance Criteria

- Build the CGB ROM and offline emulator. Check version 5 journals, older continuity, layout, gameplay and timing gates. Provide an isolated visit and record binary hashes and budget changes. Preserve R8.
- Measure both touch controls after the mobile layout has settled. Verify both contacts land on the intended buttons before testing the actual LCD change.

## Validation Notes

Repeat the build, run the campaign and Codex gates, verify the bundled player and distinguish emulator checks from physical sign-off.

## Execution Evidence

- acceptance/undertaking-pit-books/release/README.md
- acceptance/undertaking-pit-books/release/6de07564/SHA256SUMS
- acceptance/undertaking-pit-books/release/checks/clean-rebuild.json
- acceptance/undertaking-pit-books/release/checks/qualification.json
- acceptance/undertaking-pit-books/release/checks/codex-qualification.json
- acceptance/undertaking-pit-books/release/checks/portable.json
- acceptance/undertaking-pit-books/release/visit/browser.json
