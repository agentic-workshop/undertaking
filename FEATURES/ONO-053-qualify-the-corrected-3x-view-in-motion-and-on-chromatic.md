# ONO-053 Qualify the corrected 3x view in motion and on Chromatic

Status: in_progress
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-zoom
Lane: qualification
Satisfies Gates: 
Owner Surface: zoom-verification
Delegation Class: prime

## Summary

Qualify the integrated correction against the reported defects in the exact emulator build and at native size on Player 01.

## Why This Exists

The original physical qualification packet is for the first playable. JC reported these defects on the later zoom cartridge.

## Dependency Notes

Depends on: ONO-050, ONO-051, ONO-052

## Read Scope

- acceptance/undertaking-zoom-qa/
- mine/

## Write Scope

- acceptance/undertaking-zoom-qa/retest/

## Acceptance Criteria

- Verify exact ROM and symbols, interlocking gameplay and coverage gates, one-cell and held pans, requested zoom, complete sprites, light and loaded freight, heavy drill facing and tiers, and outline legibility. Repeat representative routes on the handheld and record the observed response, artwork and controls with the device and build identity.

## Validation Notes

Archive timed emulator frames and an independent visual review. Record a fresh physical test for the corrected ROM under a separately authorized cartridge write or existing matching install.

## Execution Evidence

The emulator and browser checks passed on the exact replacement ROM. Player 01 was absent at discovery. Physical play and operator review remain open. [Qualification and device evidence](../acceptance/undertaking-zoom-fix/README.md)
