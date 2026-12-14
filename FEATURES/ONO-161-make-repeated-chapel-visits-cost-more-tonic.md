# ONO-161 Make repeated Chapel visits cost more Tonic

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: balance_chapel
Satisfies Gates:
Owner Surface: balance-chapel
Delegation Class: worker

## Summary

Ask a rising price for an additional visit without taxing a first rescue.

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

- mine/campaign/sleeper.c
- mine/campaign/conclusion.c
- acceptance/undertaking-trials/chapel/

## Acceptance Criteria

- Quote costs before accepting. Charge once per offering. Price only successful visits, cap the cost, preserve the clock and pledge branches.

## Validation Notes

Test leaving, reentry, standing still, interrupted offers, stock refusals, serialized visits and clock boundaries.

## Execution Evidence

- acceptance/undertaking-trials/chapel/README.md
- acceptance/undertaking-trials/chapel/chapel_test.c
- acceptance/undertaking-trials/qa/host.json
- acceptance/undertaking-trials/journeys/city/combined/chapel-2-quote.png
