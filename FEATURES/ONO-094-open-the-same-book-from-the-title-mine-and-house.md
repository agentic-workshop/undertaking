# ONO-094 Open the same book from the title mine and House

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-codex
Lane: entrances
Satisfies Gates:
Owner Surface: codex-entrances
Delegation Class: worker

## Summary

Connect Read Codex, Pause and the House journal to a shared reader. Preserve each caller and its exact return behavior.

## Why This Exists

A lookup made halfway through an order should be safe. The book must not count as travelling, opening a message or confirming a transaction.

## Dependency Notes

Depends on: ONO-093

## Read Scope

- references/undertaking/codex/
- gates/UNDERTAKING-CODEX.md
- mine/

## Write Scope

- mine/src/ui.c
- mine/src/game.c
- mine/src/render.c
- mine/campaign/desk.c
- mine/campaign/navigation.c
- mine/campaign/display.c
- mine/campaign/album.h
- mine/campaign/codex/caller/
- acceptance/undertaking-codex/entrances/

## Acceptance Criteria

- Expose one labelled Codex option in each existing entry menu. Retain Journal save, restore, objective, recipes, paths and sound functions. Keep access before a deed exists and before the drum is fitted.
- Handle B at the root according to the entrance, and Start as a direct exit. Preserve the title row, paused order, reticle, scroll, scale, House page, roster row, destination, map cell and mute state. Protect against a held entry or exit button.
- Reading has no economic side effects. Preserve the world tick, shifts, live freight, deadlines, pending delivery, mail status, selection, save bytes and progression. Reader links can never execute a House order.
- Fully restore display caches, both VRAM banks as necessary, scanline lighting, sprites, HUD, palettes and audio behavior. Do not print personal data or a hidden identity in the title reader.

## Validation Notes

Enter at a cold title and an occupied save, at both mine scales with a paid order pending, and from the journal over a distant holding, a train quote and a ward. Compare the first settled display plus semantic pre/post hashes, including pending news and uncommitted costs.

## Execution Evidence

- acceptance/undertaking-codex/entrances/ONO-094.json
