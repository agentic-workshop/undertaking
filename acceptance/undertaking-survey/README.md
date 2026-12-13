# Undertaking · The Surveyors

[Download the Chromatic ROM](release/ce9aaf07/undertaking.gbc?raw=1) · [Cartridge, offline player and guides](release/ce9aaf07/Undertaking-Chromatic-ce9aaf07.zip?raw=1) · [Seven saved shifts](release/ce9aaf07/Undertaking-Saved-Shifts-ce9aaf07.zip?raw=1) · [Watch one minute of play](film/ce9aaf07/the-surveyors.mp4?raw=1)

This trial gives the House two questions it can answer before spending a penny. How cheaply can we reach an isolated station? Which deed takes us closer to the property we want?

**[Open the survey book](economy/README.md)** to compare rail quotes and Glassworks purchases across all 65,536 deeds. Try EC1C and FD10 to see how the price of reaching a distant lot can reverse.

## Try both surveys

Unzip the smaller kit, open **Saved-shifts.html**, choose a visit and press A. The following directions start at the game's title. On a keyboard use **Z** for A, **X** for B, **Shift** for Select and the arrow keys for the pad. The visits leave your regular House alone.

| Visit | From the title | What to try |
| --- | --- | --- |
| **The missing link** · [junction.sav](release/ce9aaf07/visits/journals/junction.sav?raw=1) | A, A, Select, Up ×4, A, Right ×2, A, Right | Compare the $35 express with a $20 link. Press A and follow the light with the D-pad. A+B zooms. Press B, Down, A for the cheaper petition. A signs it. |
| **Council by gaslight** · [lamps.sav](release/ce9aaf07/visits/journals/lamps.sav?raw=1) | A, A, Left ×6, Up ×3, A, Down, A | Press Down, A to mark the next lot, then A+B to fold the map. B and Up return to Inspect. Press A ×3, B for each deed to watch the route shorten. |

| $15 saved, two changes | The night train | Pins in the street | Green boundary, amber goal |
| --- | --- | --- | --- |
| ![Railway comparison](release/ce9aaf07/checks/route/bridge/compare.png) | ![Leg two](release/ce9aaf07/checks/route/bridge/proposed-second.png) | ![Harrow Avenue](release/ce9aaf07/checks/approach/route/mark-C3.png) | ![Survey chain](release/ce9aaf07/checks/approach/route/ribbon-C3.png) |

The survey compares every single line that could join the two groups of stations. A two-line extension may have other advantages. A paid line can be inspected for a detour before you sell it. At Coal Hospice, the $20 link restarts a freight order and brings a dollar of fares on its first shift. The slower service still takes three shifts. Only the first leaf of a petition can place an order.

The street survey seeks the fewest legal steps in the target ward. Prices and local support can change between signatures. C3 costs $11 and doubles the Glassworks rent from $2 to $4. C2 costs $9 and adds no immediate rent. It gives you a common side with C1. The $11 deed at C1 raises rent to $5 and wins a third supporter. In this trial the House spent $31 in three shifts and finished with $51 after other business settled.

For a new campaign or the other five visits, see [the field instructions](START-HERE.txt) and [full controls](../../mine/campaign/README.md).

## Before flashing

Use the main 1 MiB Game Boy Color ROM, MBC5 with 8 KiB of battery RAM. Copy your current ROM and save somewhere safe first. A sample journal replaces the game in that save slot. The temporary ROM in the kit loses progress on power-off. The two alternating version 5 records are unchanged. The [seven journals](release/ce9aaf07/visits/journals/) match the previous release byte for byte.

**ROM SHA-256** · `ce9aaf07efed81a9b4362e77c9c06b5f5b2396a8bd9aff733fdc33cd663c1d68` · [All hashes](release/ce9aaf07/SHA256SUMS)

Testing used the host models, PyBoy and Chromium. Physical Chromatic timing and battery retention still need a hardware trial. For that trial, switch scale over a train change, inspect and cancel a route, then save a signed deed and power down after the save finishes. Check the same boundary and balance when you return.

## Results

- [38 cartridge suites](release/ce9aaf07/checks/qualification.json) including four endings, [19 Codex checks](release/ce9aaf07/checks/guide.json) including all 294 public pages and 959 links, and [731 distinct images](release/ce9aaf07/checks/album-qa.json) in the offline album. The Surveyors chapter compares 32 views.
- [Rail](release/ce9aaf07/checks/route/route.json) and [street](release/ce9aaf07/checks/approach/approach.json) controller records cover 59 screenshots across four cold boots. [Host sweeps](release/ce9aaf07/checks/exhaustive.txt) compare 1,342,730 train itineraries and 29,130,176 city searches, including every seed, growth stage and lot.
- [Two ten-station branches](stress/README.md) give 100 possible links. A $13 link beat a $73 direct line. The 19-leg journey passed 76 switches of scale. The longest measured panel delay was 59 emulator frames.
- [The one-minute film](film/README.md) is a silent edit of the two trials. Added waits let the player read while the native animation continues.
- [Earlier saves](release/ce9aaf07/checks/continuity/summary.json), [sealed desktop and touch visits](release/ce9aaf07/visits/checks/browser.json), [local Sites archive](site.json) and [worker replays](worker/browser.json) passed. The worker reproduced eleven native RGB555 screens. No change was made to the hosted Site.

## Reproduce the checks

From the repository root, run `python3 -B acceptance/undertaking-survey/edition.py`. Add `--sources` in this edition's checkout. Add `--site path/to/Undertaking-Sites-ce9aaf07.zip` to check the optional local archive. [Building the local worker](../../site/README.md#house-campaign-and-field-codex) requires Node and Python. Against a running local worker use `python3 -B acceptance/undertaking-survey/worker.py --url http://127.0.0.1:8787/ --out /tmp/survey-worker` with its actual loopback port.

For a new build, follow the [toolchain setup](../../mine/campaign/README.md#build-and-check). In a second checkout of the same revision run `make -C mine -j4 campaign-player`. Set SECOND to that checkout's full path. The first checkout uses the PyBoy interpreter in REPLAY_PYTHON and system Python with Chromium, Pillow and Playwright.

```sh
set -e -o pipefail
out=$(mktemp -d)
v=acceptance/undertaking-exchange/visits
b=acceptance/undertaking-bell
s=acceptance/undertaking-survey
make -C mine -j4 codex-qualify CAMPAIGN_JOBS=3 BROWSER_PYTHON=python3 2>&1 | tee "$out/build.log"
mine/build/campaign/approach-test --all > "$out/exhaustive.txt"
mine/build/campaign/rail-routes-test >> "$out/exhaustive.txt"
"$REPLAY_PYTHON" -B "$b/continuity.py" --out "$out/old"
for story in railways city mine
do
  "$REPLAY_PYTHON" -B "$v/$story.py" --out "$out/journals"
done
"$REPLAY_PYTHON" -B "$b/visits/freight.py" --out "$out/journals"
"$REPLAY_PYTHON" -B "$s/shortcuts.py" --journals "$out/journals" --out "$out/quick"
node mine/campaign/player/visits.mjs --freight --build mine/build/campaign --visits "$out/journals" --output "$out/Saved-shifts.html"
python3 -B "$v/browser.py" --freight --player "$out/Saved-shifts.html" --visits "$out/journals" --out "$out/checks"
python3 -B "$s/edition.py" --freeze --sources --build mine/build/campaign --compare "$SECOND/mine/build/campaign" --log "$out/build.log" --kit "$out/kit" --continuity "$out/old" --visits "$out" --quick "$out/quick" --exhaustive "$out/exhaustive.txt" --out "$out/ce9aaf07"
```
