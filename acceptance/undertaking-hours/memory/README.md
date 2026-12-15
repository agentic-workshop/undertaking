# ONO-172 working memory audit

Candidate [`9487d057`](candidate-9487d057.json) passed the SDCC layout checks and the native cartridge replay in PyBoy 2.9.0. The report records the ROM, symbols and map hashes, the input timings, and both cartridge variants.

## Linked layout and native structure sizes

| WRAM bank | Contents | Range, inclusive | Result |
| --- | --- | --- | --- |
| 0 | OAM shadow and fixed data | `$C000–$CFE1` | 30 bytes free |
| 1 | Detail camera cache and 40-byte OAM role table | `$D000–$DA00` | Cache ends at `$D9D4`; roles occupy `$D9D8–$D9FF` |
| 2 and 3–5 | Live or mirrored Realm | `$D000–$D53B` | 1,340 bytes, including the 285-byte Hours record. Four bytes remain in the reservation. |
| 2 | Album, including the page and atlas controls | `$D540–$DA3F` | 1,280 bytes. The display row cache shrank from 18 rows (720 bytes) to 10 (400 bytes), reclaiming 320 bytes. |
| 3–5 | One dormant Claim per bank | `$D540–$DBF8` | 1,721 bytes each, with 23 bytes before the House. |
| 1–2 | House video | `$DA40–$DC08` | 457 bytes, with seven bytes before the House. |
| 1–7 | House and guide flag | `$DC10–$DC3C` | 44-byte House and one-byte flag within the 48-byte mirrored range. |
| 2 | Codex reader and its held-pad state | `$DC40–$DC78` | 57 bytes, with seven bytes before the stack floor. |
| 6–7 | Compact volatile checkpoint | `$D000–$DC0F` per bank | Worst-case 6,143 of 6,176 reserved bytes. Bank 6 also provides battery-load validation scratch. |
| 1–7 | Descending stack reservation | `$DC80–$DFFF` | 896 bytes from the floor to the linker’s `$E000` initial SP. |

Fixed ROM has 643 bytes free, compared with nine in the signed v6 trial. The audit verifies 12 entry points in switchable ROM, including journal save and restore in bank 121. The sizes come from a standalone SDCC compilation of [layout.c](layout.c) with the production Hours defines. The camera size comes directly from the linked ROM. The [signed v6 report](../../undertaking-trials/qa/README.md) supplies the older fixed-space and structure sizes.

## Native controller replay

| Cartridge | Frames | Transfers checked | Mirrored transfers with changed Hours bytes | Lowest frame SP | Lowest transfer-entry SP |
| --- | ---: | ---: | ---: | --- | --- |
| Battery, version 7 | 4,824 | 118 | 30 | `$DE9F`, 543 bytes above floor | `$DF7C`, 764 bytes above floor |
| Volatile checkpoint | 4,676 | 234 | 30 | `$DE9F`, 543 bytes above floor | `$DF7C`, 764 bytes above floor |

Both runs started fresh, signed deed `51A7`, acquired all three mines and saved at Red Pit on shift 14. The owner crossed the atlas to the home mine, opened the Codex, then loaded the saved Red Pit. The restored mine seed, three machinery positions and kinds, machinery health, and lift health matched the saved mine in the 1× and 3× lenses. The battery run wrote a 3,372-byte version 7 payload. The volatile run used both checkpoint banks. [Atlas](atlas-from-red-pit.png) · [Codex](codex-away-from-red-pit.png) · [Restored 1×](restored-overview.png) · [Restored 3×](restored-detail.png)

Instruction hooks observed the native transfer leaf on entry and at its return. Every switch copied the full House range and live stack, preserved the destination’s working and reader ranges, and copied or preserved all 1,344 bytes of the account reservation as requested. Transfers took both mirroring directions between the book and each of the three pits. The hooks only observed game state. Pad presses drove all gameplay.

Stack measurements cover frame samples after the initial title wait and transfer entry and return. Shorter peaks elsewhere can fall between samples. Physical cartridge and browser runs are outside this evidence.

## Reproduce

From the repository root with the Hours build linked, set `lcc` to your GBDK compiler executable and use Python with PyBoy 2.9.0. Supply any frozen build with its adjacent `.noi`, `.map`, and `undertaking-volatile.gbc` to audit that exact pair.

```sh
lcc=/path/to/gbdk/bin/lcc
out=$(mktemp -d)
python3 -B acceptance/undertaking-hours/memory/audit.py \
  --rom mine/build/campaign-hours/undertaking.gbc --lcc "$lcc" --out "$out"
```

The command writes `audit.json` and route screenshots to the output directory.
