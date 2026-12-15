# ONO-218 | House of Hours Codex

The contextual Codex opens the exact article from an `[i]` value. The Cabinet's Field Manual opens the alphabetical index. The index has 146 entries across 15 leaves. All 24 heirloom articles open from the relevant case or treasury record. Names and terms appear once the verdict is due.

```sh
python3 acceptance/undertaking-hours/glossary/check.py
```

The check links the House of Hours page builders on the host, including the live Patent Book, skills, heirlooms and generated case text. It checks that each public link opens a matching article, every public subject appears once, and reading leaves the House state byte-identical. It generates the production font and case tables in a temporary directory.

| Check | Result |
| --- | ---: |
| Public index entries, alphabetically ordered | 146 |
| Patent rank combinations, ranks 0 through V | 144 |
| Heirloom readings, sealed, verdict due and awarded | 72 |
| Page builds | 377 |
| Nonblank rows measured with native glyph widths | 4,009 |
| Maximum row width | 150 px |
| Maximum index option width | 88 px |

GBDK compiled the three Codex modules independently at 9,784 bytes, 15,034 bytes and 11,573 bytes. Each fits the 15,500-byte working bank limit.

This records host page and layout checks and native object compilation. Cartridge controller navigation, bookmark restoration, emulator display and physical display observations belong to the integrated ONO-219 acceptance pass.
