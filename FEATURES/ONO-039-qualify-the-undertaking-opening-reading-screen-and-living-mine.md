# ONO-039 Qualify the Undertaking opening, reading screen and living mine

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-opening
Lane: qualification
Satisfies Gates: MINE-ROM
Owner Surface: qualification
Delegation Class: worker

## Summary

Bind title, reader and atmosphere to one reproducible homebrew cartridge and a correct playable preview.

## Why This Exists

Bind title, reader and atmosphere to one reproducible homebrew cartridge and a correct playable preview.

## Dependency Notes

Depends on: ONO-036, ONO-037, ONO-038

## Read Scope

- none

## Write Scope

- mine/
- references/undertaking-state-machine.md
- PRD.md
- ARCHITECTURE.md
- FEATURE_DECOMPOSITION.md
- .gitattributes
- acceptance/undertaking-opening/

## Acceptance Criteria

- At least 90 percent of executable lines and branch outcomes, connected game-state scenarios, modeled navigation, native captures and motion, scored timing, read-only live and stepped browser replays.

## Validation Notes

Use native and host state observations and exact ROM and model identity in the Undertaking opening acceptance records.

## Execution Evidence

- acceptance/undertaking-opening/ONO-039.json
