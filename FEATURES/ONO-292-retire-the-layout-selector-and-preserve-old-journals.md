# ONO-292 Retire the layout selector and preserve old journals

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_build_journal
Satisfies Gates:
Owner Surface: hours-build-journal
Delegation Class: worker

## Summary

Remove layout controls from all menus, tips, and stored preferences while retaining the sound, tutorial, map and city actions.

## Why This Exists

A prior save must never dictate the new design or lose its campaign.

## Dependency Notes

Depends on: ONO-273

## Read Scope

- mine/campaign/
- mine/src/
- acceptance/undertaking-navigation/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/journal.c
- mine/campaign/navigation.c
- mine/campaign/menu/settings.c
- mine/campaign/menu/input.c
- mine/campaign/menu/icons.h
- mine/campaign/menu/paint.c
- mine/campaign/menu/layout.h
- mine/campaign/menu/orders.c
- mine/campaign/hours/cabinet.c
- mine/campaign/hours/hours_pages.c
- mine/campaign/hours/navigation.inc
- mine/campaign/hours/scroll.c
- mine/campaign/hours/codex.mjs
- mine/campaign/menu/entries/controls.json
- acceptance/undertaking-edition/journal/

## Acceptance Criteria

- Check v7 saves with all three prior preferences and the older v4 through v6 fixtures. New writes reserve the old style bytes.
- Cold load, re-save and reload, inspect journal payload, recover a damaged newest slot and test read-only browsing.

## Validation Notes

Cold load, re-save and reload, inspect journal payload, recover a damaged newest slot and test read-only browsing.

## Execution Evidence

- acceptance/undertaking-edition/journal/replay.py
- acceptance/undertaking-edition/release/verification.json
