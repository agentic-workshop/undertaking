# ONO-250 Verify and deliver the clock edition

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_clock_release
Satisfies Gates:
Owner Surface: hours-clock_release
Delegation Class: worker

## Summary

Review the game as a whole, qualify the linked build and provide a matching local game.

## Why This Exists

Artwork and persistent time can affect menu layout, input, saved routes and the cartridge budget.

## Dependency Notes

Depends on: ONO-246, ONO-247, ONO-248, ONO-249

## Read Scope

- mine/campaign/
- mine/house/
- mine/src/
- acceptance/undertaking-first-shift/
- acceptance/undertaking-hours/
- PRD.md
- ARCHITECTURE.md
- FEATURES/

## Write Scope

- acceptance/undertaking-shift-clock/books/
- acceptance/undertaking-shift-clock/verify.py
- acceptance/undertaking-shift-clock/REPRODUCE.md
- acceptance/undertaking-shift-clock/playtest/
- acceptance/undertaking-shift-clock/release/
- acceptance/undertaking-shift-clock/README.md
- acceptance/undertaking-shift-clock/design/
- README.md

## Acceptance Criteria

- Keep independent readings of both books, trace key changes to the actual game, record remaining limits and preserve earlier editions.
- Check native layout, LCD screenshots, timing, save interchange, navigation, controls, both lenses, and the matched offline player. Reproduce the ROM and identify its exact hash.

## Validation Notes

Clock Edition `546c5bca` · 16 December 2026. The source ZIP rebuilt the ROM, symbols and link record byte for byte. Passed 28 suites, 100 campaign histories, 1,017 dual-core screens and 36 browser save checks. Both books rebuilt from the editable archive, with 8,804 internal links. The earlier Player 01 flash remains a separate result. The Clock Edition has no physical play claim.

## Execution Evidence

- acceptance/undertaking-shift-clock/README.md
- acceptance/undertaking-shift-clock/design/README.md
- acceptance/undertaking-shift-clock/REPRODUCE.md
- acceptance/undertaking-shift-clock/playtest/README.md
- acceptance/undertaking-shift-clock/playtest/native/summary.json
- acceptance/undertaking-shift-clock/playtest/binding/REPLAY.json
- acceptance/undertaking-shift-clock/books/README.md
- acceptance/undertaking-shift-clock/release/README.md
- acceptance/undertaking-shift-clock/release/verification.json
- acceptance/undertaking-shift-clock/release/build-proof.json
- acceptance/undertaking-shift-clock/release/SHA256SUMS
