# ONO-131 Compare railway petitions and follow every leg

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: itinerary
Satisfies Gates:
Owner Surface: survey-itinerary
Delegation Class: worker

## Summary

Put comparison on the railway petition. Follow each leg in either atlas scale and return without changing the order.

## Why This Exists

Let the geography of neighbouring leases and existing lines guide the next investment.

## Dependency Notes

Depends on: ONO-129

## Read Scope

- mine/
- acceptance/

## Write Scope

- mine/campaign/itinerary.c
- mine/campaign/lines.c
- mine/campaign/navigation.c
- mine/campaign/album.h
- mine/campaign/display.c
- mine/campaign/atlas.c
- mine/campaign/layout_test.c
- mine/campaign/campaign.mk
- mine/campaign/quality.mk
- acceptance/undertaking-survey/itinerary/

## Acceptance Criteria

- Check prices, proposed and paid track, disconnected and existing lines, input safety, depth, layout and map restoration.

## Validation Notes

Exercise model invariants or real button paths. Attach build-specific results under acceptance/undertaking-survey/.

## Execution Evidence

- acceptance/undertaking-survey/ONO-131.json
