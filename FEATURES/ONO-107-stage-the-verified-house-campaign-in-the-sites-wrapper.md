# ONO-107 Stage the verified House campaign in the Sites wrapper

Status: completed
Priority: P2
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: player
Satisfies Gates:
Owner Surface: campaign-player
Delegation Class: worker

## Summary

Add an opt-in local Sites build of the reviewed campaign. Keep the existing single-mine route and main publication unchanged.

## Why This Exists

A local thread preparing the campaign needs the identical cartridge, player, controls and journal. The default player includes single-mine telemetry and cannot safely consume a House journal.

## Dependency Notes

Depends on: ONO-096

## Read Scope

- mine/
- acceptance/undertaking-codex/
- site/

## Write Scope

- mine/house/pack.mjs
- site/
- acceptance/undertaking-campaign/site/

## Acceptance Criteria

- Build the campaign in a clean checkout from the qualified image, with the same packer, ROM and offline player bytes as 49da9ceb. Reject a changed cartridge or player. Leave the default build, publication target and audience untouched.
- Check the Sites manifest and actual root redirect to play.html. Boot the verified ROM and follow a reader route in a real browser. Check version 4 save import and export with no third-party requests.

## Validation Notes

Exercise the ordinary and opt-in builds in isolation. Check digest mismatches before staging, control a local production worker and record its response and browser results. No deployment.

## Execution Evidence

- acceptance/undertaking-campaign/site/ONO-107.json
