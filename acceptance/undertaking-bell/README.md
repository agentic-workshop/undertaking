# Undertaking · The Sixth Bell

[Chromatic cartridge](release/f942cd2e/undertaking.gbc?raw=1) · [Cartridge, offline player, Codex and album](release/f942cd2e/Undertaking-Chromatic-f942cd2e.zip?raw=1) · [Seven saved shifts](release/f942cd2e/Undertaking-Saved-Shifts-f942cd2e.zip?raw=1) · [Checksums](release/f942cd2e/SHA256SUMS)

This is a 1 MiB Game Boy Color cartridge for the Chromatic with MBC5 and 8 KiB of battery-backed RAM. Keep a copy of your cartridge and save before writing. Device play, power cycling and battery retention still need a physical test. The [volatile edition](release/f942cd2e/undertaking-volatile.gbc?raw=1) forgets its bookmark at power-off.

For a fresh deed, open **Undertaking.html** from the full kit. Press **B** at the deed for Tutorial On, **Select** for 51A7 and **A** to sign. [Campaign guide](../../mine/campaign/README.md) covers the first accident and all forty lessons. The playtest album hides the endings until you choose to reveal them.

## The Sixth Bell

Open **Saved-shifts.html** from the smaller kit. Pick **The sixth bell** and press **A**. Use **Z** for A, **X** for B and the arrow keys for the pad. From the game's title press **A, A, A, Up ×3, A, Up, A**. You are in the House freight book with two panes of Glass. The same starting point is available as an [ordinary save](release/f942cd2e/visits/journals/freight.sav?raw=1) in the archive.

| Shift 22 | Today's price | The alternative | The next family order |
| --- | --- | --- | --- |
| ![The freight book](release/f942cd2e/checks/tenders/setup/now.png) | ![White Stair offer](release/f942cd2e/checks/tenders/invoice/offer.png) | ![Sponsorship terms](release/f942cd2e/checks/tenders/sponsor/confirm.png) | ![Vein Abbey order](release/f942cd2e/checks/tenders/reload/connected.png) |

**A, A, A** takes Eberl's $36 on the direct train to White Stair. The $18 market price earns another $12 for the line, $4 for an operating ward service and $2 for the charter.

**A, Down, A, A** accepts $12 to support Glassworks instead. The third supporter gives the ward a Council vote. You still have a piece of Glass. Back in the freight book, press **Right** to see what Eberl will buy next. Inspect the $36 line to Vein Abbey. If you build it on shift 23 the new book opens at shift 24. The next piece brings $43.

A rival can prevent a gain on another shift. Away from Saint Orra the estimate follows your most recent letter. The decision and the stock are yours until you sign in town. A sixth bell clears signed orders, even if your turn passes while you are underground.

### Other visits

B on a preview shows the route. In the browser each visit keeps its own journal in memory. To keep a House, save in the game and export the journal from the book before reloading or closing. The browser's regular House stays separate.

| Signed journal | Try this |
| --- | --- |
| [Council by gaslight](release/f942cd2e/visits/journals/lamps.sav?raw=1) | Find the star on Council and canvass for $10. |
| [The missing link](release/f942cd2e/visits/journals/junction.sav?raw=1) | Connect Dove Relay to Saint Orra and watch Coal Hospice start sending Cinder. |
| [Harrow Avenue](release/f942cd2e/visits/journals/rents.sav?raw=1) | Win back local support and get rents moving again. |
| [Nine Bells](release/f942cd2e/visits/journals/pit.sav?raw=1) | Inspect two underground galleries at 3× and extend the shaft. |
| [The glut](release/f942cd2e/visits/journals/surplus.sav?raw=1) | Move 23 sacks through the counter and keep five for the furnaces. |
| [The eve of the vote](release/f942cd2e/visits/journals/election.sav?raw=1) | Take a Seal to Council and stand for Lord Provost. |

## Qualification

The [36 cartridge suites](release/f942cd2e/checks/qualification.json) cover all four endings. [Host checks](release/f942cd2e/checks/host.txt) include separate sweeps across the entire seed range and the shift clock. The [freight trial](release/f942cd2e/checks/tenders/tenders.json) compares idle, invoiced and sponsored play from the same signed journal. Eight observed animation states were compared with the pixels decoded from bank 52. The [guide](release/f942cd2e/checks/guide.json) passed 19 checks, including the 294 public leaves and their 959 links. [Reports](release/f942cd2e/checks/reports.zip) collects the machine-readable results.

[Older saves](release/f942cd2e/checks/continuity/summary.json) retained all six outcomes on the original controller timings. In the Cinder preview eleven dock pixels differed at frame 448. The earlier water pattern appeared one frame later and the final receipt matched at the original frame. Two additional counter saves also survived a cold load, resave and second load. [Desktop and touch checks](release/f942cd2e/visits/checks/browser.json) reproduced all seven visits and left the regular save and backup unchanged.

## Reproduce the checks

Verify the download from the root with Python 3. The second command also checks active sources at this edition.

```sh
python3 -B acceptance/undertaking-bell/verify.py
python3 -B acceptance/undertaking-bell/verify.py --sources
```

Use the [GBDK and PyBoy toolchain](../../mine/campaign/README.md#build-and-check) in two clean checkouts. In the first checkout, run the following with REPLAY_PYTHON pointing to the PyBoy interpreter. The separate system Python needs Playwright and Chromium.

```sh
set -e -o pipefail
out=$(mktemp -d)
v=acceptance/undertaking-exchange/visits
b=acceptance/undertaking-bell
make -C mine -j4 codex-qualify CAMPAIGN_JOBS=3 BROWSER_PYTHON=python3 2>&1 | tee "$out/build.log"
"$REPLAY_PYTHON" -B "$b/continuity.py" --out "$out/old"
for story in railways city mine
do
  "$REPLAY_PYTHON" -B "$v/$story.py" --out "$out/journals"
done
"$REPLAY_PYTHON" -B "$b/visits/freight.py" --out "$out/journals"
node mine/campaign/player/visits.mjs --freight --build mine/build/campaign --visits "$out/journals" --output "$out/Saved-shifts.html"
python3 -B "$v/browser.py" --freight --player "$out/Saved-shifts.html" --visits "$out/journals" --out "$out/checks"
```

In the second checkout run `make -C mine -j4 campaign-player`. Set SECOND to that checkout's absolute path and return to the first shell.

```sh
python3 -B "$b/release.py" --build mine/build/campaign --compare "$SECOND/mine/build/campaign" --log "$out/build.log" --kit "$out/kit" --continuity "$out/old" --visits "$out" --out "$out/f942cd2e"
python3 -B "$b/verify.py" --sources --release "$out/f942cd2e"
```

The [local Sites build](../../site/README.md#house-campaign-and-field-codex) stages this same player. Hosting is separate. The [Exchange release](../undertaking-exchange/README.md) remains available for comparison.
