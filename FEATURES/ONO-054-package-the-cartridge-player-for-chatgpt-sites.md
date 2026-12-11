# ONO-054 Package the cartridge player for ChatGPT Sites

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar:
Lane:
Satisfies Gates:
Owner Surface: browser-preview
Delegation Class: manual

## Summary

Build a Sites-compatible deployment from the existing browser player, checked-in cartridge and matching telemetry evidence.

## Why This Exists

Make the same cartridge playable on the web while keeping one game source tree.

## Dependency Notes

Depends on: ONO-015

## Read Scope

- mine/build/
- mine/tools/preview/
- SignalLostResearchStation/build/web/
- acceptance/

## Write Scope

- site/
- acceptance/undertaking-sites/
- README.md
- FEATURE_DECOMPOSITION.md

## Acceptance Criteria

- A clean npm build produces Sites hosting metadata and the exact qualified ROM. A Chromium playtest completes the first sale with live telemetry.
- The wrapper reads the existing browser player and cartridge from the repository and rejects mismatched evidence.

## Validation Notes

Run npm ci and npm run build from site/. Serve the built output and check the root redirect, WebAssembly, ROM digest, and first shipment.

## Execution Evidence

- acceptance/undertaking-sites/ONO-054.json
