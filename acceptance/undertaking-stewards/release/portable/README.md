# Undertaking Build 002 developer tests

Extract this ZIP and work inside the `Undertaking-Developer-Tests` folder. It contains the linked cartridge and symbols, the test scripts, the source declarations they read, and public practice journals. A repository checkout, Game Boy compiler and build are unnecessary.

## Requirements

Use macOS or Linux with Python 3.10 or later, PyBoy and Pillow. The check used Python 3.13, PyBoy 2.9.0 and Pillow 13.0.0. Keep Python assertions enabled. The optional browser checks also need Node.js and Playwright with Chromium. Use an existing environment with those dependencies. The tests run offline.

To check the extracted files on macOS or Linux, run `shasum -a 256 -c SHA256SUMS`.

## Run the full journey group

From the extracted folder, use a new output directory for each run. These commands use `results`.

```sh
python3 -B run.py --out results
```

The verifier plays all 19 goals and checks deliberate failures. It also runs the itinerary, ledger and menu-model unit suites, independent controller routes, and the steward, patrol and family repayment replays. The four family trials cover simultaneous and staggered payments, paid work, a loss and a return through Holdings. Two comparisons in the book show how to fund a patrol before buying a vault and how to isolate the profit on a family loan by cancelling it in a second run. It writes the goal and input records to `results/journeys`, logs to `results/logs`, and conformance results and the offline book to `results/flow-proof`. Open `results/flow-proof/Player-Journeys.html` in a browser to read the results and find the corresponding practice cases. Open the included `mine/build/campaign-hours/Undertaking.html` to play.

The browser replay compares the 19 goals and the five additional Safer mining and loan routes with the matching native screens. To check the offline player and book after the native run, use

```sh
python3 -B acceptance/undertaking-stewards/verify.py review --flows --out results
```

Use `--chromium` with the path to a compatible Chromium executable if Playwright needs one. To run native and browser checks together in a fresh directory, run `python3 -B run.py --out results-with-browser --browser`.

## Run only the player goals

```sh
python3 -B acceptance/undertaking-stewards/journeys/run.py \
  --rom mine/build/campaign-hours/undertaking.gbc \
  --out goal-results --self-test
```

Add `--journey` and a journey name to select one goal. Repeat the flag to select several. See `acceptance/undertaking-stewards/journeys/README.md` for names and expected outcomes.

The Build 001 comparison fixtures support the compatibility and blind routes. Its fixture ZIP preserves the original public saves for Nine Bells and Red Abbey. See `BINJGB-LICENSE.txt` for the emulator permission notice.
