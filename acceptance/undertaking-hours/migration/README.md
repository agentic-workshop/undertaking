# ONO-226 · Journal migration

Candidate 02, House of Hours v7. The audit checked the packed offline player's embedded ROM against the linked battery cartridge byte for byte. It verified the paired no-SRAM image differs only in cartridge header bytes. The [joined results](candidate02.json) record both ROM digests and the HTML digest. The [original Chromium report](candidate02/browser.json) identifies the same battery ROM.

## Cold loads and committed copies

| Source fixture | Signed input slots | Cold-loaded shift | First v7 write |
| --- | ---: | ---: | --- |
| [v4 illustrated Codex deed](../player/source-v4.sav) | 1 | 10 | Slot 2, sequence 2 |
| [v5 Saint Orra deed](../../undertaking-trials/journeys/exchange/source-v5.sav) | 2 | 22 | Slot 1, sequence 3 |
| [v6 Balance Trials deed](../../undertaking-trials/journeys/exchange/all-v6.sav) | 2 | 22 | Slot 1, sequence 5 |
| Synthetic v7 maximum House | 1 | 0 | Slot 2 |

The offline player opened the three older versions as copies. Each explicit in-game save produced the same signed record as an independent PyBoy replay on the same ROM. The first v7 write used the alternate slot and retained all 4,096 bytes of the loaded legacy slot. The v5 and v6 inputs already had both slots filled. The current [v6-to-v7 export](candidate02/current.sav) cold-resumed after closing and reopening Chromium. Reopening the [previous v5-to-v7 export](candidate02/previous.sav) made that copy available for play and export. The active and backup browser storage entries changed only when a new v7 record was signed. Chromium preserved the three earlier edition keys byte for byte.

Separate PyBoy imports covered a shift-24 v4 and v5 deed, the completed East warrant at v6 shift 31, and paid Chapel history at v6 shift 147. Each committed a v7 copy and cold-resumed it. Ownership, cash, stocks, and officer records survive migration. Older East permits expire, eligible Chapel visits carry over, and existing mine patents join the new House register.

## Rejection and recovery

- Chromium refused short, blank and corrupt-only journal files. Cancelling an import also preserved the active and previous browser saves. A torn newer slot fell back to the surviving older slot, with matching LCD frames in the player and PyBoy.
- On the same ROM, a v7 record with a valid checksum and an invalid quarter value claimed shift 23. Native cold load recovered the older shift 22 and left the image byte-identical. With the older seal removed, the same malformed record led to the first-deed screen.
- The packed model exercised 4,072 interrupted write prefixes, sequence rollover and overflow. The 4,061-byte v7 stress record held three mines, 72 machines, 12 signed officer seats, mine mandates and case outcomes. A second v7 signature and cold load preserved the roster and the identity in an archived Chronicle entry.
- The no-SRAM cartridge restored all 6,143 bookmark bytes across two WRAM banks. Its unused checkpoint bytes stayed intact. A power cycle cleared the bookmark.

## Player access

The local Chromium run produced no page errors or external requests. Twenty LCD captures matched the native reference. Keyboard and touch input worked in the tested routes, and the player fit at integer scale across seven desktop, portrait and landscape viewports, including 320×568 and 568×320. The [narrow player](candidate02/narrow.png) and [Guide & journal](candidate02/guide.png) show the touch controls, labelled file actions, visible focus and save instructions. Transfer messages use a text status region. In-game text is rendered on the LCD canvas. Screen-reader operation and physical handheld behavior remain unverified by this audit.

Use the Guide & journal export to move a deed between the browser and cartridge or between browser profiles. That file also retains the legacy fallback record when one survives. With no SRAM, the cartridge's bookmark lasts for the powered session.

## Reproduce

Run from the matching source checkout with the candidate ROM, its sibling `.noi`, the paired no-SRAM ROM and generated build headers. Pass the `browser.json` from a completed [offline-player run](../player/README.md). Keep its HTML, captures and exports alongside it. The audit consumes these artifacts, regenerates the model fixtures and drives the native routes through PyBoy.

```sh
"${REPLAY_PYTHON:-python3}" -B acceptance/undertaking-hours/migration/review.py \
  --browser "$browser_run/browser.json" \
  --rom mine/build/campaign-hours/undertaking.gbc \
  --out "$browser_run/migration.json"
```

Pass `--volatile` for a paired image with another path and `--build-dir` when generated headers live outside the default build directory. A different cartridge digest fails the join before replay.
