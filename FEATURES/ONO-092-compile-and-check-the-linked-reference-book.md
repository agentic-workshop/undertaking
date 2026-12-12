# ONO-092 Compile and check the linked reference book

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-codex
Lane: compiler
Satisfies Gates:
Owner Surface: codex-compiler
Delegation Class: worker

## Summary

Turn authored records into deterministic, bankable Game Boy data. Reject an unsafe or incomplete book at build time.

## Why This Exists

The current page number is a single digit. A large illustrated reference needs reliable links, measured lettering and a predictable cartridge cost.

## Dependency Notes

Depends on: ONO-083, ONO-085

## Read Scope

- references/undertaking/codex/
- gates/UNDERTAKING-CODEX.md
- mine/

## Write Scope

- mine/campaign/codex/compiler/
- acceptance/undertaking-codex/compiler/

## Acceptance Criteria

- Generate ordered identifiers, sections, A to Z ranges, aliases, page spans, artwork references and related edges. Support more than nine leaves. Look up a topic without loading the entire catalogue into working memory.
- Fail on duplicate or missing IDs, invalid links, accidental orphans, unsupported characters, line or tile overflow, unlabelled sprites, an invalid illustration, or an unsafe reference to hidden material. Permit legitimate cross-link cycles.
- Produce an inventory for every article, including source, exits, public visibility and bytes per bank. Tie generated outputs to the sources. Report changed or unreferenced art.
- Check all layouts with the exact cartridge glyph advances, captions, footer, focus indicator, pagination, and the longest permitted example values. No silent truncation.

## Validation Notes

Build twice from empty output directories and compare data and manifest hashes. Include a failing fixture for each rejection, a legal cycle, two aliases and an article spanning several pages.

## Execution Evidence

- acceptance/undertaking-codex/compiler/ONO-092.json
