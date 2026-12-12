# ONO-096 Qualify and package the illustrated Codex

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-codex
Lane: integration
Satisfies Gates: UNDERTAKING-CODEX
Owner Surface: codex-integration
Delegation Class: manual

## Summary

Review the book as a combined campaign feature and identify one exact image for a handheld test.

## Why This Exists

Final sign-off requires proof on the same build, including deployment size, save compatibility and game behavior outside the reader.

## Dependency Notes

Depends on: ONO-057, ONO-095

## Read Scope

- references/undertaking/codex/
- gates/UNDERTAKING-CODEX.md
- mine/

## Write Scope

- mine/campaign/README.md
- mine/campaign/player/
- acceptance/undertaking-codex/release/

## Acceptance Criteria

- Review all subject and link coverage, a native gallery, cost examples and spoiler checks against the agreed brief. Check that the browser and gamepad guide describe the same buttons and that browser play embeds the reviewed cartridge.
- Rebuild from a clean tree. Check CGB headers, checksums, bank layout, journal readback, stack, LCD and sprite limits, old opening, full campaign and both mine cameras. Remain within four MiB.
- Record exact hashes, tested routes, reviewer and deviations in the dedicated gate. Keep this qualification separate from the earlier campaign checkpoint and physical verdict. Do not replace a site or flash a cartridge as part of this packet.

## Validation Notes

Run the gate from a fresh copy and verify the downloadable checksums. Check an existing campaign save, a new game with no external RAM, every ending route and two back-to-back reading sessions. Give the physical packet one reproducible candidate.

## Execution Evidence

- acceptance/undertaking-codex/integration/ONO-096.json
