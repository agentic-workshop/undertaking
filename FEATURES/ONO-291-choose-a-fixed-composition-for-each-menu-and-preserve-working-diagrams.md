# ONO-291 Choose a fixed composition for each menu and preserve working diagrams

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_build_frames
Satisfies Gates:
Owner Surface: hours-build-frames
Delegation Class: worker

## Summary

Give the player enough room to read each decision and keep illustrations with meaning.

## Why This Exists

One player setting can crop a portrait or bury a long order list.

## Dependency Notes

Depends on: ONO-273

## Read Scope

- mine/campaign/
- mine/src/
- acceptance/undertaking-navigation/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/menu/frame.c
- mine/campaign/menu/paper.c
- mine/campaign/display.c
- mine/campaign/hours/roster.c
- mine/campaign/borough.c
- mine/campaign/menu/layout.h
- mine/campaign/menu/orders.c
- acceptance/undertaking-edition/design/
- PRD.md
- ARCHITECTURE.md

## Acceptance Criteria

- Keep large scenes for portraits and sparse narrative, strips for travel and orientation, whole screens for decisions and long lists. Keep live pipes, sockets, world views and illustrated readings.
- Check every menu family at the cartridge resolution. Verify stable choice and scroll position, usable labels, tabs, transitions, and the dial.

## Validation Notes

Check every menu family at the cartridge resolution. Verify stable choice and scroll position, usable labels, tabs, transitions, and the dial.

## Execution Evidence

- acceptance/undertaking-edition/design/README.md
- acceptance/undertaking-edition/release/verification.json
