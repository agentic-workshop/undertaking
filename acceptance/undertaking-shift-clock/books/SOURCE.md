# Undertaking Clock Edition source and rebuild

The source ZIP contains the editable manuscript, artwork, captured screens, journey traces and journal tables. It also contains the expected cartridge and PDF checksums. Use the matching cartridge from the Clock Edition release.

## Extract and verify

From the matching game checkout, set `ARCHIVE` and `CLOCK_ROM` to absolute paths for the source ZIP and the Clock Edition cartridge. Extract into a fresh directory.

```sh
RESTORE=$(mktemp -d)
unzip -q "$ARCHIVE" -d "$RESTORE"
export CLOCK_SOURCE="$RESTORE/Undertaking-Clock-Edition-Source"
export CLOCK_ROM
(cd "$CLOCK_SOURCE" && shasum -a 256 -c SHA256SUMS)
shasum -a 256 "$CLOCK_ROM"
cat "$CLOCK_SOURCE/ROM.sha256"
```

The two cartridge hashes must match. The typesetter checks this on each build.

## Rebuild and check both PDFs

The reference environment is macOS 26.2 (25C56) on Apple silicon with CPython 3.13.3 and zlib 1.2.12. Install the following packages into the Python environment you will use to typeset both books.

```sh
python3 -m pip install reportlab==5.1.3 Pillow==13.0.0 PyMuPDF==2.2 pypdf==7.4.0
```

`press.py` uses macOS copies of Iowan Old Style, Bodoni 72, Athelas, Hoefler Text, Baskerville, Avenir Next, Avenir Next Condensed, SuperClarendon and Menlo. Use the matching font files and package versions for a byte-for-byte build. The included screen captures and journey tables are sufficient for typesetting and validation. `art.mjs` can refresh selected game-derived artwork from the game checkout when needed.

Run the following from the root of the matching game checkout.

```sh
python3 -B "$CLOCK_SOURCE/gazetteer.py"
python3 -B "$CLOCK_SOURCE/manual.py"
python3 -B "$CLOCK_SOURCE/validate_atlas.py"
python3 -B "$CLOCK_SOURCE/validate_print.py" first-shift
python3 -B "$CLOCK_SOURCE/check_manual.py"
(cd "$CLOCK_SOURCE" && shasum -a 256 -c PDF.sha256)
```

The last command verifies the restored PDFs against the reference bytes. The restored typesetter writes both PDFs and their validation reports to `book/`. See [README.md](README.md) for where to edit the manuscript and [ATLAS.md](ATLAS.md) for the Atlas page and journey indexes.
