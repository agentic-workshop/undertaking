# ONO-193 Keep a casebook of interlocking frontier histories

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_cases
Satisfies Gates:
Owner Surface: hours-cases
Delegation Class: worker

## Summary

Support authored multi-stage cases, physical evidence, competing outcomes, location, factions, costs, locks and review. Expose actionable progress without revealing the sleeper.

## Why This Exists

JC requested a full native expansion across House, city, frontier and mines. Keep a casebook of interlocking frontier histories.

## Dependency Notes

Depends on: ONO-170

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/hours/cases.c
- mine/campaign/hours/casebook.c
- mine/campaign/hours/docket.mjs
- acceptance/undertaking-hours/cases/

## Acceptance Criteria

- Support authored multi-stage cases, physical evidence, competing outcomes, location, factions, costs, locks and review. Expose actionable progress without revealing the sleeper.

## Play and integration

One casebook records where to go, what is missing, why a witness cares, a competing offer, the cost and the conclusion actually signed. Information is free, commitments are checked against current resources and place.

Related work includes [ONO-180](ONO-180-let-families-and-institutions-remember-the-owner.md), [ONO-181](ONO-181-count-time-spent-doing-business-in-saint-orra.md), [ONO-194](ONO-194-give-the-bell-its-witnesses-and-lost-hours.md), [ONO-195](ONO-195-give-the-hollow-stag-its-disputed-crossings.md), [ONO-196](ONO-196-give-the-moth-queen-her-exchanged-lives.md), [ONO-197](ONO-197-bind-the-families-by-competing-civic-petitions.md), [ONO-198](ONO-198-award-heirlooms-and-advance-the-summit-through-story.md), [ONO-221](ONO-221-write-and-validate-the-case-graph-across-all-four-cycles.md).

## Validation Notes

Follow a chain from its first rumour through a save, choice and further consequence. Open all locked and completed states. A failed or repeated claim may never pay.

Retain inputs and outcomes under `acceptance/undertaking-hours/cases/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/cases/README.md
- acceptance/undertaking-hours/cases/contract.c
