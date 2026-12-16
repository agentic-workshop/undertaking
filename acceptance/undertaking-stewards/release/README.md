# Build 002 release files

The [play kit](Undertaking-Build-002-07faf1b9.zip?raw=1) is the single download for playing and reviewing the menus. Extract it and open [Undertaking.html](Undertaking.html?raw=1) in a browser. Check for **Build 002** on the title screen. Use [START-HERE](START-HERE.txt) for buttons, saves and a first case. The [Game Boy Color cartridge](undertaking.gbc?raw=1) and the offline player contain the same 2 MiB ROM. The game uses 8 KiB of battery save memory. Back up existing saves before testing.

| File | Use |
| --- | --- |
| [Player Journeys](Player-Journeys.html?raw=1) | Try a task blind, take local notes, then uncover the tested solution. Download the right starting journal directly from the case. |
| [Controller & Field Guide](Undertaking-Build-002.pdf) | Follow a new deed, track the first sale, pay the bank, compare patrols and run a mine through a steward. |
| [Menu atlas](Menu-Atlas.html?raw=1) | Inspect controller actions, follow a player goal and compare Build 001 with Build 002. |
| [Developer tests](Undertaking-Build-002-07faf1b9-developer-tests.zip?raw=1) | Run the goal suite from an extracted copy. It includes the test drivers, cartridge, symbols and starting journals. See [requirements and commands](portable/README.md). |
| [Cartridge source](Undertaking-Build-002-07faf1b9-source.zip?raw=1) | Rebuild the game and HTML using the included instructions. [Clean and incremental build results](build-proof.json). |
| [Test records](Undertaking-Build-002-07faf1b9-checks.zip?raw=1) | Inspect the reports, controller recordings, images, menu models, negative fixtures and steward trials. See [qualification](../qualification/README.md). |

## Rebuild the distribution

Run [the full checkout tests](../README.md#reproduce-the-checks) first. Use the qualified output directory as `out`. Run the [steward trials](../trials/README.md) with the filenames listed in [the evidence index](../trials/NATIVE-EVIDENCE.json), or extract the `Checks/trials` directory from the test records. Set `trials` to that directory. The PDF tools require ReportLab, Pillow, pypdf and Poppler’s `pdftoppm`. Run from the checkout root with the same game and menu sources.

```sh
release=acceptance/undertaking-stewards/release
python3 -B acceptance/undertaking-edition/release/source.py \
  --rom "$out/undertaking.gbc" --player "$out/Undertaking.html" \
  --out "$out/source" --incremental --jobs 3
python3 -B "$release/guide.py" --evidence "$out" \
  --out "$out/guide/Undertaking-Build-002.pdf"
python3 -B "$release/check_guide.py" --evidence "$out" \
  --folder "$out/guide" --render "$out/guide/render"
python3 -B "$release/package.py" --qa "$out" --guide "$out/guide" \
  --source "$out/source" --trials "$trials" --signed "$out/signed.json" \
  --out "$out/distribution"
python3 -B acceptance/undertaking-stewards/qualification/check_export.py \
  --release "$out/distribution"
```

The [file checksums](SHA256SUMS) cover the playable files, archives and supporting records. The [post-packaging comparison](../qualification/kit-qa.json) also checks that a run from the standalone developer kit produced the same recorded player routes as the full checkout.
