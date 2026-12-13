# ONO-126 Book family freight from the Exchange and railway

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: waybill
Satisfies Gates:
Owner Surface: bell-waybill
Delegation Class: worker

## Summary

Browse opportunities, plan a line, check terms and sign a shipment with the controller.

## Why This Exists

Tie rail investment to ward politics and give a player a reason to compare different routes to the same market.

## Dependency Notes

Depends on: ONO-123

## Read Scope

- mine/
- acceptance/

## Write Scope

- mine/campaign/album.h
- mine/campaign/campaign.h
- mine/campaign/sleeper.c
- mine/campaign/shifts.c
- mine/campaign/navigation.c
- mine/campaign/finance.c
- mine/campaign/lines.c
- mine/campaign/waybill.c
- mine/campaign/layout_test.c
- mine/campaign/campaign.mk
- mine/campaign/quality.mk
- acceptance/undertaking-bell/counter/

## Acceptance Criteria

- Review each benefit, deadline, destination and blocker. Protect the last unit on refusal and show the actual post-shift outcome. Keep controller routes and bounded type throughout.

## Validation Notes

Exercise model invariants or real button paths. Attach build-specific results under acceptance/undertaking-bell/.

## Execution Evidence

- acceptance/undertaking-bell/ONO-126.json
