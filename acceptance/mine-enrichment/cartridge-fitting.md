# Cartridge fitting for ONO-032

The archived Mine Panels cartridge occupies 31,200 of its 32,768 bytes. With GBDK 4.5.0 and SDCC 4.5.1, `--opt-code-size` recovered 31 bytes. Adding `--max-allocs-per-node 100000` recovered 1,062 bytes in total. The same settings put the early integrated enrichment snapshot at 35,627 bytes after unused glyph and palette data were removed. Its final section ended at `0x8B2B`, 2,859 bytes past the 32 KiB limit. GBDK rejected that link.

The enrichment build uses a 65,536-byte CGB-only MBC5 image with no external RAM. The header bytes at `0x147–0x149` are `19 01 00`. The Codex Cartridge has 4 MB of reprogrammable storage. The prototype tests below ran in emulators. [Codex Cartridge specifications](https://openai.com/supply/product/modretro-codex-cartridge/) · [GBDK ROM banking](https://gbdk.org/docs/api/docs_rombanking_mbcs.html)

| ROM bank | Runtime and data | Final bytes used | Free bytes |
| --- | --- | ---: | ---: |
| 0 | Entry point, game loop, interrupt handlers, SDK routines, world and shared simulation | 11,668 | 4,716 |
| 1 | Renderer, HUD and their tile, font and palette data | 12,433 | 3,951 |
| 2 | Player input and menu text | 9,564 | 6,820 |
| 3 | Combat, freight, research and settlement | 14,117 | 2,267 |

The final ROM `bfeb1caedf37601e3855d4db62092af8ff1e78289eb5defa3eab485c84f8d308` and its NOI `ab89d7207ae95e1cd2b23456c6bb8ba019ec1527c2086842ba9c6582a9b87073` reproduced byte for byte in an empty build directory. The build includes settlement rendering and the sky motifs and leaves 288 fixed WRAM bytes free.

Both art generators passed. The three settlement stages use 136, 133 and 139 patterns. In VRAM bank 0, the base terrain and UI tiles use IDs 0–102, the 13 extra settlement patterns use 103–115, and the sun and moon patterns use 128–131. The unsigned sprite patterns use 55 slots in the separate address range starting at `0x8000`. In VRAM bank 1, settlement patterns use IDs 8–15, 106–127 and 160–255. The remaining IDs contain the panel frame (0–6), Foxfire (7), panel text (16–105), HUD text (128–156) and lift cable (157–159).

The GBDK banked-call trampoline restores the caller's bank. The VBlank handler and its callees use the fixed bank. Rendering reads its tile and font data with normal pointers in bank 1. Settlement reads its own art in bank 3 and passes it to fixed-bank HAL while bank 3 is selected. Menu rows return a WRAM buffer to the renderer. The link check reads SDCC object symbols and rejects an external reference to a different switchable bank unless it has a matching banked-call symbol. Pointers exchanged at runtime between switchable banks must refer to WRAM or to fixed ROM.

The [Makefile](../../mine/Makefile) stages each link before replacing the four cartridge artifacts. Its [qualifier](../../mine/tools/replay/qualify_rom.py) checks the header, both checksums, linker section bounds, required bank placement, and fixed WRAM and stack origins. A deliberate bank-0 overflow passed GBDK with warnings and failed the project gate. The prior ROM, IHX, MAP and NOI hashes were unchanged. A deliberate direct read of bank-1 art from bank 0 also failed the gate. The full qualifier rebuilds in an empty directory and compares both ROM and NOI bytes.

Before integrating gameplay changes, the banked Mine Panels prototype `71ebaa1f95afbcc63bafeddbb4658136127b33d27d63bd679df16db632daa20c` passed all 17 historical PyBoy qualification checks. Read-only call probes observed bank 1 in rendering, bank 2 in menus and bank 3 in freight and threat steps. All 2,267 sampled calls to the fixed-bank frame wait saw the boot-selected bank 1 restored. Under the simultaneous 24-machine, three-hostile workload, the p95 tick interval was 18 LCD frames, the slowest measured cursor response was five frames, and the sampled stack retained 3,978 bytes of margin. Video writes sampled by the stress harness avoided LCD mode 3. The Binjgb live and stepped replays both posted the first six-ore sale for $30 on tick 109 with zero emulator memory writes. A clean GBDK `-debug` build produced a CDB and source-rich NOI with identical ROM bytes.

In the final build, a PyBoy pad replay scrolled from the surface to camera row 23 and back. The fixed-bank palette routine read the surface palette with bank 3 selected and the restored underground palette with bank 1 selected. Settlement ran in bank 3, and the frame wait observed bank 1 restored.

The previous cartridge is recoverable with `git show af2912f3931a821c7ce82aa651e1c552c748591e:mine/build/ono-sendai-mine.gbc`. Its SHA-256 is `91df14a710e3402166a6c1f2d53c3c3174285416d205f0b9000bdd284b1cd301`. The independently built unbanked baseline reproduced that digest. [Mine Panels identity](../mine-panels/integration/rom-identity.json)
