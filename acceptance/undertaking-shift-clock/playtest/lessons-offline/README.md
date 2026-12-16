# Clock Edition practice lessons

Open `LESSONS.html` from the unpacked Clock Edition kit. Choose a lesson and select **Play lesson**. Press **A** (`Z` on a keyboard) on **Enter**, then on **Resume the House**. Each lesson opens a separate copy of its starting journal. The fraction on the lesson card shows how many quarters have already been spent in that shift.

Use **Reset lesson** to try another route from the same position. To keep progress, press **Start** in the House books, choose **Save to cartridge** and wait for **SIGNED AND SEALED**. Open the player’s book button and choose **Export lesson .sav**. To continue that save in the full game, export your campaign first, then open the lesson file with **Import .sav** in `Undertaking.html`.

| Lesson | Starting shift | Quarters spent | Try |
| --- | ---: | ---: | --- |
| A spare hand | 2 | 0/4 | Find the idle worker and prepare a second drill. |
| Four ore sold | 4 | 0/4 | Read the pit statement and follow a lead into Saint Orra. |
| Back from town | 7 | 1/4 | Review a coal bid or return to the pit to fit the fast cart. |
| A second mine | 9 | 0/4 | Price the road and lease, then earn enough to open Red Abbey. |
| The widow’s claim | 13 | 3/4 | Find the final clue and compare the two verdicts. |
| The cavern watch | 66 | 3/4 | Compare two turrets against the fourth wave. |
| Glass for White Stair | 20 | 0/4 | Compare a local sale with Eberl’s Express. |
| Two quiet watches | 16 | 2/4 | Track patrol cover through both checks and fund the pit’s wages. |
| A House patent | 16 | 1/4 | Buy two patents and put Inez’s Lamp Round in service. |
| One more vote | 49 | 0/4 | Review, cancel and sign a canvass, then read the election bond. Contains late events. |

All ten starters are the original signed 8 KiB version 7 journals for deed `51A7`. The Clock Edition loads their exact bytes and keeps lesson progress in memory until the player exports a copy. The [manifest](manifest.json) lists the journal hashes, engraving sources and final Clock Edition ROM and player identities. The [First Shift checkpoint archive](../../../undertaking-first-shift/lessons/README.md) records the origin of each save. The [Clock Edition pad routes](../lessons/README.md) record gameplay outcomes including both turret fights, both local and freight Glass sales, wage funding before the second patrol and the new Canvass signature.

## Rebuild the page

From the repository root, set `rom` to the final Clock Edition `undertaking.gbc` alongside its linked `undertaking.noi`. The builder checks both ROM checksums, the linked ROM and player identity, the ten signed journals and the exact output digest. The reconstruction uses Node.js 25.9.0 and Python 3.13.3 with Pillow 13.0.0.

```sh
lessons=acceptance/undertaking-shift-clock/playtest/lessons-offline
work=$(mktemp -d)
cp "$rom" "${rom%.gbc}.noi" "$work/"
(cd mine && node house/pack.mjs --campaign --hours \
  --input "$work/undertaking.gbc" --output "$work/Undertaking.html")
python3 -B "$lessons/build_lessons.py" \
  --rom "$work/undertaking.gbc" --out "$work/LESSONS.html"
cmp "$work/LESSONS.json" "$lessons/manifest.json"
```

Independent rebuilds produce a 3,184,251-byte page with SHA-256 `a91ccf982950c5e809bb7332e48b8f65bacbd6ef4ad0c8e5c0660788aa80c251`.

## Repeat the browser check

Set `chromium` to a local Chromium executable. The test uses Playwright 1.66.0 and PyBoy 2.9.0. Pass the kit’s delivered `Undertaking.html` with `--campaign` to test that exact target of the **Open the full game** link. The test writes screenshots, native LCD captures and a JSON report into a scratch directory.

```sh
python3 -B "$lessons/check_lessons.py" \
  --rom "$work/undertaking.gbc" --html "$work/LESSONS.html" \
  --chromium "$chromium" --out "$work/browser"
```

The browser test checks responsive shelf and player layouts, all ten cold resumes, the screen output at each starter, a fresh in-game save, downloads, reset and reopening. It exercises keyboard and touch controls and supplies simulated standard Gamepad API input to the polling loop. The browser and game logic checks use disposable profiles and emulators.

The [final report](browser.json) records 31 pixel-exact browser and PyBoy screen matches with zero frame offset. Chromium reported zero page errors and zero external requests. Storage sentinels were unchanged. The full-game link opened a byte-identical copy of the packaged standalone player. Keyboard and touch inputs each reached the restored Nine Bells screen and matched the native LCD.

For a newly linked release candidate, add `--record-release` to the builder command. It writes the candidate page and receipt to scratch while still checking every starter and engraving. Review the candidate receipt, replace the archive manifest for the intended release, and run the standard builder and browser checks again.

## Refresh the guide captures

Use the exact packaged campaign player with the lesson page for the same cartridge. The capture script matches the five existing guide crops. It uses a disposable browser profile and one starter journal to show the campaign export controls.

```sh
python3 -B "$lessons/capture_guide.py" \
  --lesson "$work/LESSONS.html" --campaign "$campaign_player" \
  --chromium "$chromium" \
  --save acceptance/undertaking-first-shift/lessons/checkpoints/a-spare-hand.sav \
  --out "$work/guide-plates"
```
