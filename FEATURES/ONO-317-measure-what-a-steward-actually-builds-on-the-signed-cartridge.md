# ONO-317 Measure what a steward actually builds on the signed cartridge

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: steward_baseline
Satisfies Gates:
Owner Surface: hours-baseline
Delegation Class: worker

## Summary

Reproduce the player and simulation paths under a steward from approved Build 001 saves. Record directly visible changes and the physical mine arrays.

## Why This Exists

The owner needs to understand standing instructions, risks and the route from a decision to the work it authorises.

## Dependency Notes

Depends on: ONO-296

## Read Scope

- mine/campaign/
- mine/src/
- acceptance/undertaking-edition/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- acceptance/undertaking-stewards/baseline/

## Acceptance Criteria

- Compare unattended, in-person, paid, unpaid and archived claims. Include blocked instructions, exhausted faces, later breakdowns and save continuity.
- Map installed machines, rails and tiles to each debit and order result. Document the controls and what is seeded.

## Validation Notes

Map installed machines, rails and tiles to each debit and order result. Document the controls and what is seeded.

## Execution Evidence

- acceptance/undertaking-stewards/baseline/README.md
- acceptance/undertaking-stewards/baseline/controller.md
- acceptance/undertaking-stewards/baseline/build-ledger.md
- acceptance/undertaking-stewards/baseline/simulation-summary.json
- acceptance/undertaking-stewards/baseline/replay-verification.json
- acceptance/undertaking-stewards/baseline/verify.py
