# ONO-081 Mark long journeys and changes of scale in the world

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: crossing
Satisfies Gates:
Owner Surface: campaign-crossing
Delegation Class: worker

## Summary

Mark long journeys and changes of scale in the world for the Undertaking campaign.

## Why This Exists

JC accepts a pause during major transitions. The screen can acknowledge an order while the field or destination is being prepared.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- mine/

## Write Scope

- mine/campaign/transfer.c
- mine/campaign/crossing.inc
- mine/src/hal.c
- mine/campaign/display.c
- mine/campaign/navigation.c
- acceptance/undertaking-campaign/crossing/

## Acceptance Criteria

- Acknowledge travel or filing the journal without an extra button. Show an engraved marker while changing lens. Do not hide normal pans or charge a shift for loading.

## Validation Notes

Check the card timing, destination and quoted fare. Keep the same simulation tick on a change of scale, and no extra shift when saving or loading.

## Execution Evidence

- acceptance/undertaking-campaign/crossing/ONO-081.json
