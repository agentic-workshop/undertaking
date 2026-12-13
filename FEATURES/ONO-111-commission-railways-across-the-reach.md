# ONO-111 Commission railways across the Reach

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: rail
Satisfies Gates:
Owner Surface: reach-rail
Delegation Class: worker

## Summary

Let the player select endpoints on the map and join lines into a network with real economic consequences.

## Why This Exists

JC asked for a growing city, a larger explorable region, railway networks and a tutorial that follows play.

## Dependency Notes

Depends on: ONO-096

## Read Scope

- mine/
- acceptance/

## Write Scope

- mine/campaign/rail*.c
- mine/campaign/rail.h
- mine/campaign/lines.c
- acceptance/undertaking-reach/

## Acceptance Criteria

- Price and confirm construction. Preserve cash on refusal or cancel. Direct, multi-hop and unconnected journeys differ. Test revenue or freight, city connections, retained works and disconnection.

## Validation Notes

Check the relevant host rules and real controller paths against the reviewed cartridge. Retain evidence under acceptance/undertaking-reach/.

## Execution Evidence

- acceptance/undertaking-reach/ONO-111.json
