# ONO-327 Qualify the steward and navigation candidate separately from Build 001

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: steward_qualification
Satisfies Gates:
Owner Surface: hours-qualification
Delegation Class: worker

## Summary

Bind the candidate, browser player, tests, manual and review map to a new build number. Keep the signed release intact.

## Why This Exists

The owner needs to understand standing instructions, risks and the route from a decision to the work it authorises.

## Dependency Notes

Depends on: ONO-320, ONO-321, ONO-322, ONO-323, ONO-324, ONO-325, ONO-326, ONO-328, ONO-329

## Read Scope

- mine/campaign/
- mine/src/
- acceptance/undertaking-edition/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/hours/build-number.mjs
- acceptance/undertaking-stewards/qualification/
- acceptance/undertaking-stewards/release/
- acceptance/undertaking-stewards/README.md
- acceptance/undertaking-stewards/verify.py
- FEATURE_DECOMPOSITION.md
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-edition/verify.py
- acceptance/undertaking-edition/after/mine/replay.py
- acceptance/undertaking-edition/audit/diagrams/replay.py
- acceptance/undertaking-edition/audit/routes/sweep.py
- acceptance/undertaking-edition/context/core/replay.py
- acceptance/undertaking-edition/player/smoke.py
- acceptance/undertaking-navigation/response/away/replay.py
- acceptance/undertaking-edition/release/source.py
- acceptance/undertaking-edition/release/bundle.py

## Acceptance Criteria

- Build a fresh ROM, exercise native play and reference paths, validate timing and memory and present the resulting ROM and map without changing the production Site or Player 01.
- Validate the program, controller model and candidate proofs. State remaining limits and identify the exact playtest bytes.

## Validation Notes

Validate the program, controller model and candidate proofs. State remaining limits and identify the exact playtest bytes.

## Execution Evidence

- acceptance/undertaking-stewards/README.md
- acceptance/undertaking-stewards/verify.py
- acceptance/undertaking-stewards/qualification/README.md
- acceptance/undertaking-stewards/qualification/check_export.py
- acceptance/undertaking-stewards/qualification/kit-qa.json
- acceptance/undertaking-stewards/release/README.md
- acceptance/undertaking-stewards/release/summary.json
- acceptance/undertaking-stewards/release/verification.json
- acceptance/undertaking-stewards/release/link.json
- acceptance/undertaking-stewards/release/build-proof.json
- acceptance/undertaking-stewards/release/guide-check.json
- acceptance/undertaking-stewards/release/bundle.json
- acceptance/undertaking-stewards/release/SHA256SUMS
- acceptance/undertaking-stewards/release/undertaking.gbc
- acceptance/undertaking-stewards/release/Undertaking-Build-002-07faf1b9.zip
- acceptance/undertaking-stewards/release/Undertaking-Build-002-07faf1b9-checks.zip
- acceptance/undertaking-stewards/release/Undertaking-Build-002-07faf1b9-source.zip
