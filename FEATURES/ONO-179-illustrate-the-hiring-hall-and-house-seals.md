# ONO-179 Illustrate the hiring hall and House seals

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_portraits
Satisfies Gates:
Owner Surface: hours-portraits
Delegation Class: worker

## Summary

Distinctive seeded portrait details, silhouette, clothing and insignia must agree with the candidate and persist through hiring and promotion.

## Why This Exists

JC requested a full native expansion across House, city, frontier and mines. Illustrate the hiring hall and House seals.

## Dependency Notes

Depends on: ONO-170

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/hours/portraits.c
- mine/campaign/hours/portraits.mjs
- acceptance/undertaking-hours/portraits/

## Acceptance Criteria

- Distinctive seeded portrait details, silhouette, clothing and insignia must agree with the candidate and persist through hiring and promotion.

## Play and integration

Use the candidate ID rather than the current list row. Share recognisable face geometry with the existing interviews. Change clothing and accents by trade or origin. Preserve contrast on the native LCD.

Related work includes [ONO-175](ONO-175-cut-a-seven-good-alphabet-and-a-shared-menu-frame.md), [ONO-177](ONO-177-recruit-a-deed-specific-company-of-leaders.md), [ONO-207](ONO-207-give-every-managed-asset-a-comparable-character-sheet.md).

## Validation Notes

Compare one person in two views and two people at the same rank. Check pattern count, ink limits and no drawing over the fee, title or tabs.

Retain inputs and outcomes under `acceptance/undertaking-hours/portraits/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/portraits/README.md
