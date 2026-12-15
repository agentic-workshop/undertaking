# Hours qualification baselines

[comparison-roms.zip](comparison-roms.zip) holds the two historical House of Hours
cartridges used as regression controls. Use these files only as baselines in
local qualification. Each ROM has its matching `undertaking.noi` symbol file.

| Control | Qualification use | ROM SHA-256 |
| --- | --- | --- |
| Candidate 06 | Native Manual reader before the scrollbar change | `dce184ffada2a29cd2bea30495e0737842a6a6066fe505521f3b2684429fe80f` |
| Candidate 09 | Sky and field controls before the VBlank direction sampler | `2aee0694c6c21b2b1744412b5a5b05eceda72eddf9f735134c61f5a8d5c8d704` |

## Run the comparisons

Run from the repository root with PyBoy 2.9, NumPy and Pillow installed in the
Python environment. The gallery checks also use Node.js and the local Binjgb
runtime in the historical project directory.

Build a current Hours candidate with `make -C mine campaign-hours-rom` using the
[GBDK toolchain](../../../../mine/README.md). Keep the generated
`mine/build/campaign-hours` directory available to the shared replay drivers.

```sh
hours=acceptance/undertaking-hours
qualification="$hours/qualification"
scratch=$(mktemp -d)
rom=mine/build/campaign-hours/undertaking.gbc

python3 -B "$qualification/controls/baselines.py" verify
python3 -B "$qualification/controls/baselines.py" extract "$scratch/controls"
reader_baseline="$scratch/controls/candidate06/undertaking.gbc"
field_baseline="$scratch/controls/candidate09/undertaking.gbc"

python3 -B "$qualification/native/run.py" \
  --baseline "$reader_baseline" --out "$scratch/reader" flow/reader
python3 -B "$qualification/sky/replay.py" \
  --baseline "$field_baseline" --rom "$rom" --out "$scratch/sky"
python3 -B "$qualification/pulse/dense.py" \
  --baseline "$field_baseline" --rom "$rom" --mine mine --phases 24 \
  --out "$scratch/dense/pulse.json"
```

The release sweep and continuous hold use the original pre-fix gallery trace
and its parent commission battery. Restore the battery from the journey archive.

```sh
python3 -B "$hours/journeys/archive.py" restore \
  "$hours/journeys/journals.zip" "$scratch/journeys"
trace="$qualification/pulse/original-gallery.json"
book="$scratch/journeys/commission/book.sav"
runtime=SignalLostResearchStation/build/web/js

python3 -B "$qualification/pulse/check.py" \
  --baseline "$field_baseline" --rom "$rom" --trace "$trace" --book "$book" \
  --runtime "$runtime" --phases 38 --output "$scratch/gallery-pulse.json"
python3 -B "$qualification/pulse/hold.py" \
  --baseline "$field_baseline" --rom "$rom" --trace "$trace" --book "$book" \
  --runtime "$runtime" --out "$scratch/hold.json"
```

See the [reader](../native/README.md), [sky](../sky/README.md) and
[direction](../pulse/README.md) qualification records for their measures and
historical results. Baseline misses in the direction sweeps are expected. The
results measure behavior in emulation.

## Recreate the ZIP

Use the extracted controls or the exact original link outputs to create a new
archive. The Python standard library tool checks all four SHA-256 digests and
writes DEFLATE members in a fixed order with a 1980-01-01 timestamp. Extraction
verifies every member before creating the destination.

```sh
python3 -B "$qualification/controls/baselines.py" pack \
  --candidate06 "$scratch/controls/candidate06" \
  --candidate09 "$scratch/controls/candidate09" \
  --archive "$scratch/comparison-roms.zip"
```
