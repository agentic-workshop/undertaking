# Undertaking · Chromatic playtests

**[Get the illustrated cartridge 49da9ceb](../undertaking-codex/README.md)** for the current campaign, illustrated Field Codex, save compatibility results and physical test sheet.

**[Get the revised cartridge d000a433](editions/d000a433/README.md)** for the first-shift accident, mandatory advance, paged ledgers, recipe map and working sockets. The original test below retains its own ROM and checks.

## First checkpoint 0e8d9167

**[Download undertaking.gbc](cartridge/undertaking.gbc?raw=1)** · [SHA-256 checksums](cartridge/SHA256SUMS) · [No-save-RAM variant](cartridge/undertaking-volatile.gbc?raw=1) · [Controls](../../mine/campaign/README.md)

JC requested this playable checkpoint on 12 December 2026 while development continued. Build **undertaking-campaign@0e8d9167** includes ONO-057 through ONO-080 and ONO-082. The new travel and journal curtains in ONO-081 are under development separately. The original single-mine release stays at its existing path.

## Physical playtest

The primary file is a 1 MiB Game Boy Color MBC5 cartridge. It requests 8 KiB of retained RAM. Back up your current game and save before writing the test cartridge. **This image has not been tested on a physical Chromatic.** If no external storage is detected on the first save, the game can use a temporary bookmark. Do not rely on a save surviving power-off until you have checked it on your unit. The volatile variant keeps only a temporary bookmark.

1. On a new deed, use Select for 51A7. Take the first trip, read the dispatch, finance the repair and fit the new drum.
2. Press **A+B** over the same rail at both scales. Try holding the pair, lifting one finger, and zooming over an unconfirmed order. Report any single-button action, displaced reticle or tiny machinery. A deliberate dark shutter during the scale change is expected here.
3. Press B from the mine, then Select for the House. Visit the region and Saint Orra. Compare the time on a remote holding statement with the present shift. Ride home and inspect the machinery.
4. At the House, press Start and choose the save command. Note seed, cash, shift and active mine. Wait for the result. Check that Resume returns to those values. If the device can retain a save, test again after a cold start.

## What ran

The [linked image report](checkpoint/campaign.json) covers all four endings, a deterministic repeat and one ending with no save RAM. [Camera](checkpoint/camera/qualification.json), [actors](checkpoint/sprites/qualification.json), [A+B](checkpoint/chord/qualification.json), [deep mine](checkpoint/deep/pad.json) and [offline player](checkpoint/offline.json) record emulator observations. The other folders under this directory include earlier engineering tests. Match the SHA-256 in each record to its image before drawing conclusions.

Reviewed by Codex from cartridge replays. Hardware approval remains with JC. This checkpoint does not replace the public player or mark the campaign gate complete.
