# ONO-124 Settle one family tender per ward each sixth bell

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: consignment
Satisfies Gates:
Owner Surface: bell-consignment
Delegation Class: worker

## Summary

Produce four rotating destinations, show the next book and compute income and support from the real rail and street state.

## Why This Exists

Tie rail investment to ward politics and give a player a reason to compare different routes to the same market.

## Dependency Notes

Depends on: ONO-123

## Read Scope

- mine/
- acceptance/

## Write Scope

- mine/campaign/tenders.c
- mine/campaign/tenders.h
- mine/campaign/tenders_test.c
- acceptance/undertaking-bell/model/

## Acceptance Criteria

- Sweeps cover every family, line grade, six shift boundary, invalid order, saturation, save reload and collision with other buyers. Ignore offers without changing established play.

## Validation Notes

Exercise model invariants or real button paths. Attach build-specific results under acceptance/undertaking-bell/.

## Execution Evidence

- acceptance/undertaking-bell/ONO-124.json
