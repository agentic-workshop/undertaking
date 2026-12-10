# ONO-003 Specify the mine prototype and architecture

Status: completed
Priority: P0
Program: project-ono-sendai
Pillar: 
Lane: 
Satisfies Gates: MINE-CONTRACT
Owner Surface: product
Delegation Class: prime

## Summary

Freeze the player contract, fixed side section, simulation rules, and cartridge engineering limits for the mine.

## Why This Exists

Provide a single decision record for each rule shared by simulation, controls, art, and verification.

## Dependency Notes

Depends on: ONO-002

## Read Scope

- PRD.md
- ARCHITECTURE.md
- references/mine-screen-studies/
- llm-wiki/wiki/

## Write Scope

- PRD.md
- ARCHITECTURE.md
- acceptance/mine-v1/ONO-003.json

## Acceptance Criteria

- The PRD states the full surface-to-depth loop, player actions and win or loss conditions, targeted hardware, and the scope of the first playable and the named build.
- The architecture fixes the 20 columns by 64 rows coordinate convention, shaft footprint, 20 by 16 viewport, 20 by 2 fixed HUD, 0 through 48 scroll domain, fixed-step simulation order, map and entity bounds, and render and memory budgets.
- Document deterministic strata and seed conventions, facility footprints and route connectivity, labour and steam rules, wave and collision caps, and both research branches or the cross-branch construction rules that consume them.
- Reference the native tile and palette limits, toolchain and reproducible verification path. Record who adopted each material decision and any deferred scope.
- Specify common host and target interfaces, timer and input contracts, model identifiers and trace conventions, and coverage inventory and compiler instrumentation conventions before subsystem work begins. Distinct subsystem owners implement the interfaces and coordinate declarations in the shared state model.

## Validation Notes

Compare the two records against the user direction and all mine gates. Capture review of their common interfaces. Record the commands, observed results, evidence paths and actual reviewer in `acceptance/mine-v1/ONO-003.json`.

## Execution Evidence

- acceptance/mine-v1/ONO-003.json
