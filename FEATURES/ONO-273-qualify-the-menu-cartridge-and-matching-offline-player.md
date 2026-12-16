# ONO-273 Qualify the menu cartridge and matching offline player

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_release
Satisfies Gates:
Owner Surface: hours-nav-release
Delegation Class: worker

## Summary

Deliver an identifiable menu release with tested controller guidance.

## Why This Exists

A browser shell can conceal a different ROM or share incompatible progress.

## Dependency Notes

Depends on: ONO-272, ONO-279, ONO-289

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- acceptance/undertaking-navigation/release/
- acceptance/undertaking-navigation/player/
- acceptance/undertaking-navigation/README.md
- acceptance/undertaking-navigation/verify*
- README.md
- acceptance/undertaking-navigation/qualification/

## Acceptance Criteria

- Rebuild the same ROM, verify timing and journals, compare native screens across emulators, isolate player storage and bind release hashes.
- Publish local evidence and a short illustrated controls guide. Exclude device writes and remote changes.
- Check the eight practice saves in the extracted kit. Replay the untrained hand in both lenses in offline Chromium. Support the practice routes with an illustrated field guide.

## Validation Notes

Run cartridge, navigation, save and offline player checks on the delivered bytes.

## Execution Evidence

- acceptance/undertaking-navigation/release/bundle.json
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
- acceptance/undertaking-navigation/release/build-proof.json
- acceptance/undertaking-navigation/release/kit-qa.json
- acceptance/undertaking-navigation/release/Undertaking-Power-Menu.json
- acceptance/undertaking-navigation/release/verification.json
- acceptance/undertaking-navigation/release/README.md
- acceptance/undertaking-navigation/README.md
- acceptance/undertaking-navigation/player/guide-qa.json
- acceptance/undertaking-navigation/release/kit-imports.json
