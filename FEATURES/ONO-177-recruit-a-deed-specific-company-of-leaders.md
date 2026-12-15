# ONO-177 Recruit a deed-specific company of leaders

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_leaders
Satisfies Gates:
Owner Surface: hours-leaders
Delegation Class: worker

## Summary

Give each deed dozens of actual candidates and twelve retained seats. Preserve Shaw, ensure distinct identities and show vocation, fee, traits and origins before hiring.

## Why This Exists

JC requested a full native expansion across House, city, frontier and mines. Recruit a deed-specific company of leaders.

## Dependency Notes

Depends on: ONO-170

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/directory.c
- mine/campaign/hours/leaders.c
- mine/campaign/hours/roster.c
- acceptance/undertaking-hours/leaders/

## Acceptance Criteria

- Give each deed dozens of actual candidates and twelve retained seats. Preserve Shaw, ensure distinct identities and show vocation, fee, traits and origins before hiring.

## Play and integration

Offer 48 deed-keyed candidates with names, fees, domain strengths, backgrounds and portrait details. Twelve seats can be retained at once. Preserve Shaw's history. Never roll new traits by browsing or reloading.

Related work includes [ONO-178](ONO-178-earn-experience-and-shape-ranks-and-quirks.md), [ONO-179](ONO-179-illustrate-the-hiring-hall-and-house-seals.md), [ONO-209](ONO-209-keep-staff-loyal-and-resist-corruption.md), [ONO-215](ONO-215-equip-complementary-field-and-office-skills.md).

## Validation Notes

Measure distinct names and offers on multiple deeds, hire past the old sixth slot, reject the same signature twice, change an appointment, recall it and restore. Check delayed deaths and vacancies.

Retain inputs and outcomes under `acceptance/undertaking-hours/leaders/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/leaders/README.md
