# ONO-168 Play the trials on the handheld emulator and offline player

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: balance_journeys
Satisfies Gates:
Owner Surface: balance-journeys
Delegation Class: worker

## Summary

Exercise the exact CGB image by pad and compare the same decisions offline.

## Why This Exists

JC requested the recommended balance trials after the two-pit playthrough. Keep adjustments on the feature branch for review.

## Dependency Notes

Depends on: ONO-151

## Read Scope

- mine/
- acceptance/undertaking-balance/
- acceptance/undertaking-pit-books/
- acceptance/undertaking-trials/

## Write Scope

- mine/campaign/player.html
- mine/house/pack.mjs
- acceptance/undertaking-trials/journeys/
- acceptance/undertaking-trials/player/
- mine/campaign/sprite_test.py
- mine/campaign/trial/player.mjs
- mine/campaign/tutorial_test.py

## Acceptance Criteria

- Demonstrate the rules in real cartridge play, with at least one controllable saved comparison per group. Match measured screens, outcomes, startup, saved states and controls. Isolate browser storage.

## Validation Notes

Test genuine initial and imported visits, repeat loads, A+B and alternate endings. Label timing deviations and check external requests.

## Execution Evidence

- acceptance/undertaking-trials/journeys/README.md
- acceptance/undertaking-trials/journeys/exchange/trace.json
- acceptance/undertaking-trials/journeys/warrant/trace.json
- acceptance/undertaking-trials/journeys/rescue/evidence/proof.json
- acceptance/undertaking-trials/journeys/city/control/proof.json
- acceptance/undertaking-trials/journeys/city/combined/proof.json
- acceptance/undertaking-trials/journeys/cash/ordinary/proof.json
- acceptance/undertaking-trials/journeys/lens/README.md
- acceptance/undertaking-trials/player/README.md
- acceptance/undertaking-trials/player/browser.json
- acceptance/undertaking-trials/player/endings.json
- acceptance/undertaking-trials/release/visits/native.json
- acceptance/undertaking-trials/release/visits/browser.json
- acceptance/undertaking-trials/release/Saved-shifts.html
- acceptance/undertaking-trials/qa/verified.json
