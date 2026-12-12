# ONO-057 Carry the House from the first lease to the Sleeper

Status: in_progress
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: integration
Satisfies Gates: UNDERTAKING-CAMPAIGN
Owner Surface: mine-cartridge
Delegation Class: manual

## Summary

Build a playable 160 by 144 campaign in the existing cartridge engine with a regional hex survey, a growing city, several working mines, new artwork in both mine cameras, officers, credit, refining, city politics and a seeded finale.

## Why This Exists

Let JC play the complete rise of a House while testing whether delegation, slow reports and obligations remain interesting across scales within four MiB.

## Dependency Notes

Depends on: ONO-056, ONO-058, ONO-059, ONO-060, ONO-061, ONO-062, ONO-063, ONO-064, ONO-065, ONO-066

## Read Scope

- mine/

## Write Scope

- mine/
- acceptance/undertaking-campaign/
- PRD.md
- ARCHITECTURE.md
- FEATURE_DECOMPOSITION.md

## Acceptance Criteria

- Reach a resolved ending from a new game on the compiled cartridge using normal controls. Move between holdings with remembered construction, run the economy and face disruptions, navigate region and town, exercise both new mine views, and keep the original release intact.

## Validation Notes

Verify costs and progression over seeds, play from boot to the finale, inspect native pixels and timings at both scales, qualify the linked cartridge and the same ROM in the offline player, and record what still needs hardware testing.

## Execution Evidence

The [physical playtest checkpoint](../acceptance/undertaking-campaign/README.md) records the image, inputs, captures and emulator tests for undertaking-campaign@0e8d9167. Codex reviewed the replay evidence. JC's hardware test is pending.
