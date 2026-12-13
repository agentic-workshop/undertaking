# ONO-147 Reconcile the local and archived Surveyors builds

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: economy_rebuild
Satisfies Gates:
Owner Surface: economy-rebuild
Delegation Class: worker

## Summary

Determine why the same R8 source produces a different binary here and whether the two builds play alike.

## Why This Exists

Make the economic playtest and its results reproducible on the game that players receive.

## Dependency Notes

Depends on: ONO-135

## Read Scope

- mine/
- acceptance/undertaking-survey/
- acceptance/undertaking-balance/

## Write Scope

- acceptance/undertaking-balance/rebuild/
- mine/campaign/quality.mk
- mine/campaign/qualify.py

## Acceptance Criteria

- Record the reference and local hashes, input tree, tools, differences and limits on byte reproduction. Test the native controller route against both images and retain the exact R8 pair for comparison.
- Run the packed journal test with the default macOS linker while preserving the cartridge layout.
- Start the campaign suite in a fresh Python worker even when the older mine replay folder is first on the inherited import path.

## Validation Notes

Validate input hashes, executable headers and independent outcomes without altering the reference release.

## Execution Evidence

- acceptance/undertaking-balance/rebuild/README.md
- acceptance/undertaking-balance/rebuild/results.json
