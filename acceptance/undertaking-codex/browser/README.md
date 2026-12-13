# Field Codex in the browser

The [player replay](replay.py) drives the packed cartridge. The [gallery](gallery.mjs) is a separate, read-only collection of the public title screenshots. It contains neither an emulator nor a save file. Both use the [native replay](../replay/README.md) from the same cartridge.

## Make the gallery

From the repository root, set `book` to the native replay output and `build` to the packed campaign. Use Node with built-in `parseArgs`. Run the checks with Python, Playwright and Chromium.

```sh
book=/tmp/book-proof
build=mine/build/campaign
checks=acceptance/undertaking-codex/browser
node "$checks/gallery.mjs" --manifest "$build/codex.json" \
  --public "$book/public" --out "$book/Field-Codex.html"
python3 -B "$checks/gallery_test.py" --manifest "$build/codex.json" \
  --public "$book/public" --gallery "$book/Field-Codex.html" --out "$book/gallery"
```

Open `Field-Codex.html` offline. Use Subjects to browse, or press **/** and try **Empty truck**, **No dividend**, **Resume tips**, **Buy a block** or **Plot a line**. Left and Right turn leaves. Up and Down choose links, Enter follows a link, B retraces a step and C returns to Contents. Press Z to toggle native size. Save PNG downloads the original 160 × 144 file. The number in the top bar counts the whole book. The numbered tabs beside each title count only that entry.

The packer reads each canonical public leaf once. It checks the capture index, recorded SHA-256 and PNG dimensions. When available, it also checks the linked coverage and replay reports. It omits alternate disclosure text, journal captures, animation repeats and extra stress frames. The test visits every leaf, verifies the PNG bytes and each labelled destination, checks every alphabetical lookup and exercises keyboard, touch, download and history. It writes `gallery.json` and desktop and phone screenshots.

## Replay the actual cartridge

Use the sealed campaign trace and the short title trace. This check also needs Pillow.

```sh
python3 -B "$checks/replay.py" --build "$build" \
  --smoke "$book/smoke/pad.json" --sealed "$build/playtest/sealed/run.json" \
  --out "$book/browser"
```

The test verifies the embedded ROM byte for byte, then drives keyboard, touch, a simulated standard D-pad and a simulated left stick through the title route. It compares full 160 × 144 images at five bits per colour channel and records any adjacent LCD latch. The in-game route checks pause, zoom, the House Journal and return focus. It samples one cycle of idle Journal artwork before opening the reader so the returned screen must match an observed frame. Results are in `browser.json`.

Both checks supply the standalone HTML to a fresh, offline Chromium origin in memory. They require no server or network. This does not test a physical gamepad, a handheld or the host’s local-file policy.

## Carry a save into the Reach

Run `make -C mine campaign-qualify` to generate the native lending tapes and invoke the [campaign player test](../../../mine/campaign/player_test.py) with `--all-endings`. It imports a real version 4 Codex journal, resumes the House and signs a new shift. It compares all 8 KiB with the native cartridge's version 5 result. Keep the original file if you intend to reopen the House on the previous cartridge.

## Historical version 4 exchange

The following test covers the two version 4 players. Run it from the illustrated Codex release checkout. Use the packed previous player from the d000a433 kit. To reconstruct that exact HTML without recompiling its ROM, run the following in a clone with the previous playtest in its history.

```sh
old=$(mktemp -d)
git archive 345069dadb06ff06d212697eade6d1e2c7427781 \
  mine/campaign mine/house/pack.mjs SignalLostResearchStation/build/web/js | tar -xf - -C "$old"
mkdir -p "$old/mine/build/campaign"
cp acceptance/undertaking-campaign/editions/d000a433/undertaking.gbc "$old/mine/build/campaign/"
(cd "$old/mine" && node house/pack.mjs --campaign)
python3 -B acceptance/undertaking-codex/browser/exchange.py \
  --prior "$old/mine/build/campaign/Undertaking.html" --pyboy "$REPLAY_PYTHON" --out "$old/exchange"
```

[The exchange test](exchange.py) checks both embedded games, imports a signed shift 9, saves at shift 10, opens the download in the illustrated player, saves at shift 11 and returns to the previous player for shift 12. Each transfer uses a fresh offline browser context. Independent PyBoy controls compare each full 8 KiB file and 14 native views. The [record](../release/49da9ceb/checks/transfer/d000a433/browser/exchange.json) includes the two HTML digests. No player save is distributed.
