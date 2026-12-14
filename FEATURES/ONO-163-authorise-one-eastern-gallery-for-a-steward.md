# ONO-163 Authorise one eastern gallery for a steward

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: balance_steward
Satisfies Gates:
Owner Surface: balance-steward
Delegation Class: worker

## Summary

Let the owner authorise one officer for a surveyed finite East extension with a $23 limit.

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

- mine/campaign/estates.c
- mine/campaign/land.c
- mine/campaign/finance.c
- mine/campaign/trial/steward.inc
- acceptance/undertaking-trials/steward/

## Acceptance Criteria

- Require approval, a qualified living officer, a known face and cash floors. No credit. Cancel, fail or report safely. Protect another active pit and current freight, controls and mail.

## Validation Notes

Test refusals, rollback, cancellation, officer loss, restart, bound on orders, remote placement, conditional service and owner attention.

## Execution Evidence

- acceptance/undertaking-trials/steward/README.md
- acceptance/undertaking-trials/steward/checks.c
- acceptance/undertaking-trials/qa/host.json
- acceptance/undertaking-trials/journeys/warrant/trace.json
- acceptance/undertaking-trials/journeys/rescue/evidence/proof.json
