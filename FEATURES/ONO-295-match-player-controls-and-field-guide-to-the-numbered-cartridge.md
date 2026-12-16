# ONO-295 Match player controls and field guide to the numbered cartridge

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_build_player
Satisfies Gates:
Owner Surface: hours-build-player
Delegation Class: worker

## Summary

Update the offline instructions, game identification and illustrated practice pages.

## Why This Exists

A printed menu path must be reachable in the matching cartridge.

## Dependency Notes

Depends on: ONO-291, ONO-292, ONO-293

## Read Scope

- mine/campaign/
- mine/src/
- acceptance/undertaking-navigation/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/hours/player.mjs
- mine/house/pack.mjs
- acceptance/undertaking-edition/player/
- acceptance/undertaking-edition/guide/
- README.md

## Acceptance Criteria

- Use the same Build number in the offline player, guide and package. Remove all instructions for changing layouts. Keep eight practice saves and existing player save keys.
- Check the browser, exact embedded bytes, title, menus and returns. Render the guide and check its links and native images.

## Validation Notes

Check the browser, exact embedded bytes, title, menus and returns. Render the guide and check its links and native images.

## Execution Evidence

- acceptance/undertaking-edition/release/guide-check.json
- acceptance/undertaking-edition/release/verification.json
- acceptance/undertaking-edition/release/kit-qa.json
- acceptance/undertaking-edition/release/Undertaking-Build-001.pdf
