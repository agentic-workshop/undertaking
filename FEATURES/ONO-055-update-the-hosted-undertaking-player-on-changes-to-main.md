# ONO-055 Update the hosted Undertaking player on changes to main

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar:
Lane:
Satisfies Gates:
Owner Surface: browser-preview
Delegation Class: manual

## Summary

Publish the qualified browser player to ChatGPT Sites and build a versioned player release whenever GitHub main advances.

## Why This Exists

Keep the hosted browser game aligned with the qualified cartridge on GitHub `main` after each successful build.

## Dependency Notes

Depends on: ONO-054

The named build `undertaking-hosted-sites@r1` covers this feature. [Build membership](../dispatch/build-scopes.json)

## Read Scope

- mine/tools/preview/

## Write Scope

- site/
- .github/workflows/
- mine/tools/preview/
- ARCHITECTURE.md
- FEATURE_DECOMPOSITION.md
- acceptance/undertaking-sites/

## Acceptance Criteria

- A push to main produces one coherent player bundle from the qualified ROM and advances the release pointer only after a successful build.
- The hosted URL serves the latest successful release with same-revision ROM, emulator and telemetry assets. A failed or unavailable update leaves a playable build.

## Validation Notes

Verify the GitHub Actions run, raw release pointer, deployed Sites route and a browser playthrough of the first sale.

## Execution Evidence

- acceptance/undertaking-sites/ONO-055.json
