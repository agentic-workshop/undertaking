# ONO-059 Run the campaign cartridge in the offline player

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: player
Satisfies Gates:
Owner Surface: campaign-player
Delegation Class: worker

## Summary

Run the campaign cartridge in the offline player for the Undertaking campaign.

## Why This Exists

Play the same cartridge on a Mac or phone without a second rules engine.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- mine/

## Write Scope

- mine/house/pack.mjs
- mine/campaign/player.html
- mine/campaign/player_test.py
- mine/campaign/player/
- acceptance/undertaking-campaign/player/

## Acceptance Criteria

- The offline file contains the identical ROM, working controls and checked journal import and export. The existing first journey packaging remains available.

## Validation Notes

Verify the embedded byte hash, offline play, entry, navigation and journal recovery in the vendored emulator.

## Execution Evidence

- acceptance/undertaking-campaign/player/ONO-059.json
