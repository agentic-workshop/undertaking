# ONO-241 Verify and bind the playable journal to the offline kit

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_edition
Satisfies Gates:
Owner Surface: hours-edition
Delegation Class: worker

## Summary

Ship one local playtest with the illustrated guide, regular campaign, playable journal, original cartridge and portable saves. Preserve the earlier evidence as an executable comparison.

## Why This Exists

An original field book and a later companion giving different controls would make playtest reports hard to reproduce.

## Dependency Notes

Depends on: ONO-239, ONO-240

## Read Scope

- mine/campaign/
- acceptance/undertaking-hours/
- FEATURES/
- dispatch/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- acceptance/undertaking-hours/companion/qa/
- acceptance/undertaking-hours/companion/README.md
- acceptance/undertaking-hours/companion/kit.py
- acceptance/undertaking-hours/companion/edition.py
- mine/campaign/playtest.py
- acceptance/undertaking-hours/release/PLAY.html
- acceptance/undertaking-hours/release/JOURNAL.html
- acceptance/undertaking-hours/release/JOURNAL-SHA256SUMS
- acceptance/undertaking-hours/release/Undertaking-Hours-Journal-86c5c497.zip
- README.md
- .gitattributes
- PRD.md
- ARCHITECTURE.md
- FEATURE_DECOMPOSITION.md

## Acceptance Criteria

- Give the owner an unambiguous start page, a reproducible package, its identity and a short route to the first decision. Preserve all 16 saved visits, cartridge and player hashes.
- Check all recorded screens independently, both sides of all eleven decisions, the sixteen guided visits, 66 parent saves, one intentionally wrong screen, cancellation, clean reopening and a changed outcome that resumes in a second emulator.
- Build twice, verify the extracted ZIP with network disabled, retain reproducible evidence and recheck the earlier 69-packet release. Keep the work on the development branch.

## Validation Notes

Independently reconstruct the package and its inventory, then test the extracted copy. Compare every input boundary with the cartridge record and cold-load the changed save. Keep measurements specific to the emulators.

Exercise the exported save from a checkout with no generated campaign ROM or symbol file. A replay of a specified cartridge can use its adjacent symbols. The compiler's default path remains the source for a standard qualification.

## Execution Evidence

- acceptance/undertaking-hours/companion/README.md
- acceptance/undertaking-hours/companion/edition.py
- acceptance/undertaking-hours/companion/kit.py
- acceptance/undertaking-hours/companion/qa/replay.py
- acceptance/undertaking-hours/companion/qa/verify.py
- acceptance/undertaking-hours/companion/qa/evidence/fourth-wave.png
- acceptance/undertaking-hours/release/PLAY.html
- acceptance/undertaking-hours/release/JOURNAL.html
- acceptance/undertaking-hours/release/Undertaking-Hours-Journal-86c5c497.zip
- acceptance/undertaking-hours/release/JOURNAL-SHA256SUMS
- acceptance/undertaking-hours/companion/qa/evidence/portrait.png
- acceptance/undertaking-hours/companion/qa/evidence/mine-overview.png
- acceptance/undertaking-hours/companion/qa/evidence/mine-detail.png
- acceptance/undertaking-hours/companion/qa/verify_frames.py
- acceptance/undertaking-hours/companion/qa/check_takeover.py
- acceptance/undertaking-hours/companion/qa/check_journals.py
- acceptance/undertaking-hours/companion/qa/check_decisions.py
- acceptance/undertaking-hours/companion/qa/check_sources.py
