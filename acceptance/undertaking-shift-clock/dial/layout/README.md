# Shift dial and typography

The host audit compiled the actual Hours page builders, Codex records and LCD compositor. It reused the previous Hours traversal for four deeds, maximum balances and shift counts, the casebook, and the existing control transitions. The supplemental fixtures exercised appeals, sound and tutorial settings, saved games and every modal tutorial in automatic and review modes.

| Host measurement | Result |
| --- | ---: |
| Obtainable Hours page classes | 98 |
| Cards built | 26,558 |
| Populated row renders | 339,320 |
| Reserved header row renders | 32,506 |
| Tab strip renders | 4,307 |
| Footers tested under each selection | 49,849 |
| Footers under each selection on scrolling pages | 11,163 |
| Codex leaves, each in both disclosures | 323 |
| Modal lesson cases | 160 |
| Violations | 0 |

The audit measures rows 0–2 against the compositing edge at x=133 when a deed is active. It checks the 39-byte row capacity, the 152-pixel allowance on scrolling rows and footers, complete ware marks, selected tab brackets and the rendered scrollbar gutter. The illustrated Codex uses its own rail below the heading or specimen captions. The audit enumerates the retained constants with no Hours builder and the two Trial-only pages in its [host transcript](host.tsv).

## Native LCD replay

A pad-only PyBoy replay checked the nine dial tiles against the screen pixels and tracked the clock through Guide, Options, sound, a reviewed tutorial, the Codex, save and restore, both atlas lenses, and the field controls. On the regional chart the dial moved from x=136 to x=0 as the cartographic pointer approached the top-right station. It stayed at x=0 after switching the chart overlay. The 1× and 3× field samples checked reticle clearance, all eight gauges, Mine Command, each Mine Status tab, and the shaft panel. The 1× scene sprites drew over up to ten empty dial-margin pixels. All dial ink remained visible. [Replay trace, ROM hash and capture hashes](native.json)

| Options | Codex | Regional chart | Mine Command |
| --- | --- | --- | --- |
| ![Options page](lcd/options.png) | ![Codex contents](lcd/codex-contents.png) | ![Dial at the left of the regional chart](lcd/regional-corner.png) | ![Shift dial above Mine Command](lcd/detail-command.png) |

Run from the repository root. The native replay accepts a linked Hours ROM with its adjacent `.noi` symbol file. The host audit uses Node and a C compiler.

```sh
python3 acceptance/undertaking-shift-clock/dial/layout/audit.py
"$PYTHON" -B acceptance/undertaking-shift-clock/dial/layout/native.py \
  --rom "$HOURS_ROM" --out "$LCD_OUT"
```
