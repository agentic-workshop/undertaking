# ONO-167 Choose and review the trial rules on the cartridge

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: balance_charter
Satisfies Gates:
Owner Surface: balance-charter
Delegation Class: worker

## Summary

Let the player select a single rule or the full trial on the same cartridge and inspect it later.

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

- mine/campaign/desk.c
- mine/campaign/navigation.c
- mine/campaign/primer.c
- mine/campaign/directory.c
- mine/campaign/trial/terms.inc
- mine/campaign/layout_test.c
- acceptance/undertaking-trials/charter/
- mine/campaign/trial/terms_test.inc
- mine/campaign/trial/codex.mjs
- mine/campaign/codex/compiler/pack.mjs
- mine/campaign/codex/compiler/verify.mjs

## Acceptance Criteria

- Show terms at a new deed and before playing an imported R8 copy. Keep the selected rules on reload. Provide clear controls and a readable guide for every rule.

## Validation Notes

Measure the 160 by 144 layouts and unchanged control navigation, field guide and returned pages.

## Execution Evidence

- acceptance/undertaking-trials/charter/README.md
- acceptance/undertaking-trials/charter/terms.json
- acceptance/undertaking-trials/charter/play.py
- acceptance/undertaking-trials/charter/choose.png
- acceptance/undertaking-trials/qa/host.json
- acceptance/undertaking-trials/player/browser.json
