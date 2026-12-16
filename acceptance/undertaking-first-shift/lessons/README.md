# Undertaking practice lessons

Start with [the complete campaign replay](whole-route/README.md) for the route in the player’s guide. The [field checks](field-checks/README.md) cover ore, mail, saves, coal, the witnesses and the election lesson. The [city campaign](continuation/README.md) follows the bakehouse choice through the vote and the summit. Compare [the two verdicts](verdicts/README.md), [finish the case before leasing Red Abbey](early-widow/README.md), [replace the Glass after Eberl’s audience](replace-pane/README.md) or [try two other victories](alternatives/README.md). These records contain spoilers.

These ten 8 KiB SRAM files are the exact starter checkpoints embedded in the illustrated playtest’s offline lesson page. All are signed version 7 journals for deed `51A7`. The [manifest](manifest.json) lists their SHA-256 digests and engraving sources. [The route notes](routes.md) record where the examples went and what the replays checked.

| Lesson | Saved shift | Quarters used | Checkpoint |
| --- | ---: | ---: | --- |
| A spare hand | 2 | 0 | [a-spare-hand.sav](checkpoints/a-spare-hand.sav) |
| Four ore sold | 4 | 0 | [four-ore-sold.sav](checkpoints/four-ore-sold.sav) |
| Back from town | 7 | 1 | [back-from-town.sav](checkpoints/back-from-town.sav) |
| A second mine | 9 | 0 | [a-second-mine.sav](checkpoints/a-second-mine.sav) |
| The widow’s claim | 13 | 3 | [the-widows-claim.sav](checkpoints/the-widows-claim.sav) |
| The cavern watch | 66 | 3 | [the-cavern-watch.sav](checkpoints/the-cavern-watch.sav) |
| Glass for White Stair | 20 | 0 | [glass-for-white-stair.sav](checkpoints/glass-for-white-stair.sav) |
| Two quiet watches | 16 | 2 | [two-quiet-watches.sav](checkpoints/two-quiet-watches.sav) |
| A House patent | 16 | 1 | [a-house-patent.sav](checkpoints/a-house-patent.sav) |
| One more vote | 49 | 0 | [one-more-vote.sav](checkpoints/one-more-vote.sav) |

The first four starters came from the in-order cartridge tour. The widow’s claim starts from the signed Red Abbey refill journal. The four Further afield starters came from the rebound visits and match the corresponding historical portable saves byte for byte. The Council starter came from the separately signed Shift 49 run. All nine earlier starters retained their exact bytes and relative order.

## Rebuild the offline page

Run from the Ono Sendai checkout. The verification used Python 3.13.3 with Pillow 13.0.0 and zlib 1.2.12, and Node.js 25.9.0. The command recreates the matching linked campaign player with the repository packer. The rebuild checks both ROM checksums, the ROM, symbol and player SHA-256 values, each journal’s signature and digest, and the exact output digest. The page and matching JSON go to the new build directory.

```sh
lessons=acceptance/undertaking-first-shift/lessons
release=acceptance/undertaking-first-shift/release
build=$(mktemp -d)
(cd "$lessons" && shasum -a 256 -c SHA256SUMS)
cp "$release/undertaking.gbc" "$release/undertaking.noi" "$build/"
(cd mine && node house/pack.mjs --campaign --hours \
  --input "$build/undertaking.gbc" --output "$build/Undertaking.html")
python3 -B "$lessons/build_lessons.py" \
  --rom "$build/undertaking.gbc" --out "$build/LESSONS.html"
```

Independent builds of the ten-lesson page produced the same 3,182,945-byte `LESSONS.html`. The rebuilt campaign player matches the original linked player byte for byte.

| File | SHA-256 |
| --- | --- |
| [undertaking.gbc](../release/undertaking.gbc) | `185fe5a6e5d8b46abebe6531c28ca1576f622571bb50dc704f366276cb71ca07` |
| [undertaking.noi](../release/undertaking.noi) | `5477d2ebce23a54aae52ae29fd94e5543a017fb6f5b3641c3093e715f13733d0` |
| Linked `Undertaking.html` | `ddb7fe92c9b37784e86639adac9102d61565e52e5ccae15cef58fa43dcccc9ee` |
| `LESSONS.html` | `189689a96c90637984372bfa58f366543f4e806e25c313e28e2bfdf9caa8fe8a` |

Open `LESSONS.html`, choose **Play lesson**, then press **A (Z)** at the title and again on **Resume the House**. **Reset lesson** restores the starter. To keep your progress, **Start → Save to cartridge** in the books, then use the player’s book button and **Export lesson .sav**.

## Browser qualification

The offline Chromium test followed all links, opened all ten lessons, matched 31 browser LCD captures against PyBoy with zero frame offset, and confirmed the saved shift and quarter in each. The first exercise signed a fresh save and matched the winning record against native play. Each lesson exported its original journal on entry, after reset and after reopen. Closing returned focus to the lesson button. The lesson page and its player left the storage sentinels intact. The report records zero external requests and zero page errors. The shelf and player were checked at phone and desktop sizes. [Browser report](browser.json)

Keyboard and touch exercised all eight controls. The same polling path was tested with simulated standard Gamepad API input. The browser evidence covers Chromium, lesson entry, isolation, and starter restoration. The controller journeys after entry were checked separately in PyBoy. Physical controllers, physical cartridges, audio and other browsers are outside this report.

To repeat the check, add PyBoy 2.9.0 and Playwright 1.66.0 to the Python environment. The run used Chromium 151.0.7922.34. Set `chromium` to the executable installed by `python3 -m playwright install chromium`. The test saves screenshots and two HTML copies in its evidence directory.

```sh
python3 -B "$lessons/check_lessons.py" \
  --rom "$build/undertaking.gbc" --html "$build/LESSONS.html" \
  --chromium "$chromium" --out "$build/check"
cmp "$build/check/browser.json" "$lessons/browser.json"
```
