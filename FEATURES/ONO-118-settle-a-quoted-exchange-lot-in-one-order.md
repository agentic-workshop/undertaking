# ONO-118 Settle a quoted Exchange lot in one order

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: exchange
Satisfies Gates:
Owner Surface: counter-exchange
Delegation Class: worker

## Summary

Move raw and finished goods safely in multi-unit lots at the same prices as individual trades.

## Why This Exists

Handheld playtests of the new streets, railway businesses and tutorial found excess taps or unclear recovery paths. Keep these actions easy to understand and safe to repeat.

## Dependency Notes

Depends on: ONO-117

## Read Scope

- mine/
- acceptance/

## Write Scope

- mine/campaign/trade.c
- mine/campaign/campaign.h
- mine/campaign/lots_test.c
- mine/campaign/sleeper.c
- acceptance/undertaking-exchange/model/

## Acceptance Criteria

- Preflight a nonzero count, shelves, wallet capacity and inventory. Refuse in full on invalid orders. Match repeated legal trades including Heat, privilege and accounting at the limits, with no shift or RNG change.

## Validation Notes

Exercise model invariants or real button paths. Attach build-specific results under acceptance/undertaking-exchange/.

## Execution Evidence

- acceptance/undertaking-exchange/ONO-118.json
