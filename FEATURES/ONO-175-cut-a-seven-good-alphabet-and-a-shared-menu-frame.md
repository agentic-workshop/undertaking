# ONO-175 Cut a seven-good alphabet and a shared menu frame

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_glyphs
Satisfies Gates:
Owner Surface: hours-glyphs
Delegation Class: worker

## Summary

Use recognisable inline material silhouettes and text in trade, inventory, recipes, pit reports, quest prices and awards. Standardise spacing, hierarchy, prompts and explanation.

## Why This Exists

JC requested a full native expansion across House, city, frontier and mines. Cut a seven-good alphabet and a shared menu frame.

## Dependency Notes

Depends on: ONO-170

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/type.h
- mine/house/letterpress.h
- mine/campaign/display.c
- mine/campaign/hours/marks.h
- acceptance/undertaking-hours/glyphs/

## Acceptance Criteria

- Use recognisable inline material silhouettes and text in trade, inventory, recipes, pit reports, quest prices and awards. Standardise spacing, hierarchy, prompts and explanation.

## Play and integration

Cinder, Salt, Ichor, Glass, Tonic, Coil and Seal must remain distinguishable without colour. Pair the mark with its written name wherever room permits. Reserve space for the scrollbar and make the selected option different in shape and ink.

Related work includes [ONO-174](ONO-174-unify-context-tabs-and-vertical-reading-on-the-handheld.md), [ONO-182](ONO-182-trade-into-a-changing-regional-market.md), [ONO-193](ONO-193-keep-a-casebook-of-interlocking-frontier-histories.md), [ONO-218](ONO-218-open-the-exact-codex-entry-beside-each-stat.md).

## Validation Notes

Inspect the seven marks together at 160 by 144 in the Exchange and inventory. Trace one good from a mine statement to a recipe, an offer and its reward. Retain the longest labels.

Retain inputs and outcomes under `acceptance/undertaking-hours/glyphs/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/glyphs/README.md
