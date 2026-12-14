# ONO-169 Qualify the combined balance trial and its controls

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: balance_qualification
Satisfies Gates:
Owner Surface: balance-qualification
Delegation Class: worker

## Summary

Deliver one reproducible trial cartridge and offline playtest with the separate and combined observations.

## Why This Exists

JC requested the recommended balance trials after the two-pit playthrough. Keep adjustments on the feature branch for review.

## Dependency Notes

Depends on: ONO-158, ONO-159, ONO-160, ONO-161, ONO-162, ONO-163, ONO-164, ONO-165, ONO-166, ONO-167, ONO-168

## Read Scope

- mine/
- acceptance/undertaking-balance/
- acceptance/undertaking-pit-books/
- acceptance/undertaking-trials/

## Write Scope

- acceptance/undertaking-trials/README.md
- acceptance/undertaking-trials/release/
- acceptance/undertaking-trials/qa/
- .gitattributes

## Acceptance Criteria

- Check the unmodified control, journals, campaign regressions and physical capacity. Summarise measured tradeoffs, give signed test visits and name outstanding checks. No release promotion.

## Validation Notes

Use independent clean builds, verify the binary archive, controller recordings and exact input and output hashes. Keep hardware approval separate.

## Execution Evidence

- acceptance/undertaking-trials/README.md
- acceptance/undertaking-trials/qa/README.md
- acceptance/undertaking-trials/qa/verified.json
- acceptance/undertaking-trials/qa/portable.json
- acceptance/undertaking-trials/control/rebuild.json
- acceptance/undertaking-trials/release/README.md
- acceptance/undertaking-trials/release/kit.py
- acceptance/undertaking-trials/release/SHA256SUMS
- acceptance/undertaking-trials/release/Undertaking-Trials-4367a4aa.gbc
- acceptance/undertaking-trials/release/Undertaking.html
- acceptance/undertaking-trials/release/Accounts.html
- acceptance/undertaking-trials/release/Saved-shifts.html
- acceptance/undertaking-trials/release/Undertaking-Trials-4367a4aa.zip
- acceptance/undertaking-trials/release/accounts/browser.json
