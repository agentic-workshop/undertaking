# ONO-086 Show working mine sprites beside their explanations

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-codex
Lane: specimens
Satisfies Gates:
Owner Surface: codex-specimens
Delegation Class: worker

## Summary

Reuse the cartridge’s gauges, mine sprites and 3× poses as labelled illustrations of the things a player sees in the field.

## Why This Exists

A cargo cue can look like a fault or an enemy. Matching the exact silhouette makes the book useful in the middle of a shift.

## Dependency Notes

Depends on: ONO-036

## Read Scope

- references/undertaking/codex/
- gates/UNDERTAKING-CODEX.md
- mine/

## Write Scope

- mine/campaign/codex/specimens/
- acceptance/undertaking-codex/specimens/

## Acceptance Criteria

- Match all eight HUD glyphs to their meanings and show the separate till and threat warnings. Match a drill, a loaded and empty cart, the cage, crane, truck and one underground danger to actual game art. Include at least one compact icon paired with its detailed counterpart.
- Draw the 24 by 24 version from the detailed assets, with the right grade, orientation and palette. Verify a representative loaded pose and an empty one side by side. Keep any optional movement local to the illustration and keep the explanation readable while still.
- Count actual objects and scanlines including focus and decorative objects. Use background tiles for precomposed or static art when useful. Do not shrink a detailed sprite to relieve pressure.
- Give every specimen a text label and canonical source identifier. A missing key must fail the art build.

## Validation Notes

Compare native crops with the relevant field art using decoded RGB555 pixels. Exercise the busiest page, both poses of a moving example, a page without art and a return to 3×. Record peak tile, palette, object and per-line use.

## Execution Evidence

- acceptance/undertaking-codex/specimens/ONO-086.json
