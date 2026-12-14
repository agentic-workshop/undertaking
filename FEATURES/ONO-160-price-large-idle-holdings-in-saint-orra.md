# ONO-160 Price large idle holdings in Saint Orra

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: balance_estates
Satisfies Gates:
Owner Surface: balance-estates
Delegation Class: worker

## Summary

Protect the first few leases and charge large inactive frontages against their own block rent.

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

- mine/campaign/streets.c
- mine/campaign/streets.h
- mine/campaign/blocks.c
- mine/campaign/borough.c
- mine/campaign/approach.c
- acceptance/undertaking-trials/estate/

## Acceptance Criteria

- Apply bounded upkeep once when earning rent. Preserve delayed payments and honest quotes. Reward a working ward. Protect small holdings and offices.

## Validation Notes

Probe idle and producing workshops, lease size, support, fault, ordinary and delayed delivery.

## Execution Evidence

- acceptance/undertaking-trials/estate/README.md
- acceptance/undertaking-trials/estate/estate_test.c
- acceptance/undertaking-trials/qa/host.json
- acceptance/undertaking-trials/journeys/city/combined/fourth-block-quote.png
