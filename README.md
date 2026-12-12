# UNDERTAKING

**[Download the Chromatic campaign · 49da9ceb](acceptance/undertaking-codex/release/49da9ceb/undertaking.gbc?raw=1)** · [Checksums](acceptance/undertaking-codex/release/49da9ceb/SHA256SUMS) · [Controls](mine/campaign/README.md) · [Hardware checklist](acceptance/undertaking-codex/handheld/README.md)

Ten years' wages bought a mine above Saint Orra. The first lift fails before the first sale. Ride into town for credit, sign a costly agreement and bring the pit back to life. Grow a House across three mines, two transport holdings and four urban works. A rider may be carrying bad news about a pit that is still paying you.

[Watch two openings on the same deed](acceptance/undertaking-codex/release/49da9ceb/first-shift.mp4?raw=1) · [Read the illustrated Field Codex](acceptance/undertaking-codex/release/49da9ceb/checks/codex/book/public/) · [Playtest results](acceptance/undertaking-codex/README.md)

| Before the accident | On the road | In Saint Orra | In the books |
| --- | --- | --- | --- |
| ![First pit at 3×](acceptance/undertaking-codex/release/49da9ceb/checks/compare/stay/before.png) | ![Regional hex map](acceptance/undertaking-codex/release/49da9ceb/checks/sealed/region.png) | ![City wards](acceptance/undertaking-codex/release/49da9ceb/checks/sealed/town.png) | ![Loaded and empty cart](acceptance/undertaking-codex/release/49da9ceb/checks/codex/book/public/cart-1.png) |

## Play the campaign

The reviewed 1 MiB Game Boy Color image is `acceptance/undertaking-codex/release/49da9ceb/undertaking.gbc`. Back up your existing game and save before any cartridge write. Physical testing and power-off save retention are still open. The [temporary bookmark alternative](acceptance/undertaking-codex/release/49da9ceb/undertaking-volatile.gbc?raw=1) loses its bookmark at power-off.

Choose **Enter**. On **A new deed** press Select for seed 51A7 and A to sign. In the mine, move the reticle with the D-pad. A opens orders, B retraces, Select opens the Mine Office and A+B toggles 1× / 3×. Press Start for **Info / Codex**. After fitting the drum, press B from the field to open the House. Start there opens the Journal.

To play on a computer, build with `make -C mine campaign-player` and open `mine/build/campaign/Undertaking.html`. It embeds the same ROM. See the [build instructions](mine/campaign/README.md#build-and-check) and [replay checks](acceptance/undertaking-codex/README.md#reproduce-or-check-a-download).

For a local [ChatGPT Sites build](site/README.md#house-campaign-and-field-codex), run `npm ci` and `npm run build:campaign` in `site/`. It uses the reviewed cartridge from this checkout and works without a Game Boy compiler. The output goes to `site/dist/`.

## Earlier builds

[First drum and workshops · d000a433](acceptance/undertaking-campaign/editions/d000a433/README.md) · [First complete campaign · 0e8d9167](acceptance/undertaking-campaign/README.md#first-checkpoint-0e8d9167) · [First journey](mine/house/README.md)

The [standalone mine](mine/README.md) uses its own [ROM](mine/build/ono-sendai-mine.gbc?raw=1) and [qualification](acceptance/undertaking-zoom-fix/README.md). Run `python3 mine/tools/preview/serve.py` and open `http://127.0.0.1:8773/` to follow a load of ore through its freight graph. The [ChatGPT Sites build](site/README.md) defaults to this single-mine player.

[Game design](PRD.md) · [Architecture](ARCHITECTURE.md) · [Notespike backlog](FEATURE_DECOMPOSITION.md)
