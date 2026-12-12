# ONO-107 · House campaign on the local Sites worker

The [campaign build](../../../site/README.md#house-campaign-and-field-codex) serves the [49da9ceb cartridge](../../undertaking-codex/README.md) through its existing Binjgb player. The [build decision](../../../ARCHITECTURE.md#staging-the-campaign-for-sites) keeps publication from main and the single-mine default separate. These tests used a local production worker. They changed no hosted Site, audience or cartridge.

[Open the Field Codex screenshot](results/codex.png) · [See the shift 10 export](results/export.png) · [View browser results](results/browser.json)

## What passed

- **Player identity.** Node 22.13.0 and 24.22.3 produced the reviewed ROM and offline HTML byte for byte. The [staging checks](staging.json) also cover the ordinary single-mine player. A changed cartridge, a changed player template and an attempt to override the campaign ROM each failed before replacement of the last good stage.
- **Routing.** With tracking of main enabled in the parent shell, the campaign worker still redirected locally from `/` to `/play.html` and then to `/play`. Chromium received the exact offline page. All four visits returned the icon and issued no third-party requests. No console or page errors were recorded.
- **Reading.** The same 21 button presses produced 11 matching full 160 × 144 LCD frames in Chromium and the native replay, with no frame offset. The reader returned to the title without starting a save.
- **Journal.** On deed 51A7, Chromium exported shift 9 and imported it into a fresh browser profile. The next shift filled the second slot while preserving the first. Reopening the page recovered shift 10. PyBoy 2.9.0 read the browser's shift 9 file and made the same moves. Its shift 10 export matched all 8,192 bytes of the browser export. Both resumed screens matched at Game Boy colour precision.
- **Fresh RAM.** Independent clean starts also agreed on every byte written by [the journal](../../../mine/campaign/journal.c). One slot writes 2,267 bytes of payload and 13 bytes of header. The comparisons covered 2,280 bytes at shift 9 and 4,560 bytes at shift 10. Unwritten RAM can differ between emulators, so the whole-file comparison uses a shared starting save.

The [archive record](archive.json) describes the tested ZIP with the entire `dist/` directory, including the hidden `.openai/hosting.json` manifest. The worker needs no database or bucket. Rebuilds may change bundle identifiers. The packager checks both the cartridge and the complete player against [the playtest kit](../../undertaking-codex/release/49da9ceb/checks/kit.json).

## Reproduce

Use two full checkouts with the same revision. In each `site/` directory run `npm ci`. Run `npm run build` in the stock checkout. In the campaign checkout run the following from `site/`.

```sh
VITE_UNDERTAKING_TRACK_MAIN=1 npm run build:campaign
npm start -- --local --ip 127.0.0.1 --port 18808
```

From another terminal at the campaign repository root, supply the path to the stock checkout. The [staging test](staging.py) uses Python 3 and Node. The [browser test](browser.py) needs Python with Playwright and Pillow, plus Chromium. Set `REPLAY_PYTHON` to a Python executable with PyBoy 2.9.0 and Pillow to run [the independent comparison](native.py). Omitting the `--pyboy` option still verifies the browser saves against the recorded offline run.

```sh
python3 -B acceptance/undertaking-campaign/site/staging.py \
  --campaign site --stock /path/to/stock/site
python3 -B acceptance/undertaking-campaign/site/browser.py \
  --url http://127.0.0.1:18808/ --pyboy "$REPLAY_PYTHON" \
  --out /tmp/undertaking-worker-proof
```

The test accepts only loopback origins and uses disposable profiles. It writes screenshots and a report. Save files stay in memory. Stop the local worker after the run. The [physical checklist](../../undertaking-codex/handheld/README.md) covers cartridge testing separately.
