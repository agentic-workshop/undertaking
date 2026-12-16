# ONO-263 Read paragraphs and follow inline definitions with the reticle

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_reader
Satisfies Gates:
Owner Surface: hours-nav-reader
Delegation Class: worker

## Summary

Wrap explanations at native widths with inline selectable information marks and nested return.

## Why This Exists

A printed term is useless if its meaning cannot be checked in place.

## Dependency Notes

Depends on: ONO-255, ONO-257

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/campaign/menu/reader*
- mine/campaign/menu/terms*
- mine/campaign/hours/glossary_print.h
- mine/campaign/hours/glossary.h
- mine/campaign/hours/glossary_index.inc

## Acceptance Criteria

- Mark recognised terms with an inline information glyph, let players move among them, open with A and restore the same word and scroll with B.
- Allow ordinary vertical reading through long passages, consecutive terms, repeated mentions and pages without links. No cost to read.

## Validation Notes

Check every generated line, target and page seam. Traverse links several levels deep in the ROM.

## Execution Evidence

- acceptance/undertaking-navigation/audit/reader/README.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
