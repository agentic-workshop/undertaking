# ONO-171 House of Hours cartridge link

```sh
make -C mine campaign-hours-rom
make -C mine campaign-hours-check
make -C mine campaign-hours
```

The ROM target writes `undertaking.gbc`, `undertaking-volatile.gbc`, `undertaking.noi`, `undertaking.map` and `undertaking.ihx` to `mine/build/campaign-hours/`. The check target writes `link.json` in the same directory. The full target also packages the primary cartridge in `Undertaking.html` through the Hours player packager.

The build uses `MINE_HOURS` and `MINE_TRIAL`, a CGB-only header and 128 16 KiB ROM banks. The primary MBC5 image declares 8 KiB of battery-backed SRAM. The volatile MBC5 image declares zero SRAM. The staged link checks the primary header and bank bounds before promoting the ROM. Full verification checks both checksums, the allowed header changes, declared bank origins and cross-bank instructions in the generated SDCC assembly. The `.noi` uses the final relative Intel HEX filename for its `LOAD` directive.

Each `campaign/hours/*.c` module outside `*_test.c` receives a dedicated bank in the range 64–119. The bank assignment file changes when modules enter or leave the link. A `campaign/hours/*-assets.mk` file may define asset recipes and append generated C paths under `$(COUT)/hours/` to `C_HOURS_GENERATED_SOURCES`. It may also append generated headers and includes inside `$(COUT)` to `C_HOURS_GENERATED_HEADERS`.

## Isolated link evidence

The following checks used GBDK 4.5.0 in scratch copies of `3902f10` with the link changes applied. These measurements describe the link before integration with the other Hours feature packets. The package and integrated release have their own evidence.

| Cartridge or symbol file | SHA-256 |
| --- | --- |
| Hours primary | `731d0731d10451850f50ee375bcb45d106a8f0868619b1e5f82884f1e517e98a` |
| Hours volatile | `01db6b9fb0ee1292b4669eed468bebd8b43d006c274f3072638d4c4867bde116` |
| Hours linker symbols | `40d2d53ef73d7afb2b495826db466e6c83a3774c4330f0cfd28a9614627abf78` |
| Standard comparison | `6de07564ae20804f8bd833fcb6365c115cd89cf8a468b8da2c53501bc9b44c74` |
| Trial comparison | `4367a4aabe71d3d2dd140d6906c7fe9ee9501e10511c1135f1cc4172f8384924` |

- Both Hours images measured 2,097,152 bytes. The volatile copy changed the mapper and RAM declarations at `$0147` and `$0149` and the header checksum at `$014D`. The global checksum matched after recalculation.
- Independent scratch builds produced identical ROMs, symbols, map, Intel HEX and link report.
- The bank audit covered 105 objects and 826 cross-bank call sites. Bank 0 used 14,902 bytes, leaving 1,482 bytes. The frame controller occupied 1,489 bytes in bank 127. The fullest bank in this link was bank 39 at 16,186 bytes.
- Standard and Trial comparisons matched the original primary and volatile ROMs, symbols, map and Intel HEX byte for byte. The Trial HTML also matched.
- A generated C and header fixture and a handwritten caller linked into banks 64 and 65. Adding a third source moved the caller to bank 66. Removing it restored bank 65 and removed its symbol. A corrupt cartridge byte and a 16,385-byte bank both failed the staged audit.
- On the Hours ROM, the existing camera replay passed its 1×, 3× and mixed routes. It produced the same 124-tick simulation trace as the Trial control, with SHA-256 `03d19494bc7c68d108e3379c1a4857dbe95c1f35cc407d1c241148180847ecec`. Idle simulation p95 held at 16 LCD frames at 1× and 20 at 3×. Directional response p95 held at 4 and 3 LCD frames respectively. The A+B replay passed all 86 switches in 5,951 frames. Local calls within the banked frame controller preserved the camera round-trip check.
- The deep-mine replay passed in 37,110 LCD frames with 2,256 inputs. Breach, counterfire, impact and payday matched the Trial control at ticks 559, 562, 563 and 1,055. The Trial replay took 37,106 LCD frames.

## Integrated link and legacy controls

The fourth development cartridge [linked 157 object files](candidate04.json) with 1,565 recognised cross-bank calls. Its primary hash is `1ce416e48b4482d0da1ce2da2fc1edca7029528aebff862f7da9da6789996c79`. Fixed ROM held 15,741 bytes. Bank 39 used 16,186 of its 16,384 bytes. The no-save image differed at three allowed header addresses. Both fit the original 128-bank target. The production sheet, recovery, full-size machine and story sources were included. Refer to the final release manifest for the later link.

I traced changes in the earlier editions to shared navigation, credit terms, directory text and the field drawing and freight branches. The rebuilt v5 and v6 cartridges matched the two signed releases above byte for byte. All 38 v5 cartridge suites, 14 Trial suites and nine paired control sprite scenes passed. Each control browser file also matched its archive when packed with Node 24.22.3 and zlib 1.3.2.1-motley-285e94b. Node 25.9.0 with zlib 1.2.12 produced shorter PNG streams with the same 480 × 288 RGB data. The decoded skyline SHA-256 was `1300510a9166b7d38b0ce1ed4cc4a101f2d6b8dee8232dd021f09eee4876575e` in both.

Use `sh acceptance/undertaking-hours/link/controls.sh` with NODE set to the matching Node executable and GBDK 4.5.0 available. The final comparison includes the compressed image. A different compressor can fail the HTML check after the two ROM checks pass.
