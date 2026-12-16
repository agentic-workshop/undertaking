# ONO-287 Teach hands to defend through House research

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_training
Satisfies Gates:
Owner Surface: hours-nav-training
Delegation Class: worker

## Summary

Expose a visible five-rank path through the central tech tree for the crew response.

## Why This Exists

Players need a reason to invest before installing another tower and must see what each rank does.

## Dependency Notes

Depends on: ONO-286

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/campaign/hours/science.c
- mine/campaign/hours/engineering.c
- mine/campaign/hours/roster_pit.c
- mine/campaign/menu/entries/study.json
- mine/campaign/menu/entries/civic.json
- mine/campaign/hours/research.c
- mine/campaign/hours/glossary.h
- acceptance/undertaking-navigation/response/

## Acceptance Criteria

- Make every rank change a useful outcome, explain it from the crew register and tech review, and apply the benefit across holdings.
- Preserve journal history, other patent effects, exact linked Back and existing House payment rules.

## Validation Notes

Quote and buy ranks with the pad, restore from a save and compare the effect at rank zero and rank five.

## Execution Evidence

- acceptance/undertaking-navigation/response/research/README.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
- acceptance/undertaking-navigation/response/research/evidence.json
- acceptance/undertaking-navigation/response/research/lesson.json
