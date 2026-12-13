# ONO-110 Engrave streets and contiguous House influence

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: town_art
Satisfies Gates:
Owner Surface: reach-town-art
Delegation Class: worker

## Summary

Draw the scrolling city from the district model with detailed native patterns, legible landmarks and visible borders.

## Why This Exists

JC asked for a growing city, a larger explorable region, railway networks and a tutorial that follows play.

## Dependency Notes

Depends on: ONO-096

## Read Scope

- mine/
- acceptance/

## Write Scope

- mine/campaign/cityscape.c
- mine/campaign/cityscape.h
- mine/campaign/scenery/city*
- acceptance/undertaking-reach/

## Acceptance Criteria

- Preview and inspect 160 by 144 emulator frames in multiple plans, with growth and a connected player boundary. Check tile, palette and object limits.

## Validation Notes

Check the relevant host rules and real controller paths against the reviewed cartridge. Retain evidence under acceptance/undertaking-reach/.

## Execution Evidence

- acceptance/undertaking-reach/ONO-110.json
