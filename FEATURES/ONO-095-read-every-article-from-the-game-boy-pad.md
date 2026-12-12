# ONO-095 Read every article from the Game Boy pad

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-codex
Lane: replay
Satisfies Gates:
Owner Surface: codex-replay
Delegation Class: worker

## Summary

Exercise the finished book as a player and build a reproducible native screenshot atlas.

## Why This Exists

A working index can still hide a one-way page, a damaged return or an answer that no longer matches a menu.

## Dependency Notes

Depends on: ONO-088, ONO-089, ONO-090, ONO-091, ONO-094

## Read Scope

- references/undertaking/codex/
- gates/UNDERTAKING-CODEX.md
- mine/

## Write Scope

- mine/campaign/codex/replay/
- mine/campaign/qualify.py
- mine/campaign/quality.mk
- acceptance/undertaking-codex/replay/

## Acceptance Criteria

- Visit every public section, article, page and related link on a real ROM with normal input. Obtain legitimate play states for conditional material. Match coverage against the compiler manifest and explain any conditional path not seen.
- Test long cross-link trails, repeated Select, wrap boundaries, B and Start, held A, A+B and rapid changes of illustration. Verify the result of each return and absence of an order or time change.
- Check measured text bounds, contrast, cursor visibility, accurate sprites, redaction and a full caller round trip. Include the six example layouts, fastest and slowest transitions, the longest label, old and current save cases and the volatile build.
- Save a pad trace, native PNGs, ROM and symbol digests, per-route metrics and a machine-readable index. Use an independent cold replay to confirm reproducibility.

## Validation Notes

Exercise both mine cameras and the title on two CGB cores, and reproduce a sample linked route on the exact embedded offline ROM. Report actual 160 by 144 frames separately from design studies. Include a deliberate broken link or altered sprite as a negative control.

## Execution Evidence

- acceptance/undertaking-codex/replay/ONO-095.json
