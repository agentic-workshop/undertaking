# Offline player checks

The [trial player](../release/Undertaking.html) embeds the native image. It uses `undertaking.trials.journal.6` and its own previous-save key. It never reads the regular player's history. To import, export a file from the older edition and pick it manually in the trial player's book. Keep the original file. The trial cartridge only writes version 6 and an older ROM may choose the previous slot.

The [Chromium check](browser.json) compares 22 real LCD frames with PyBoy. It tests both import versions, signed terms, the illustrated clauses, cold reload, opposite choices, the map chord, rollback, a damaged latest record and direct-file use. Both 8 KiB save exports matched the native files byte for byte. It checks accesses to the four legacy storage keys and rejects network requests or page errors.

Build both players as described in [the control record](../control/README.md). Run in an environment with PyBoy, Pillow, Playwright and Chromium.

```sh
out=$(mktemp -d)
python3 -B acceptance/undertaking-trials/player/check.py \
  --chromium "$(command -v chromium)" \
  --html mine/build/campaign-trial/Undertaking.html \
  --rom mine/build/campaign-trial/undertaking.gbc \
  --normal mine/build/campaign/Undertaking.html \
  --evidence "$out/browser.json"
python3 -B acceptance/undertaking-trials/player/endings.py --out "$out/endings.json"
```

The [four complete replays](endings.json) use the exact inputs from the native trial qualification. Of 136 LCD readings, 131 matched on the same frame. Four matched a frame later. During the Ascendant run the winding gear or workers differed by 17 pixels at the fitting. The comparison allows moving mine pixels only in the named regions. All four ending and score screens matched on the recorded frames.
