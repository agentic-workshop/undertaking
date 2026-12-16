# Illustrated cartridge and offline game

[Complete player kit](Undertaking-First-Shift-185fe5a6.zip?raw=1) · [Cartridge](undertaking.gbc?raw=1) · [Controls and saves](START-HERE.txt) · [Extra saves](EXAMPLES.txt) · [All member hashes](bundle.json)

Extract the ZIP before opening **START-HERE.html**. Keep the extracted files together. For a first game choose **Open the illustrated guide** and **Start your House**. For practice choose a lesson. The Playthrough Atlas and the journal contain spoilers.

| File | Use |
| --- | --- |
| `Undertaking.html` | Play the entire cartridge campaign. Save in the books. Use the book button to export a backup. |
| `LESSONS.html` | Try ten tasks in separate copies. **Reset lesson** restores that lesson’s starting point. |
| `PLAY.html` | Try sixteen recorded visits. |
| `JOURNAL.html` | Open one of 100 journeys. Select a screen, choose **Play this screen** and wait for the paused match. Choose **Take over** to change the next decision. |
| `guide/` | Read the 136-page manual and 630-page reference. |
| `undertaking.gbc` | Run the illustrated game in a Game Boy Color emulator. The linked symbols are in `undertaking.noi`. |

There are 36 portable 8 KiB battery saves. Ten start lessons, sixteen start visits, three follow coal production and seven follow the House and its two verdicts. **Export a copy of your campaign before importing a save.** An imported trial replaces the saved browser campaign when you choose **Save to cartridge** in that trial.

## Check a download

The ZIP contains 49 files plus `SHA256SUMS`. The [archive record](bundle.json) gives the ZIP name, size and SHA-256 digest, plus the digest of each file. The verifier checks paths, file modes, exact contents and duplicate entries.

```sh
records=acceptance/undertaking-first-shift
release="$records/release"
name=Undertaking-First-Shift-185fe5a6
python3 -B "$release/bundle.py" --verify "$release/$name.zip" | cmp - "$release/bundle.json"
scratch=$(mktemp -d)
python3 -B -m zipfile -e "$release/$name.zip" "$scratch"
kit="$scratch/$name"
(cd "$kit" && shasum -a 256 -c SHA256SUMS)
```

| Release file | SHA-256 |
| --- | --- |
| Player ZIP, 35,342,988 bytes | `5ce325d53f717151da572b81d5fdd375ae112cf7268052669d866cd4faaf5874` |
| ROM, 2,097,152 bytes | `185fe5a6e5d8b46abebe6531c28ca1576f622571bb50dc704f366276cb71ca07` |
| Linked symbols | `5477d2ebce23a54aae52ae29fd94e5543a017fb6f5b3641c3093e715f13733d0` |

## Rebuild the player kit

Use [the cartridge and replay procedure](../playtest/REPRODUCE.md) to regenerate the base HTML, journal and visits. The [lesson builder](../lessons/README.md) generates the practice page. The [book procedure](../books/SOURCE.md) produces both PDFs. To test the binding step alone, use the extracted `kit` and `scratch` above with the freshly built books.

```sh
python3 -B "$release/bundle.py" --kit "$kit" --lessons "$kit/LESSONS.html" \
  --book "$FIELD_EDITION/book" --out "$scratch/again" > "$scratch/rebuilt.json"
cmp "$release/bundle.json" "$scratch/rebuilt.json"
cmp "$release/$name.zip" "$scratch/again/$name.zip"
```

[Playtest qualification](../playtest/README.md) covers the linked ROM and its campaign. The [entry test](../playtest/offline/verified-start.json) covers all six destinations at four widths. The [save test](../playtest/offline/verified-controls.json) verifies storage, exports and restarts. All [36 imported examples](../playtest/offline/verified-examples.json) reproduced their reference screen and exported bytes. The [lesson tests](../lessons/browser.json) cover all ten lesson starts, reset, closing and reopening.

This is a local release. The illustrated ROM has emulator evidence. The [Player 01 receipt](../hardware/README.md) identifies the earlier physical write.
