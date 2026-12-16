# ONO-293 Show the build number on the cartridge title screen

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_build_stamp
Satisfies Gates:
Owner Surface: hours-build-stamp
Delegation Class: worker

## Summary

Establish one monotonically increasing Build number and print Build 001 on the title in the established visual language.

## Why This Exists

Earlier editions looked identical on a cold boot.

## Dependency Notes

Depends on: ONO-273

## Read Scope

- mine/campaign/
- mine/src/
- acceptance/undertaking-navigation/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/art/title.mjs
- mine/campaign/art/export.mjs
- mine/campaign/hours/build-number.mjs
- mine/campaign/cover.c
- mine/campaign/campaign.mk
- acceptance/undertaking-edition/title/

## Acceptance Criteria

- Keep the build stamp readable from the first settled screen, after moving either way and after a Codex visit. Keep the title, crest, pointers, animation and save version.
- Check native pixels, build dependencies and a second build number in an isolated generator run.

## Validation Notes

Check native pixels, build dependencies and a second build number in an isolated generator run.

## Execution Evidence

- acceptance/undertaking-edition/title/replay.py
- acceptance/undertaking-edition/release/verification.json
