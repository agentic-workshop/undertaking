# ONO-012 Qualify the exact mine ROM on Chromatic

Status: planned
Priority: P1
Program: project-ono-sendai
Pillar: 
Lane: 
Satisfies Gates: MINE-CHROMATIC
Owner Surface: qualification
Delegation Class: prime

## Summary

Run the qualified emulator candidate on the target Chromatic and cartridge under an authorized physical session.

## Why This Exists

Observe device boot, controls, graphics and real-time behaviour with an exact binary and identified hardware.

## Dependency Notes

Depends on: ONO-011

## Read Scope

- PRD.md
- ARCHITECTURE.md
- mine/build/ono-sendai-mine.gbc
- acceptance/mine-v1/
- llm-wiki/wiki/

## Write Scope

- mine/tools/cartridge/
- acceptance/mine-v1/ONO-012.json
- acceptance/mine-v1/hardware/

## Acceptance Criteria

- Record device and cartridge model, relevant firmware and tool versions, candidate SHA-256, write or load method, date, operator and reviewer. Start the physical tests with the exact ONO-011 binary.
- Cold boot and reset, then play with the physical pad through shallow and deep sections, construction confirmation and cancellation, a surface sale, a research purchase, and a representative defence wave.
- Exercise the documented stress workload. Record scroll behaviour and the observed HUD, sprites, palettes, input and responsiveness at native display size. Exercise audio and persistence for the features that the candidate claims.
- Give distinct verdicts for device loading, cold boot, gameplay and stress workload. Attach physical evidence, identify any emulator or hardware deviations, and repeat affected tests against any replacement ROM.

## Validation Notes

Use a physical Chromatic session and the exact emulator candidate. Record the operating steps, observations, and per-check verdicts. Keep the gate pending until physical evidence and actual review exist. Record the commands, observed results, evidence paths and actual reviewer in `acceptance/mine-v1/ONO-012.json`.

## Execution Evidence

No execution evidence recorded yet.
