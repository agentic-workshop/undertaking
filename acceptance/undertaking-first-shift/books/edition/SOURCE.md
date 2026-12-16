# Undertaking field edition source archive

This archive contains the editable typesetting sources for the Player’s Guide and Playthrough Atlas. The Python modules, chapter and index data, captured screens, journey traces, artwork, and commissioned staff sheets live under `Undertaking-Field-Edition/`. `README.md` describes the manuscript and `ATLAS.md` describes the Atlas. The books are bound to First Shift cartridge SHA-256 `185fe5a6e5d8b46abebe6531c28ca1576f622571bb50dc704f366276cb71ca07`.

## Make the source ZIP

From the matching game checkout, set `FIELD_EDITION` to the manuscript directory and `DEST` to the archive output directory. Package a settled snapshot with Python 3.10 or later. The packager uses the standard library.

```sh
python3 -B acceptance/undertaking-first-shift/books/source_kit.py \
  --source "$FIELD_EDITION" \
  --out "$DEST/Undertaking-Field-Edition-185fe5a6.zip"
```

The ZIP stores a sorted list of source files with a fixed timestamp and file mode, followed by their `SHA256SUMS`. With the same source bytes, Python and zlib, repeated packaging produces identical ZIP bytes. The packager includes manuscript modules and data, the selected image trees and eight Atlas browser captures. It skips generated books and reports, caches, unused browser proofs, ROMs and saves. The reference packaging environment uses CPython 3.13.3 with zlib 1.2.12.

## Extract and verify

Set `ARCHIVE` to the source ZIP. Extract it to a fresh directory and verify the source checksums before editing.

```sh
RESTORE=$(mktemp -d)
unzip -q "$ARCHIVE" -d "$RESTORE"
export FIELD_EDITION="$RESTORE/Undertaking-Field-Edition"
(cd "$FIELD_EDITION" && shasum -a 256 -c SHA256SUMS)
```

## Rebuild and validate the books

Run from the root of the matching game checkout. The builders read `acceptance/undertaking-first-shift/release/undertaking.gbc` and check its full checksum. The Atlas also reads cartridge views and journal data from `acceptance/undertaking-hours/`. Retain those inputs from the release checkout for the same output bytes.

The tested typesetting environment is macOS 26.2 (25C56) on Apple silicon and CPython 3.13.3 with these packages active.

```sh
python3 -m pip install reportlab==5.1.3 Pillow==13.0.0 PyMuPDF==2.2 pypdf==7.4.0
```

`press.py` loads the macOS system copies of Iowan Old Style, Bodoni 72, Athelas, Hoefler Text, Baskerville, Avenir Next, Avenir Next Condensed, SuperClarendon, and Menlo. Use the matching system font files and dependency versions to reproduce the PDF bytes.

```sh
python3 -B "$FIELD_EDITION/manual.py"
python3 -B "$FIELD_EDITION/gazetteer.py"
python3 -B "$FIELD_EDITION/validate_print.py" first-shift
python3 -B "$FIELD_EDITION/validate_atlas.py"
python3 -B "$FIELD_EDITION/check_manual.py"
shasum -a 256 "$FIELD_EDITION/book/first-shift.pdf" "$FIELD_EDITION/book/gazetteer.pdf"
```

The PDFs and validation reports appear in `book/` inside the extracted directory. Compare both PDF checksums with the matching edition’s published checksums.
