# Undertaking Clock Edition player kit

Extract the entire ZIP and open **START-HERE.html** in a desktop browser. The campaign, practice games, journals and books work offline. Start with **Open the illustrated guide** and **Start your House**. The Playtest Journal and the Expanded Playthrough Atlas contain later choices and endings.

| File | Use |
| --- | --- |
| `Undertaking.html` | Play the complete cartridge campaign. Save in the House books and use the book icon to export a backup. |
| `LESSONS.html` | Try ten tasks in separate copies. **Reset lesson** returns to the start of the task. |
| `PLAY.html` | Choose from sixteen recorded visits. |
| `JOURNAL.html` | Browse 100 journeys. Choose **Play this screen**, wait for the paused match, then choose **Take over**. |
| `guide/` | Read *Your First Shift* and the *Expanded Playthrough Atlas*. |
| `undertaking.gbc` | Run the complete game in a Game Boy Color emulator. `undertaking.noi` contains the linked symbols. |
| `EXAMPLES.txt` | Find 36 portable 8 KiB saves. These include ten lesson starts, sixteen visit starts and ten more examples. |

The brass dial shows the current shift and how many quarters have passed. The fourth quarter starts the next shift. An inquiry or Council canvass opens an offer for review. Press B to cancel or press A again to sign. The Hiring Hall's **Portraits** page has seven animated founding paintings. Seven hiring cards have refreshed portraits. The 41 other faces carry forward from First Shift, with the card ornaments moved to clear the clock. If a new House would replace a saved House, the confirmation opens on **Cancel**.

## Build and check the ZIP

Run from the Ono Sendai checkout. Use the matching cartridge, symbols, browser player, visit saves and native records from the [Clock Edition binding](../../playtest/binding/). Put the [lesson build](../../playtest/lessons-offline/) and its JSON beside the candidate ROM. Give `--book` the directory containing the two final PDFs, named `first-shift.pdf` and `gazetteer.pdf`.

Set `candidate` to the directory containing the linked `undertaking.gbc` and `undertaking.noi`, the `player/` and `records/` directories and the `LESSONS.html` and `LESSONS.json` files. Set `books` to the final PDF directory and `rom` to the expected full SHA-256 of the qualified cartridge.

```sh
kit_source=acceptance/undertaking-shift-clock/release/kit
scratch=$(mktemp -d)
python3 -B "$kit_source/bundle.py" --candidate "$candidate" --book "$books" \
  --expected-rom "$rom" --out "$scratch/first" > "$scratch/bundle.json"
name="Undertaking-Clock-Edition-$(printf '%.8s' "$rom")"
archive="$scratch/first/$name.zip"
python3 -B "$kit_source/bundle.py" --verify "$archive" --expected-rom "$rom" \
  | cmp - "$scratch/bundle.json"
python3 -B "$kit_source/bundle.py" --candidate "$candidate" --book "$books" \
  --expected-rom "$rom" --out "$scratch/again" > "$scratch/rebuilt.json"
cmp "$scratch/bundle.json" "$scratch/rebuilt.json"
cmp "$archive" "$scratch/again/$name.zip"
python3 -B -m zipfile -e "$archive" "$scratch/extracted"
extracted="$scratch/extracted/$name"
(cd "$extracted" && shasum -a 256 -c SHA256SUMS)
```

The binder compares the candidate ROM and symbols with the player receipts and decodes the ROM embedded in each of the four HTML players. It also matches the visit journals to their native recordings and the ten lesson starters to their lesson receipts. It writes 49 files and a SHA-256 manifest to the archive. The verifier checks paths, duplicates, file modes, hashes and the edition name. The recorded builds used CPython 3.13.3 and zlib 1.2.12.

## Recheck the extracted kit

Set `chromium` to the Playwright Chromium headless shell. The check uses an offline, disposable profile. The recorded checks used Playwright 1.66.0, Chromium 151.0.7922.34, Pillow 13.0.0 and PyBoy 2.9.0.

```sh
python3 -B "$kit_source/check_kit.py" --kit "$extracted" \
  --chromium "$chromium" --out "$scratch/kit-check"
```

The output contains desktop and narrow screenshots of the start page and a JSON receipt. The receipt records the six local links, download bytes for both PDFs, keyboard focus at four viewport widths and page errors or external requests. Each of the 36 battery saves must open as a copy, match the native Game Boy Color screen at resume and export with the original bytes. The check preserves the campaign journal through each trial. Use `--part entry` for the start page alone or `--part saves` for the saves alone, with a fresh output folder each time.

Testing is local. Physical play of this cartridge revision is pending.
