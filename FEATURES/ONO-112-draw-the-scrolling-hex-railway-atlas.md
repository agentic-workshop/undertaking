# ONO-112 Draw the scrolling hex railway atlas

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: rail_art
Satisfies Gates:
Owner Surface: reach-rail-art
Delegation Class: worker

## Summary

Render seed-specific terrain, stations and the actual rail network beyond the first survey.

## Why This Exists

JC asked for a growing city, a larger explorable region, railway networks and a tutorial that follows play.

## Dependency Notes

Depends on: ONO-096

## Read Scope

- mine/
- acceptance/

## Write Scope

- mine/campaign/atlas*.c
- mine/campaign/atlas.h
- mine/campaign/scenery/atlas*
- acceptance/undertaking-reach/

## Acceptance Criteria

- Pan across all edges, distinguish owned rails from preview and survey, verify native readability, limits and camera bounds.

## Validation Notes

Check the relevant host rules and real controller paths against the reviewed cartridge. Retain evidence under acceptance/undertaking-reach/.

## Execution Evidence

- acceptance/undertaking-reach/ONO-112.json
