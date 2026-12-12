# The first drum · 12 December 2026

**[Download undertaking.gbc](undertaking.gbc?raw=1)** · [Checksums](SHA256SUMS) · [Temporary-save cartridge](undertaking-volatile.gbc?raw=1) · [Controls](../../../../mine/campaign/README.md)

Playtest `undertaking-campaign@d000a433` contains ONO-057 through ONO-082 and ONO-098 through ONO-106. The implementation is at `0733898`. This build adds the first drum, new credit rules, travel curtains, revised books and working machinery to the [earlier test](../../cartridge/). The linked illustrated Codex has a separate gate. No site was changed.

## On a Chromatic

Back up the existing ROM and save first. Use **undertaking.gbc** for MBC5 with 8 KiB of battery-backed RAM. It is 1 MiB. A missing or unwritable save area can limit play to a temporary bookmark. If your cartridge has no retained RAM, the volatile alternative uses a temporary bookmark only. The emulator checks below cannot confirm retention on your cartridge.

- Start a fresh deed to see the accident. Old saves keep their progress. Stay with the first pit for a few beats. On a second deed ride to town immediately. The drum bursts at mine tick 32, around eight seconds of ordinary work. In town, the dispatch has to catch up with you. A dialogue freezes the clock.
- Try spending some of the starting surplus before the accident. Compare the invoice, sign an advance and fit the replacement. The quote survives the trip. Waiting should never spend the money reserved for that job.
- From the House, press Start for the Journal. Read **Terms and goods**, then **Recipe map**. Left and Right turn leaves. Up and Down choose. B returns to the previous line. The machine drawing uses all four directions. Make a hand batch in a ward, then visit Machine sockets and inspect a fitting.
- Try A+B with a mine order on the screen. Look at the loaded cart at both scales. Return from a deep gallery to daylight. Check that the original command, focus, scale and lamps make sense on return.
- Save with Start at the House. Record the shift, whereabouts and cash. If the game confirms a signed save, check Resume after a cold start. Report the cartridge, firmware and actual result separately.

## Emulator review

Codex checked the [linked build](checks/qualification.json) with GBDK 4.5.0, PyBoy 2.9.0, SameBoy 1.0.5 CGB-E and Chromium. The [Open ModRetro boot and recovery procedure](../../hardware/README.md) is an emulator test. No physical verdict has been recorded.

| Check | Result |
| --- | --- |
| [Opening model](checks/model/opening.json) and [four controller histories](checks/mishap/mishap.json) | All 65,536 seeds, 524,288 opening trials, no unfunded reopening. An extra 320 delayed fittings waited 4,096 ticks on each side of signature. |
| [Ledgers](checks/pages/pages.json), [machinery](checks/foundry/graphics.json) and [all eight fittings](checks/workshop/workshop.json) | The reader returns to its calling line. Hand production, a standing order, blocked quotes, a reload and an ending with all fittings installed were exercised. |
| [Careers](checks/campaign.json) and [offline player](checks/offline.json) | All four endings, a repeat and a temporary-save ending. Of 136 browser images, 134 matched the exact frame. One matched an adjacent frame and one matched the field animation. |
| [Mine replay](checks/deep/reproduction.json), [A+B](checks/chord/qualification.json) and [second core](checks/hardware/secondcore/report.json) | 2,208 inputs reproduced 31 native views. Both cores placed 75 orders. All five named simulation snapshots were equal. The synchronized and held LCDs matched. The first overview and a transition differed by 16 and 39 field pixels respectively. All gauges matched. |
| [Startup](checks/hardware/boot.json), [battery](checks/hardware/sameboy.json) and [fault injection](checks/hardware/recovery/recovery.json) | Both headers booted. The signed and temporary paths and recovery after a rejected write were exercised. |
| [Forward](checks/transfer/forward/cross-save.json), [reverse](checks/transfer/back/cross-save.json) and [browser transfer](checks/transfer/browser/browser.json) | The first checkpoint and this cartridge exchanged version 4 saves in both directions. The complete three-mine record survived. Browser checks compared 18 complete files and 19 native LCDs. |

For a clean replay use `make -C mine -j4 campaign-qualify` with the [campaign prerequisites](../../../../mine/campaign/README.md). The files under checks are reports, controller histories and selected native captures. Regenerate the full gallery with that command. A separate fresh build produced identical primary and volatile ROMs, symbols and offline player.
