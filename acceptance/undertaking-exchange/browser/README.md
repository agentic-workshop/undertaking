# ONO-122 · Exchange on the offline player

With the campaign build tools installed, run from the repository root.

```sh
make -C mine campaign-player
python3 -B acceptance/undertaking-exchange/browser/replay.py --out /tmp/exchange-browser
```

Use Python with Playwright and Pillow, and Chromium on the path or supplied with `--chromium`. The native recorder needs PyBoy 2.9.0 and Pillow. If they are in a separate environment, set `REPLAY_PYTHON` or pass `--pyboy /path/to/python`.

The default build is `mine/build/campaign/`. Use `--build /path/to/build` to check another matching set of `Undertaking.html`, `undertaking.gbc` and `undertaking.noi`. Keep a matching local campaign build for the shared playtest helpers. Use a fresh output directory for each build.

## What the replay covers

The recorder opens the [signed Reach journal](../../undertaking-reach/release/69e50c3b/checks/economy/deed.sav) for deed `51A7`, shift 64. It uses the [native order tests](../counter/orders.py) to record real controller input and 160 × 144 screenshots. The browser verifies that the cartridge embedded in the HTML matches the ROM byte for byte. It runs that HTML with networking disabled and a disposable origin for browser storage. The test imports a copy through the file picker.

- **Surplus and cold reopen.** Sell 23 Cinder, 16 Salt and 11 Ichor. Compare the stock, cash, ledger, prices, shift and random generator state to the [previous single-unit sales](../../undertaking-reach/release/69e50c3b/checks/economy/sales.json). Cash rises from $116 to $439. The player must leave 5, 4 and 1 units respectively. Save in the game, then compare all 8,192 exported bytes against PyBoy before and after reopening the player.
- **Quantity and purchase.** Quote the maximum, cancel, adjust by one and ten, sign and try pressing through a receipt. Buy until the Exchange runs out of stock, then until the House runs short of cash.
- **Holds and repeated orders.** Hold A for 120 frames. In separate trials, sell the last Ichor or buy the last Cinder and press A six more times. Each refusal must remain on the same counter without spending another dollar or shift.

The browser presses and releases keyboard keys on the native schedule. It checks that the controls light up, including the extra presses. To avoid sampling the harbor lights while they change, the recorder reads Exchange pages midway through their eight-poll animation cycle. The browser follows those same idle frames. Every captured LCD must match all 160 × 144 pixels in RGB555 at its recorded frame.

## Evidence

`browser.json` records file hashes, the PyBoy and Chromium versions, results by route and total counts. `pad.json` retains the controller schedule, native PNG hashes and RGB555 hashes. A pad entry gives the frame and button, followed by the hold duration when it differs from four frames. The native images are under the route names. On a mismatch the test also writes the browser image beside its native counterpart and fails. The test never writes to the original journal or the Sites worker.

## Optional local worker check

Once the Site build pins the same ROM and HTML, start the [campaign worker](../../../site/README.md#house-campaign-and-field-codex). From a second terminal in the repository root, give the local URL printed by Wrangler and the original output folder to the worker test.

```sh
python3 -B acceptance/undertaking-exchange/browser/worker.py \
  --url http://127.0.0.1:8787/ \
  --consumer /tmp/exchange-browser \
  --out /tmp/exchange-worker
```

The test accepts only loopback URLs. It checks the worker’s redirect chain and response bytes, then replays the same keys in a 390 × 844 viewport. It compares the full LCDs, both exports and the cold resume with the verified offline run. It writes `worker.json` and makes no changes to the hosted Site or its audience.
