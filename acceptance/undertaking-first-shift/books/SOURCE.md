# Editing the manual and Atlas

Run these commands from the game checkout. The chapter text and layout live in [edition](edition/). The [illustrations and controller traces](illustrations-and-traces.zip) have the same relative paths as the export. See [the manuscript guide](edition/README.md) for the files behind each chapter and [the build notes](edition/SOURCE.md) for Python packages and fonts.

## Restore a working copy

Use a new directory so an earlier build cannot supply a missing image.

```sh
records=acceptance/undertaking-first-shift
work=$(mktemp -d)
export FIELD_EDITION="$work/Undertaking-Field-Edition"
mkdir "$FIELD_EDITION"
cp "$records/books/edition/"* "$FIELD_EDITION/"
python3 -B -m zipfile -e "$records/books/illustrations-and-traces.zip" "$FIELD_EDITION"
```

## Make the source archive

```sh
export source_zip="$work/Undertaking-Field-Edition-185fe5a6.zip"
python3 -B "$records/books/source_kit.py" --source "$FIELD_EDITION" --out "$source_zip"
shasum -a 256 "$source_zip"
```

The 2,686 source files share one checksum list inside the archive. It excludes generated books, the ROM, battery saves and fonts. For a full release test, start from the source ZIP and follow [Extract and verify](edition/SOURCE.md#extract-and-verify). Build the two volumes using the matching game checkout. The second volume reads the earlier campaign records from `acceptance/undertaking-hours`.

## Verify a rebuild

```sh
python3 -B "$FIELD_EDITION/manual.py"
python3 -B "$FIELD_EDITION/gazetteer.py"
python3 -B "$FIELD_EDITION/validate_print.py" first-shift
python3 -B "$FIELD_EDITION/validate_atlas.py"
python3 -B "$FIELD_EDITION/check_manual.py"
for check in first-shift-check gazetteer-check manual-usage-check
do
  cmp "$FIELD_EDITION/book/$check.json" "$records/books/checks/$check.json"
done
```

The comparisons are for an unchanged checkout in the reference environment. After editing, inspect the revised pages and run the relevant controller examples before recording new results. Rebuild [the player kit](../release/README.md#rebuild-the-player-kit) with both books.
