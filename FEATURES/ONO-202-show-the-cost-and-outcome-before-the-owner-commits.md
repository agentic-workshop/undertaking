# ONO-202 Show the cost and outcome before the owner commits

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_flow
Satisfies Gates:
Owner Surface: hours-flow
Delegation Class: worker

## Summary

Review trade, finance, field, Council, offices, Atlas and victory screens for tab/scroll consistency, clear costs, decision flow and unambiguous recovery.

## Why This Exists

JC requested a full native expansion across House, city, frontier and mines. Show the cost and outcome before the owner commits.

## Dependency Notes

Depends on: ONO-174, ONO-175, ONO-176, ONO-179, ONO-182, ONO-183, ONO-184, ONO-185, ONO-200, ONO-207, ONO-214, ONO-215, ONO-216, ONO-218, ONO-220

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/finance.c
- mine/campaign/borough.c
- mine/campaign/land.c
- mine/campaign/desk.c
- mine/campaign/directory.c
- mine/campaign/type.h
- mine/campaign/pit_stock.h
- mine/campaign/hours/statements.inc
- mine/campaign/hours/sheets.c
- mine/campaign/hours/scroll.c
- mine/campaign/hours/signing.c
- mine/campaign/hours/navigation.inc
- mine/campaign/hours/glossary_estate.c
- mine/campaign/hours/hours_pages.c
- mine/campaign/hours/roster_pit.c
- acceptance/undertaking-hours/help_checks/targets.py
- mine/campaign/hours/ascent.c
- mine/campaign/conclusion.c
- mine/campaign/hours/finance.inc
- mine/campaign/display.c
- mine/campaign/codex/reader/reader.c
- mine/campaign/hours/player.mjs
- mine/campaign/hours/glossary_studies.c
- mine/campaign/README.md
- mine/campaign/council.c
- mine/campaign/hours/cabinet.c
- acceptance/undertaking-hours/help_checks/replay.py
- mine/campaign/hours/science.c
- mine/campaign/hours/glossary_print.h
- mine/campaign/hours/roster.c
- mine/campaign/hours/orders.c
- mine/campaign/hours/glossary.h
- mine/campaign/hours/profiles.c
- mine/campaign/hours/glossary.c
- mine/campaign/hours/glossary_index.inc
- acceptance/undertaking-hours/science/replay.py
- mine/campaign/hours/orders.h
- mine/campaign/hours/plans.c
- mine/campaign/hours/talents.c
- mine/campaign/hours/gear.c
- mine/campaign/hours/clock.c
- mine/campaign/tutor_pages.c
- mine/campaign/hours/security.c
- acceptance/undertaking-hours/combinations/ranks.inc
- acceptance/undertaking-hours/flow/wet/
- mine/campaign/hours/tactics.c
- acceptance/undertaking-hours/patents/patent_test.c
- acceptance/undertaking-hours/talents/check.c
- acceptance/undertaking-hours/flow/

## Acceptance Criteria

- Review trade, finance, field, Council, offices, Atlas and victory screens for tab/scroll consistency, clear costs, decision flow and unambiguous recovery.

## Play and integration

Compare every domain against one interaction contract. Remove ambiguous bottom prompts and shortcuts which hide a cost. Keep precise controls for a price ticket, spatial map, running operation or irreversible choice.

Related work includes [ONO-174](ONO-174-unify-context-tabs-and-vertical-reading-on-the-handheld.md), [ONO-175](ONO-175-cut-a-seven-good-alphabet-and-a-shared-menu-frame.md), [ONO-207](ONO-207-give-every-managed-asset-a-comparable-character-sheet.md), [ONO-219](ONO-219-verify-information-and-back-navigation-from-every-sheet.md).

## Validation Notes

Measure all shipped rows in pixels and check choices, side effects and parent focus. Retain the worst case for each domain and review actual LCDs.

Retain inputs and outcomes under `acceptance/undertaking-hours/flow/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/flow/README.md
- acceptance/undertaking-hours/flow/layout.txt
- acceptance/undertaking-hours/flow/metrics.md
- acceptance/undertaking-hours/flow/wet/README.md
- acceptance/undertaking-hours/flow/research/README.md
