# ONO-174 Unify context tabs and vertical reading on the handheld

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_navigation
Satisfies Gates:
Owner Surface: hours-navigation
Delegation Class: worker

## Summary

Left and Right change subject. Up and Down scroll explanations and options with a visible bar and exact focus restoration. Keep directional maps, quantity controls and cancellable signing clear.

## Why This Exists

JC requested a full native expansion across House, city, frontier and mines. Unify context tabs and vertical reading on the handheld.

## Dependency Notes

Depends on: ONO-170

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/navigation.c
- mine/campaign/hours/navigation.inc
- mine/campaign/hours/scroll.c
- acceptance/undertaking-hours/navigation/

## Acceptance Criteria

- Left and Right change subject. Up and Down scroll explanations and options with a visible bar and exact focus restoration. Keep directional maps, quantity controls and cancellable signing clear.

## Play and integration

Select opens the House, Start the Journal. The horizontal axis changes subject on a card, never reveals the next names in a list. Show a selected tab and a proportionate vertical thumb. Spatial maps, quantity selection and seed composition have labelled directional modes.

Related work includes [ONO-175](ONO-175-cut-a-seven-good-alphabet-and-a-shared-menu-frame.md), [ONO-176](ONO-176-give-the-house-a-seat-and-a-working-cabinet.md), [ONO-207](ONO-207-give-every-managed-asset-a-comparable-character-sheet.md), [ONO-214](ONO-214-read-plan-and-buy-research-in-six-branches.md), [ONO-219](ONO-219-verify-information-and-back-navigation-from-every-sheet.md).

## Validation Notes

Continue beyond the first and last items, cross a section with no actions, cancel a quote and reverse an info jump. Compare the cursor, page, context, section and any active map location before and after.

Retain inputs and outcomes under `acceptance/undertaking-hours/navigation/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/navigation/README.md
- acceptance/undertaking-hours/navigation/navigation.json
