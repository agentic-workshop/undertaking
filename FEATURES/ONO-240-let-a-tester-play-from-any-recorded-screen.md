# ONO-240 Let a tester play from any recorded screen

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_journal
Satisfies Gates:
Owner Surface: hours-journal
Delegation Class: worker

## Summary

From the gallery or a pair of decisions, reconstruct a live screen on the same cartridge and give control to the tester without playing the next recorded choice.

## Why This Exists

One hundred real journeys expose the cost of an order, the effect of an appointment and the decision behind a verdict. Records alone still make the next player repeat the setup.

## Dependency Notes

Depends on: ONO-204, ONO-206, ONO-231

## Read Scope

- mine/campaign/
- acceptance/undertaking-hours/
- FEATURES/
- dispatch/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- acceptance/undertaking-hours/companion/journal/

## Acceptance Criteria

- Link the 69 campaign packets to 100 visits and eleven pairs of choices. Inspect acceptance criteria, evidence and immediate dependencies without a server or workstation paths.
- Recreate each of the 1,017 screens from its own parent journal or a fresh deed. Compare all 160 by 144 pixels at cartridge precision. Block takeover on a mismatch.
- Stop with the pad neutral, permit an alternate choice with touch or keys, then export and resume the new save. Reopening a moment restores the original. Preserve all four endings.

## Validation Notes

Check parent and display identities, replay through the emulator joypad, compare RGB555 images and first free input, and close without touching browser storage. Check all three reading modes at narrow, medium and desktop widths.

## Execution Evidence

- acceptance/undertaking-hours/companion/journal/README.md
- acceptance/undertaking-hours/companion/journal/chronicle-handover.js
- acceptance/undertaking-hours/companion/journal/records.py
- acceptance/undertaking-hours/companion/qa/evidence/screens.json.gz
- acceptance/undertaking-hours/companion/qa/evidence/parents.json
- acceptance/undertaking-hours/companion/qa/evidence/sources.json
- acceptance/undertaking-hours/companion/qa/evidence/decisions.json
- acceptance/undertaking-hours/companion/qa/evidence/takeover.json
- acceptance/undertaking-hours/companion/qa/evidence/changed.sav
