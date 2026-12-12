# ONO-093 Draw the linked book on the cartridge

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-codex
Lane: reader
Satisfies Gates:
Owner Surface: codex-reader
Delegation Class: worker

## Summary

Assemble the controller, type, links and plates into one banked reader shared by all entrances.

## Why This Exists

The phone and browser should display the same reference as a cartridge running without a network.

## Dependency Notes

Depends on: ONO-084, ONO-085, ONO-086, ONO-087, ONO-092

## Read Scope

- references/undertaking/codex/
- gates/UNDERTAKING-CODEX.md
- mine/

## Write Scope

- mine/campaign/codex/reader/
- mine/campaign/campaign.mk
- acceptance/undertaking-codex/reader/

## Acceptance Criteria

- Demonstrate the route from Contents to Freight to Ore route to Stalled loads and back, using the real pad. Use the same renderer for text, multi-page examples, mine sprites, portraits and the regional illustration.
- Keep the display readable while paging. Repaint changed rows for cursor movement, retain a complete previous page or a deliberate interleaf during major uploads, and use a stable first frame if optional animation will not fit.
- Document record and artwork bank placement, scratch lifetime, worst-case stack and upload time. Avoid assumptions that two empty ROM banks or spare bytes measured on an earlier link are still free.
- Only campaign targets link the new book. Keep the stock mine and first journey buildable, and keep the existing SRAM format and the volatile path intact.

## Validation Notes

On the linked ROM, measure each template change, long held scroll and a cycle between sprite and portrait leaves. Record cold versus repeated loads, LCD frames, palette and OAM peaks, bank transactions, fixed WRAM and stack margin.

## Execution Evidence

- acceptance/undertaking-codex/reader/ONO-093.json
