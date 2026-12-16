# Undertaking · Power Menu playtest

[Player kit](Undertaking-Power-Menu-49d1a0f7.zip) · [Offline player](Undertaking.html) · [Cartridge](undertaking.gbc) · [Illustrated guide](Undertaking-Power-Menu.pdf) · [Fight with sound](Before-the-Fungus.mp4)

Extract the kit to one folder. Start with [the short instructions](START-HERE.txt). Open `Undertaking.html` locally. Keep the `Practice` folder nearby. Use the book icon and **Guide & journal** to export your current save before opening a practice game. File 06 puts a paid hand at a drill a few seconds before a fungus arrives. File 07 teaches the lease review. File 08 follows a loan until the family pays it back.

| Artifact | Contents |
| --- | --- |
| [Play kit](Undertaking-Power-Menu-49d1a0f7.zip) | Offline HTML, identical ROM, 22-page guide, eight v7 practice journals, instructions, MP4 and checksums |
| [Source](Undertaking-Power-Menu-49d1a0f7-source.zip) | Build inputs with vendored player runtime, licence notes, checksums and [rebuild instructions](source.md) |
| [Checks](Undertaking-Power-Menu-49d1a0f7-checks.zip) | 65 suites with 68 report files, linker symbols, summaries, the guide’s LCD sources and checksums |
| [Build proof](build-proof.json) | Clean extraction, tool versions, four identical outputs and five independent changes followed by a rebuild and restore |
| [Bundle inventory](bundle.json) | SHA-256 and byte size of each main output, including the three ZIPs |
| [Unpacked test](kit-qa.json) · [Full import test](kit-imports.json) | Eight signed journal imports and 32 named observations of the first defence, including simultaneous events on the same frame |
| [Guide QA](../player/guide-qa.json) | 22 rendered pages, 22 outline entries, 125 internal destinations checked, 58 full LCDs and 5 dial crops |

The Game Boy Color build uses MBC5 and an 8 KiB battery journal. Its SHA-256 is `49d1a0f7c05f2cb5da0dceb700c09ce6f79b9df1a07854e83335e97f4e901b24`. Its HTML has SHA-256 `1b1cf8a12c71f3182d6635f63648a2ec71de86463be5c32c231e8090e8a8b25b`. The browser uses `undertaking.navigation.journal.7`, separate from earlier editions. The offline player runs on the user’s computer. There is no site or cartridge write in this build process.

## Rebuild and check

Run these commands from the project root. Use GBDK 4.5.0, a C compiler, GNU Make, Python 3, Node, PyBoy 2.9.0, Pillow, NumPy, Playwright with Chromium, FFmpeg and ffprobe. The guide uses ReportLab, pypdf and Poppler. Set `GBDK_HOME` to the GBDK installation. A matching `face.h`, symbols and reading data are produced by the complete Hours build. The full suite uses historical checkpoint files and is run from the project checkout. The source ZIP contains the inputs needed to build the game and self-contained player.

```sh
set -eu
Q=acceptance/undertaking-navigation
T=$(mktemp -d)
make -C mine -j4 HOURS=1 PYTHON=python3 campaign-hours-check
python3 -B "$Q/verify.py" --out "$T/proof" --jobs 4
python3 -B "$Q/release/source.py" \
  --rom "$T/proof/undertaking.gbc" --player "$T/proof/Undertaking.html" \
  --out "$T/proof/source" --incremental
python3 -B "$Q/player/guide.py" --evidence "$T/proof" \
  --out "$T/Undertaking-Power-Menu.pdf"
python3 -B "$Q/release/bundle.py" --proof "$T/proof" \
  --guide "$T/Undertaking-Power-Menu.pdf" --out "$T/release"
python3 -B "$Q/player/kit.py" --kit "$T/release"/Undertaking-Power-Menu-????????.zip \
  --face "$T/proof/face.h" --out "$T/playback"
python3 -B "$Q/player/check_guide.py" --release "$T/release" --out "$T/guide-qa.json"
```

The three browser entry points accept an explicit `--chromium` path. Separate runs can use `--only` and `--except-for` with the suite names in [verification.json](verification.json). Keep the same output directory and build. Use `--collect` to rerun the host checks, verify reports against the cartridge hash and require every suite before writing the manifest. For the recorded build, the browser checks used offline, throwaway Chromium profiles. [Full results by packet](../qualification/README.md).

The [checksums](SHA256SUMS) cover the files from [bundle.py](bundle.py). To verify them, enter this release folder and run `shasum -a 256 -c SHA256SUMS`. The post-package kit and guide reports identify the archive or PDF that they inspected. They live outside the files they measure. The checks do not perform a physical console test. The clean build retained eight SDCC warning 110 messages about optimised branches and one warning 126 for unreachable code in the map renderer. The [link report](link.json) passed for all 128 banks.
