# ONO-087 Reuse House portraits and chapter illustrations

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-codex
Lane: engraving
Satisfies Gates:
Owner Surface: codex-engraving
Delegation Class: worker

## Summary

Give the regional, political and trade chapters recognisable scenes cut from the game’s own drawings.

## Why This Exists

A station, a face or the correct workshop is often a faster clue than another block of type.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- references/undertaking/codex/
- gates/UNDERTAKING-CODEX.md
- mine/

## Write Scope

- mine/campaign/codex/engraving/
- acceptance/undertaking-codex/engraving/

## Acceptance Criteria

- Prove a short chapter banner, a portrait or officer cameo, a ward or city detail and a regional landmark. Name the source asset, palette, crop and intended topic. Use existing hand-drawn tile sources with no full-screen bitmap copies.
- Keep the subject recognisable at native size with a clean baseline for the heading and a caption when needed. Static fallback frames must carry the same information as any blink or light change.
- Illustrations may not expose a hidden Sleeper, unseen incident, private outcome or seeded map from the title. Supply a suitable neutral image for unrevealed subjects.
- Release graphical resources on exit, and account for shared palette indices, tile ownership and any OAM consumed while the cursor is visible.

## Validation Notes

Capture a sequence that alternates a portrait, an industrial banner, a neutral subject, a map excerpt and a text leaf. Compare palette shifts and tile edges against the sources, including the frame after a rapid Back.

## Execution Evidence

- acceptance/undertaking-codex/engraving/ONO-087.json
