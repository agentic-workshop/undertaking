# House of Hours field book

[ONO-230](../../../FEATURES/ONO-230-make-the-edition-inspectable-without-a-development-environment.md) supplies the offline starting page for the experimental cartridge. The main campaign link opens the sibling `Undertaking.html`. The player guide covers the first lease, the Cabinet and Mine Office, broken freight, the Codex and journal recovery.

Each saved visit includes an account of the preceding play, a decision, an annotated native LCD, a browser play button and a direct 8 KiB journal download. The visit player uses the same Binjgb runner and ROM as the main campaign. It starts a fresh sandboxed frame with the selected journal in RAM. Signing a save updates the export for that visit. Reopening the visit starts with the original journal. Both exports can be used with the same cartridge image.

## Build

Use the linked `.gbc` with its sibling `.noi` and packed `Undertaking.html`. The generator verifies the cartridge header and checksum, both ROM identities, the newest signed v7 entry and its shift, and the PNG dimensions. The manifest describes the accepted native captures and supplies each save, screenshot and optional route. Each path is resolved relative to the manifest.

```sh
python3 -B acceptance/undertaking-hours/fieldbook/build.py \
  --rom /path/to/undertaking.gbc \
  --visits /path/to/visits.json \
  --output /path/to/package/START-HERE.html
```

Manifest keys are `rom_sha256` and `visits`. Each visit has `id`, `title`, `shift`, `quarter`, `preceding`, `choice`, `save` and `image`. Use a lowercase hyphenated ID and a quarter from 0 through 3. Add `route` for the menu path to the decision, `caption` to name what the pictured LCD shows, and `alt` to describe material details in the image. A screenshot may show a decision reached from the saved entry. Use the caption and route to make that clear.

## Verify

Run with PyBoy, Pillow and Playwright. Use the exact ROM and manifest from the packed field book. A throw-away headless profile opens the file directly from disk. The runner compares all title, resume and restored LCD frames to PyBoy and confirms the restored clock quarters. It also signs and exports a new visit journal and checks the downloadable originals, reopening behavior, desktop and narrow layouts, and browser storage isolation. It records results and PNG captures in the chosen directory.

```sh
python3 -B acceptance/undertaking-hours/fieldbook/check.py /path/to/results \
  --html /path/to/package/START-HERE.html \
  --rom /path/to/undertaking.gbc \
  --visits /path/to/visits.json \
  --chromium /path/to/chromium
```

## Candidate 06 result

Chromium opened the field book from disk and loaded all six visits. All 19 title, resume, restored and signed-save LCD captures matched PyBoy at the same frame. The restored shifts and quarters matched the manifest. Each original download matched the supplied journal byte for byte. The first visit signed a new journal matching the native cartridge record, and reopening that visit restored the original. The main journal, its backup and an unrelated storage record stayed unchanged. There were zero page errors and external requests.

Desktop and 390-pixel browser captures showed the guide, labelled decision and native LCDs. The field book also fit a 320-pixel width. The cartridge player retained integer LCD scaling and touch controls in the narrow visit capture.

The checked ROM was `dce184ffada2a29cd2bea30495e0737842a6a6066fe505521f3b2684429fe80f`. The field book SHA-256 was `1c33d13ab54d8a0538491c0a0fa23e0f6c35b77e3ea5c961b81bc6f7bd4a4dec`.

## The sixteen visits

[Start here](../release/START-HERE.html) opens a campaign or an independent copy of a journal. Left and Right change subject in the tab strip. Each subject keeps its own vertical selection. The guide links to six of the decisions. Following a link selects the appropriate tab and focuses the decision without loading the emulator. The owner chooses when to play.

| Subject | Four moments |
| --- | --- |
| Mines | First steam, Shaw’s brief, Below the lift, [The cavern watch](depths-decision.png) |
| House | A House patent, [Two quiet watches](protection-patrol-decision.png), The empty office, A veteran’s post |
| City | Bread on the Tally, The Baker’s Warrant, [Glass for White Stair](market-visit-decision.png), Three votes |
| Old Gods | The Bell’s hour, The Stag’s road, The Queen’s lamp, One last Seal |

The [browser receipt](visits.json) records 49 same-frame LCD matches across all 16 visits on cartridge `86c5c497`. Each of the 16 downloads matched the original 8 KiB save. A new signature and an export from the first visit matched the native records. On reopening, the original was back. The control journal, previous journal and unrelated sentinel retained their bytes. No page errors or external requests occurred. The test followed the six guide shortcuts and restored a bookmarked decision after reload. It checked the width of every card at 320, 390, 720, 768, 1024 and 1440 CSS pixels.

[Full page](desktop.png) · [Narrow play view](playing-narrow.png) · [Native journal provenance](../journeys/README.md)

For the actual visit manifest, restore the [archive](../journeys/journals.zip) into an empty folder, then run `python3 -B acceptance/undertaking-hours/journeys/visits.py "$folder"`. That writes `manifest.json` beside its 100 route folders. An optional `group` in the manifest selects the subject. The Cavern watch and Seal previews show a later moment after loading the exact parent journal. The selector checks that ancestry, the ROM identity and the capture hash.
