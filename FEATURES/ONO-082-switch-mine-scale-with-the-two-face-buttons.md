# ONO-082 Switch mine scale with the two face buttons

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: shortcut
Satisfies Gates:
Owner Surface: campaign-shortcut
Delegation Class: worker

## Summary

Switch mine scale with the two face buttons for the Undertaking campaign.

## Why This Exists

JC wants A and B at the same time to toggle 1x and 3x wherever the two views exist.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- mine/

## Write Scope

- mine/src/game.c
- mine/src/ui.c
- mine/src/zoom_controls.c
- mine/campaign/chord_test.py
- mine/campaign/player.html
- mine/campaign/player_test.py
- acceptance/undertaking-campaign/shortcut/

## Acceptance Criteria

- Keep the same site, camera state and any open order. Accept a slight offset either way. One press toggles once. Do not spend or escape on chord or release. Keep the menu shortcut and ordinary taps.

## Validation Notes

Verify real cartridge button timings at both scales with a paused field, a pending paid order, edge locations, multiple mines and ordinary single actions. Verify the shared browser cartridge.

## Execution Evidence

- acceptance/undertaking-campaign/shortcut/ONO-082.json
