# ONO-119 Choose an Exchange quantity without unintended orders

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: trade_ui
Satisfies Gates:
Owner Surface: counter-trade-ui
Delegation Class: worker

## Summary

Preserve A for one. Offer a discoverable quantity sheet with unit price, total and final stock. Keep repeated A from crossing refusal or receipt screens into purchases or work.

## Why This Exists

Handheld playtests of the new streets, railway businesses and tutorial found excess taps or unclear recovery paths. Keep these actions easy to understand and safe to repeat.

## Dependency Notes

Depends on: ONO-117

## Read Scope

- mine/
- acceptance/

## Write Scope

- mine/campaign/navigation.c
- mine/campaign/finance.c
- mine/campaign/exchange.c
- mine/campaign/exchange.h
- mine/campaign/borough.c
- mine/campaign/album.h
- mine/campaign/campaign.mk
- mine/campaign/type.h
- mine/campaign/codex/
- acceptance/undertaking-exchange/counter/

## Acceptance Criteria

- Cover both directions, held buttons, cancel, cold resume, maximum lots, price warnings, text bounds and a shorter path through a fifty-unit sale. No extra order, buying a different good or spent shift after depletion.

## Validation Notes

Exercise model invariants or real button paths. Attach build-specific results under acceptance/undertaking-exchange/.

## Execution Evidence

- acceptance/undertaking-exchange/ONO-119.json
