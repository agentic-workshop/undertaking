# ONO-117 Qualify the Reach on cartridge and in the player

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: qualification
Satisfies Gates:
Owner Surface: reach-qualification
Delegation Class: worker

## Summary

Deliver a native playable candidate and fresh captures of the expanded experience through a complete campaign.

## Why This Exists

JC asked for a growing city, a larger explorable region, railway networks and a tutorial that follows play.

## Dependency Notes

Depends on: ONO-096

## Read Scope

- mine/
- acceptance/

## Write Scope

- mine/campaign/
- mine/house/pack.mjs
- site/
- acceptance/undertaking-campaign/
- acceptance/undertaking-codex/
- acceptance/undertaking-reach/
- mine/Makefile
- mine/README.md
- README.md

## Acceptance Criteria

- Build a clean cartridge within 4 MiB, qualify transfers, controls, timing, branching, save recovery and offline parity. Deliver a single ROM, playtest kit and concrete evidence with hardware limits.

## Validation Notes

Check the relevant host rules and real controller paths against the reviewed cartridge. Retain evidence under acceptance/undertaking-reach/.

## Execution Evidence

- acceptance/undertaking-reach/ONO-117.json
