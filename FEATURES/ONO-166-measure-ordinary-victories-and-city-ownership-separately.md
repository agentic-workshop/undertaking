# ONO-166 Measure ordinary victories and city ownership separately

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: balance_council
Satisfies Gates:
Owner Surface: balance-council
Delegation Class: worker

## Summary

Compare the price of a short victory to the full city campaign under the combined changes.

## Why This Exists

JC requested the recommended balance trials after the two-pit playthrough. Keep adjustments on the feature branch for review.

## Dependency Notes

Depends on: ONO-144, ONO-152, ONO-153

## Read Scope

- mine/
- acceptance/undertaking-balance/
- acceptance/undertaking-pit-books/
- acceptance/undertaking-trials/

## Write Scope

- acceptance/undertaking-trials/council/

## Acceptance Criteria

- Measure all economic arms and interactions across 1,024 matched deeds and the same signed House. Keep ordinary victory, full ownership, both and losses distinct.

## Validation Notes

Replay the control and signed 51A7. Reconcile cash, time, territory and acquisition attempts. Check held-out deeds and calibrate extremes.

## Execution Evidence

- acceptance/undertaking-trials/council/README.md
- acceptance/undertaking-trials/council/qa.json
- acceptance/undertaking-trials/council/matrix.csv
- acceptance/undertaking-trials/council/paired.csv
- acceptance/undertaking-trials/council/calibration.csv
- acceptance/undertaking-trials/council/named.csv
- acceptance/undertaking-trials/council/census/README.md
- acceptance/undertaking-trials/council/census/proof.json
- acceptance/undertaking-trials/council/census/caps.json
