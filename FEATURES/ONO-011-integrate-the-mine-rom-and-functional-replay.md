# ONO-011 Integrate the mine ROM and functional replay

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: 
Lane: 
Satisfies Gates: MINE-ROM, MINE-COVERAGE
Owner Surface: integration
Delegation Class: worker

## Summary

Build the emulator-qualified candidate and reproduce the full mine loop from pad inputs.

## Why This Exists

Tie reviewed capabilities and measurements to one reproducible source and binary identity.

## Dependency Notes

Depends on: ONO-004, ONO-005, ONO-006, ONO-007, ONO-008, ONO-009, ONO-010, ONO-013, ONO-014

## Read Scope

- PRD.md
- ARCHITECTURE.md
- mine/src/
- mine/assets/
- mine/tests/
- gates/
- mine/src/fsm.def
- references/mine-v1-state-machine.md

## Write Scope

- mine/src/main.c
- mine/Makefile
- mine/README.md
- mine/tools/replay/
- mine/build/
- acceptance/mine-v1/ONO-011.json
- acceptance/mine-v1/integration/
- acceptance/mine-v1/coverage/
- mine/src/hal.c
- mine/src/hal.h
- mine/src/game.c
- mine/src/game.h
- mine/tools/preview/
- acceptance/mine-v1/stress/

## Acceptance Criteria

- Build with the recorded toolchain and flags to `mine/build/ono-sendai-mine.gbc`. Capture SHA-256, size, cartridge header fields, source revision or source input manifest, build command, and emulator version.
- An independent replay of the exact ROM from reset confirms inspection and safe placement, surface sale plus operating cost, research in both branches, one advanced build, a defended wave, and a documented failure or recovery path.
- Run a workload through world offsets 0 and 48 and the documented maximum simultaneous activity. Record native screen captures, memory and frame timing readings, and each threshold verdict against the architecture.
- Record ticket-level acceptance references and the remaining physical device checks. The emulator candidate is ready when every emulator gate has evidence and a named reviewer.
- Run the integrated native art and renderer check with surface, active gallery and deep threat captures. Verify pad navigation and a crowded frame on the exact ROM.
- Regenerate the model graph and compare the integrated runtime trace with its transition manifest. Include a connected pad-driven sequence across placement, freight, threats, research, and the actual session states.
- Pass `make test` and `make coverage` from `mine/`. Exercise complex mock-boundary scenarios against the real integrated implementation. Achieve at least 90 percent executable line coverage and at least 90 percent branch coverage with taken branches counted. Archive LLVM raw profiles, JSON and LCOV reports, compiler and tool flags, source inventory and hashes, denominators and counts. A scope omission or coverage shortfall fails candidate acceptance.

## Validation Notes

Run the clean build and deterministic replay, verify SHA-256 and header, collect emulator traces and native captures, and log gate verdicts against this binary. Record the commands, observed results, evidence paths and actual reviewer in `acceptance/mine-v1/ONO-011.json`.

## Execution Evidence

- acceptance/mine-v1/ONO-011.json
