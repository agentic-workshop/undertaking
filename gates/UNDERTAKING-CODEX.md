# UNDERTAKING-CODEX

**Passed in emulation on 12 December 2026.** Codex reviewed [undertaking-codex@49da9ceb](../acceptance/undertaking-codex/README.md) from source `5cbb9a83f85abc8cd816f159ba1d3533cb4f0048`. [Verdict and scope](../acceptance/undertaking-codex/integration/ONO-096.json) · [Qualified files](../acceptance/undertaking-codex/release/49da9ceb/SHA256SUMS) · [Pending physical test](../acceptance/undertaking-codex/handheld/README.md)

| Product | SHA-256 |
| --- | --- |
| Primary | `49da9cebf56148f08021d66d664a70c1d693a9517d03378ffeb1295ab7a0df7a` |
| Volatile | `deb5a7cd4424524fe8dc8ead81134ea479f007ba117ae794865c9a1a24a06ba1` |
| Symbols | `0fb714816337a02bf4de768debc59048074d5575243749854c269d6130203e0c` |
| Player | `47000a20d266482bd3408e181fe34d7d3488cbca29da4840979604435a8fc270` |

The [native replay](../acceptance/undertaking-codex/release/49da9ceb/checks/codex/book/coverage.json) followed 814 choices across all 251 public screens. It exercised six alternate passages on current and older saves. Six cold replays reproduced 314 captures. The [caller checks](../acceptance/undertaking-codex/release/49da9ceb/checks/codex/qualification.json) include an early Back press during the shutter. The [campaign tests](../acceptance/undertaking-codex/release/49da9ceb/checks/qualification.json) cover the first drum through all four endings.

On PyBoy the illustrated contents appeared in 23 LCD frames versus 7 for the older guide. Returning to a paused pit took 29 frames at 1× and 42 at 3×, versus 10 and 35 previously. SameBoy reported one frame less on each return. See [current](../acceptance/undertaking-codex/release/49da9ceb/checks/cores/reader.json) and [prior](../acceptance/undertaking-codex/release/49da9ceb/checks/cores/prior.json). The deliberate interleaf protects partial updates. Native paired reader images agreed exactly. Two unsynchronized field captures on the long mine run differed in 16 and 39 moving pixels. Of 136 browser campaign comparisons two needed an adjacent frame or matching animation phase. The [release notes](../acceptance/undertaking-codex/README.md#what-was-checked) identify those cases. Hardware legibility, button feel and save retention await ONO-097. The existing Site and past checkpoints were left in place.

## Reviewed scope

[ONO-096](../FEATURES/ONO-096-qualify-and-package-the-illustrated-codex.md) reviews a linked cartridge with ONO-083 through ONO-095. [Reader brief](../references/undertaking/codex/README.md) · [Work breakdown](../FEATURE_DECOMPOSITION.md#illustrated-field-codex)

## Find an answer and get back

- Enter from Read Codex at the title, Info / Codex on mine pause, and the House journal. Use one catalogue and set of layouts. The title must work without a House, a seed, external RAM or a connection.
- Find a stalled load by symptom and the lift by name. Follow a link through at least two entries. Reverse to the original row and page. Follow a circular trail beyond the history capacity. Demonstrate the direct ways home and out, a single-page topic, an unbreakable long word and a list longer than the screen.
- Exercise every topic, leaf, index alias and related edge. Reconcile reachable links with the manifest. Show tests that reject an orphan, a missing glyph, a clipped label, an absent art key and a spoiler leak.
- Demonstrate that every subject in the old mine reader and the campaign help pages still has an answer. Check costs, controls, recipes, deductions and report delays against the candidate’s menus and rules. Do not reveal private reports or the identity of the Sleeper through a link, portrait, index label or page counter.

## Read on the actual display grid

- Supply unscaled 160 × 144 emulator captures of every template including the six [design examples](../references/undertaking/codex/proof.png). The examples are design studies only. Inspect the small and detailed cargo silhouettes, both warnings, sign of focus, hierarchy, glyph edges, contrast and page-turn hints.
- Count the full display including focus and ornaments. Enforce at most 40 objects and 10 per scanline, eight palettes per plane and four colours per tile. Record VRAM allocation, fixed WRAM, stack headroom, ROM bank use and total size within four MiB.
- Count real LCD frames from contact to feedback, settled leaf and first complete return at both scales. Compare with the prior reader on the same core. Long transfers may show a deliberate interleaf. A blank, mixed page or stale portrait is a defect. Check rapid Back during loading and repeated paging with sound on and muted.

## Leave play untouched

- Verify semantic state before and after reading. Include a paid but unsigned order in another pit, loaded freight, a live deadline, the city grid, regional focus, a journey quote and unread news. No reader action moves a piece, spends money, advances the clock, delivers mail, saves, changes scale or consumes the pending action.
- Compare the selected row, reticle, scroll, HUD, lighting, lettering, palette and sprite arrangement on the first complete return. Reconfirm that the title is quiet and the caller’s sound state returns. Resume a real version 4 journal and check a temporary bookmark.
- Check both cartridge headers, checksums, bank switching, independent clean builds, embedded-ROM equality, a second CGB core and an offline browser route using keyboard, touch and gamepad input. Re-run the campaign from the first deed through its ending cases. Retain the published checkpoints.

## Evidence

Keep the ROM and symbol hashes, replay inputs, coverage map, native gallery, timing, limits, exceptions and reviewer under `acceptance/undertaking-codex/`. Record the emulator verdict separately from [ONO-097](../FEATURES/ONO-097-read-the-codex-on-a-physical-chromatic.md). That later packet needs an identified device and observations by the person actually reading it.
