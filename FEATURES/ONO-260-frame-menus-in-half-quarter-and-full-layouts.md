# ONO-260 Frame menus in half quarter and full layouts

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_profiles
Satisfies Gates:
Owner Surface: hours-nav-profiles
Delegation Class: worker

## Summary

Make the artwork allocation a player preference across menu lists.

## Why This Exists

Large scenes compete with detailed orders on a 160 by 144 screen.

## Dependency Notes

Depends on: ONO-259

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/campaign/menu/frame.c
- mine/campaign/menu/frame.h
- mine/campaign/menu/settings.c

## Acceptance Criteria

- Half shows a substantial scene and short scrolling list. Quarter uses a narrow illustrated banner. Full uses the entire LCD for navigation.
- Changing presentation preserves order identity and availability. Maps stay playable and readers can use the whole screen.

## Validation Notes

Compare equivalent routes in all three profiles with both long and short lists.

## Execution Evidence

- acceptance/undertaking-navigation/design/banners/README.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
