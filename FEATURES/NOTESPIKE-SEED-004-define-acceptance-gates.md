# NOTESPIKE-SEED-004 Define acceptance gates

Status: planned
Priority: P1
Program: project-ono-sendai
Pillar: framework-stewardship
Lane: self-healing
Satisfies Gates: 
Owner Surface: framework
Delegation Class: prime

## Summary

Create the first gate definitions that describe what evidence completed work must provide.

## Why This Exists

Notespike treats completion as evidence-backed state, so gates should be visible before work is marked done.

## Dependency Notes

Depends on: NOTESPIKE-SEED-003

## Read Scope

- PRD.md
- FEATURES/

## Write Scope

- gates/

## Acceptance Criteria

- The gates directory contains at least one reviewed gate contract or gate map.
- Feature packets or registry entries name satisfies_gates values only when a feature actually claims a gate.
- notespike framework evaluate reports gates_present as passing or tracked.

## Validation Notes

Run notespike framework evaluate <root>; use notespike gates list <root> to inspect registry claims separately.

## Execution Evidence

No execution evidence recorded yet.
