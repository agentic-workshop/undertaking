# ONO-236 Let a veteran acquire a second disposition through service

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_veterans
Satisfies Gates:
Owner Surface: hours-veterans
Delegation Class: worker

## Summary

At 48 XP, let the job which earned the level shape a second, lasting trait. Name it on the complete sheet. Explain the advantage and the drawback, show both in actual authority and make them follow the individual across transfers.

## Why This Exists

The deed gives candidates their early disposition. Two officers with the same origins should diverge after a career on different assignments.

## Dependency Notes

Depends on: ONO-177, ONO-178, ONO-179, ONO-210, ONO-212, ONO-217

## Read Scope

- mine/
- acceptance/undertaking-hours/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/hours/careers.c
- mine/campaign/hours/leaders.h
- mine/campaign/hours/profiles.c
- mine/campaign/hours/roster.c
- mine/campaign/hours/glossary.c
- mine/campaign/hours/hours.c
- mine/campaign/hours/state.h
- acceptance/undertaking-hours/veterans/

## Acceptance Criteria

- Reach the threshold by service, in the field and by regency, with an interrupted career, inherited veteran, rescue, post change and retirement. No reroll on inspection, travel, retirement of another officer or cold load. Test every disposition against the actual authority calculation, delayed reports and an [i] return.

## Validation Notes

Reach the threshold by service, in the field and by regency, with an interrupted career, inherited veteran, rescue, post change and retirement. No reroll on inspection, travel, retirement of another officer or cold load. Test every disposition against the actual authority calculation, delayed reports and an [i] return. Keep the record under acceptance/undertaking-hours/veterans/ and identify the tested edition.

## Execution Evidence

- acceptance/undertaking-hours/veterans/README.md
- acceptance/undertaking-hours/veterans/check.c
