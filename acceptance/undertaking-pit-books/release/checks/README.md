# Pit Books qualification

The macOS candidate `6de07564` passed 38 Campaign suites, the offline player and Playtest Album checks, and 19 Codex checks. An independent build reproduced both cartridges, the symbol table, the offline player, and the atlas, Codex and ink manifests byte for byte. [Rebuild receipt](clean-rebuild.json) · [Gate highlights](gate-highlights.txt)

The journal checks covered alternating slots, interrupted writes, checksum recovery and version 4 to version 5 transfer. The offline transfer matched the full 8,192-byte save from the cartridge emulator. The Pit Books checks covered whole orders, paid work, counter wrap, dry seams, full stores, automatic Tonic and return pages. The layout gate measured 254,627 pages and a maximum right edge of 158 of 160 pixels. [Campaign report](qualification.json) · [Offline report](offline.json)

At a 390 by 844 mobile viewport, the browser test waits for a painted layout, measures both A and B contacts in the same frame, and checks each contact against its button before dispatching the pair. The LCD then changes from 1x to 3x and back. The same display check passed on keyboard and simulated gamepad. Across four ending routes, 134 of 136 LCD captures matched the same emulator frame. One matched an adjacent frame and one matched a mine animation offset. [Album report](album-qa.json) · [Codex report](codex-qualification.json)

Physical Chromatic sign-off is pending.

## Rebuild the candidate

Use macOS arm64, GBDK 4.5.0 and official Node v22.24.0 with bundled zlib `1.4-02826db`. The clean run used GNU Make 3.81 and Python 3.13.3. The [source manifest](source-manifest.json) records every input in the isolated snapshot. The verifier copies those exact paths from the candidate checkout, including `pit_stock.h`, and checks their hashes before calling Make. Build products and the build log stay in the scratch directory. The receipt covers macOS output. R8 produced different ROM bytes with the Linux GBDK toolchain at the same release version.

Run these commands from the repository root. Set the paths to the local tool executables.

```sh
export GBDK_HOME="${GBDK_HOME:-$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/gbdk}"
export PATH="/path/to/node-v22.24.0-darwin-arm64/bin:/path/to/chromium-bin:$PATH"
checks=acceptance/undertaking-pit-books/release/checks
scratch=$(mktemp -d)
python3 "$checks/verify.py" rebuild "$scratch"
```

The qualification run used PyBoy 2.9.0, NumPy 2.5.5, Pillow 13.0.0, Playwright 1.66.0 and Chromium 151.0.7922.34. Put an executable named `chromium` on PATH. The replay and browser commands can use the same Python environment when it contains all four packages.

```sh
replay_python=/path/to/venv/bin/python
browser_python=/path/to/venv/bin/python
make -C mine -j4 codex-qualify CAMPAIGN_JOBS=3 \
  REPLAY_PYTHON="$replay_python" BROWSER_PYTHON="$browser_python"
python3 "$checks/verify.py" check
```

The final check ties the qualification reports to the rebuilt cartridge and player and checks all recorded suite report and Codex log hashes against the generated files.

After a full qualification run, [refresh.py](refresh.py) can stage new evidence in an empty scratch directory. Pass the qualification log with `--gate-log` and the qualified ROM's full SHA-256 with `--rom-sha256`. The helper checks that all seven products match its independent build before verifying the staged reports.
