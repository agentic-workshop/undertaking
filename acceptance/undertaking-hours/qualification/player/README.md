# House of Hours offline journey parity

This ONO-204 and ONO-205 check runs the packed player in headless Chromium using its own temporary profile. It opens `Undertaking.html` from disk with network access disabled. The ROM embedded in the file must match the supplied House of Hours cartridge byte for byte.

Use Python with Pillow and Playwright, and a local Chromium executable. Run from the repository root.

```sh
python3 -B acceptance/undertaking-hours/qualification/player/parity.py \
  --rom /path/to/undertaking.gbc \
  --chromium /path/to/chromium \
  --journeys /path/to/journeys \
  --out /path/to/scratch \
  --all-endings
```

Each immediate child of the journeys directory supplies `trace.json`, `book.sav` and the PNG for each named capture. The traces use the native `Run.stop()` format plus the ROM SHA-256 and the parent directory name, or `null` for a fresh deed. The optional `ending` field names Warden, Usurper, Ascendant or Empty Chair. Repeat `--select ROUTE` to replay specific routes. A selected route still boots from its declared parent's raw 8 KiB v7 save. Omit `--all-endings` for a partial check.

The browser sends each recorded button edge through the player’s keyboard handler. The harness fixes animation timestamps to the cartridge frame length and checks the complete 160 × 144 image in RGB555. The report counts same-frame matches and records any one-frame LCD latch offset. It preserves browser PNGs for differences outside that window.

The harness validates both journal slots and compares every signed payload and header byte. It reports full 8 KiB equality separately, since a fresh boot can start with different bytes in unused SRAM. The audio check requires a running Web Audio context and varying PCM scheduled on both channels. These are emulator LCD, journal and audio observations. Physical controls, panel and speaker require a hardware run.

## Recorded checks

Candidate 06 passed `--all-endings`. The run replayed 61,090 frames, checked 59 signed v7 slots and matched the ending screen and final ledger for Warden, Usurper, Ascendant and Empty Chair. The only SRAM differences were 6,137 unsigned bytes at the fresh deed. Chromium 151 scheduled 24,879 varying PCM buffers per channel across the run. Every boot scheduled varying stereo PCM. The player made zero external requests and raised zero page errors.

| Cartridge | Boots | Recorded pad inputs | Same-frame LCD matches | Signed bytes matched | Exact 8 KiB matches | Endings |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Candidate 06 | 30 | 3,348 | 216 | 157,095 | 29 | Warden, Usurper, Ascendant and Empty Chair |
| Candidate 02 | 5 | 1,117 | 68 | 27,090 | 4 | |
| Candidate 05 | 12 | 1,520 | 99 | 59,578 | 11 | Warden and Empty Chair |

Candidate 02 replayed the shared petition, both rival verdicts and their continuations after the pilot traces were given explicit parent and ROM metadata. Candidate 05 also replayed the opening deed, promotion, production and election, and matched both ending screens and final ledgers.

Candidate 06 ROM SHA-256 is `dce184ffada2a29cd2bea30495e0737842a6a6066fe505521f3b2684429fe80f`.
The paired player’s SHA-256 is `b49356cc1968f6dab328fa8285a95f780b0e9cac6af40eb20eb9573554d2f864`.

`parity.json` in the output directory records the ROM and HTML hashes, route verdicts, capture and journal hashes, audio counts and errors. The CLI exits nonzero on a mismatch or incomplete required ending coverage.

## Distributed cartridge 86c5c497

Chromium 151 replayed all 100 boots in the [archive](../../journeys/journals.zip). The [comparison](parity11.json) contains 25,536 button events across 402,061 LCD frames. Of the 1,017 RGB555 checks, 1,012 matched on the same frame. Three Exchange captures, the last frame before the fourth wave and the frame after a giant was repelled matched on an adjacent frame. No capture fell outside the one-frame window.

The first deed had 6,137 unused bytes with different power-on values. All 199 signed slots matched, covering 530,850 signed bytes. The other 99 whole battery images matched exactly. Every route scheduled varying audio on both channels. No page errors or external requests occurred.

The [extracted kit check](extracted11.json) repeated 16 selected boots from the ZIP. They included all four endings, the lower gallery and fourth wave, an appeal, a patrol, an office and a local sale offer. All 146 screen comparisons passed, including two adjacent frames. All 16 battery images matched.
