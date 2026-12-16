# Rerun the ONO-244 checks

Run from the repository root in a checkout containing the illustrated sources and
release pair. Set `PYTHON` to an interpreter with PyBoy 2.9.0, NumPy and Pillow.
The recorded environment used CPython 3.13.3, Node.js 25.9.0 and Playwright 1.66.0.
The browser commands also require `CHROMIUM` to name the local Chromium executable.
Use `-B` with assertions enabled. All generated evidence goes in a fresh directory.

## Cartridge and field

```sh
repo="$PWD"
hours="$repo/acceptance/undertaking-hours"
playtest="$repo/acceptance/undertaking-first-shift/playtest"
release="$playtest/../release"
rom="$release/undertaking.gbc"
qualification="$hours/qualification"
scratch=$(mktemp -d)
py="${PYTHON:-python3}"

(cd "$playtest" && shasum -a 256 -c SHA256SUMS)
"$py" -B "$playtest/check_release.py" > "$scratch/release-pair.json"
cmp "$scratch/release-pair.json" "$playtest/release-pair.json"

"$py" -B "$qualification/controls/baselines.py" verify
"$py" -B "$qualification/controls/baselines.py" extract "$scratch/controls"
reader_control="$scratch/controls/candidate06/undertaking.gbc"
field_control="$scratch/controls/candidate09/undertaking.gbc"
"$py" -B "$hours/journeys/archive.py" restore "$hours/journeys/journals.zip" "$scratch/signed-recordings"

"$py" -B "$qualification/pacing/replay.py" --rom "$rom" --out "$scratch/pacing" --strict
"$py" -B "$qualification/chord/replay.py" --rom "$rom" --out "$scratch/chord"
"$py" -B "$qualification/sky/replay.py" --baseline "$field_control" --rom "$rom" --out "$scratch/sky"
"$py" -B "$qualification/pulse/dense.py" --baseline "$field_control" --rom "$rom" --mine mine \
  --phases 24 --out "$scratch/dense/pulse.json"

trace="$qualification/pulse/original-gallery.json"
book="$scratch/signed-recordings/commission/book.sav"
runtime="$repo/SignalLostResearchStation/build/web/js"
"$py" -B "$qualification/pulse/check.py" --baseline "$field_control" --rom "$rom" \
  --trace "$trace" --book "$book" --runtime "$runtime" --phases 38 --output "$scratch/gallery-pulse.json"
"$py" -B "$qualification/pulse/hold.py" --baseline "$field_control" --rom "$rom" \
  --trace "$trace" --book "$book" --runtime "$runtime" --out "$scratch/hold.json"
```

For the 28-suite launcher, keep the illustrated linked build and paired volatile
ROM under `mine/build/campaign-hours`. Use the project's GBDK toolchain and
repeat the link target in the local checkout and in a clean source checkout
for the two-build comparison. The launcher compiles a standalone memory audit
probe with GBDK `lcc`. [Native qualification prerequisites](../../undertaking-hours/qualification/native/README.md)

```sh
make -C mine PYTHON="$py" campaign-hours-check
build="$repo/mine/build/campaign-hours"
cmp "$build/undertaking.gbc" "$rom"
cmp "$build/undertaking.noi" "$release/undertaking.noi"
shasum -a 256 "$build/undertaking.gbc" "$build/undertaking.noi" "$build/undertaking-volatile.gbc"
"$py" -B "$qualification/native/run.py" --baseline "$reader_control" --out "$scratch/native" --jobs 3
```

## Controller campaign and offline kit

```sh
mkdir "$scratch/linked"
cp "$release/undertaking.gbc" "$release/undertaking.noi" "$scratch/linked/"
(cd mine && node house/pack.mjs --campaign --hours \
  --input "$scratch/linked/undertaking.gbc" --output "$scratch/linked/Undertaking.html")

env PYTHON="$py" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
  sh "$hours/journeys/run.sh" "$scratch/recordings" "$rom"

"$py" -B "$playtest/compare_recordings.py" "$scratch/recordings.zip" \
  --illustrated-player "$scratch/linked/Undertaking.html" > "$scratch/comparison.json"

cp "$playtest/rebind.py" "$playtest/replay.cjs" "$playtest/browser_check.py" \
  "$playtest/campaign_check.py" "$scratch/"
"$py" -B "$scratch/rebind.py" --linked "$scratch/linked" \
  --evidence "$scratch/recordings.zip" --out "$scratch/kit"
"$py" -B "$scratch/rebind.py" --linked "$hours/release" \
  --evidence "$hours/journeys/journals.zip" --out "$scratch/signed-control"
(cd "$scratch/kit" && shasum -a 256 -c SHA256SUMS)

"$py" -B -m zipfile -e "$scratch/kit/Undertaking-Hours-Visual-185fe5a6.zip" "$scratch/extracted"
(cd "$scratch/extracted" && shasum -a 256 -c SHA256SUMS)
```

The binder emits a Binjgb report alongside each kit. It compares each screen with
the native RGB555 capture and independently verifies both signed v7 slots.
The prior archive uses the same published route names. The old and new stage
schedules are compared by `compare_recordings.py`, which also independently
replays the fresh deed on both editions and counts differing unsigned RAM bytes.

## Live offline checks

```sh
"$py" -B "$hours/fieldbook/check.py" "$scratch/visits" \
  --html "$scratch/extracted/PLAY.html" --rom "$rom" \
  --visits "$scratch/recordings/manifest.json" --chromium "$CHROMIUM"

mkdir "$scratch/decisions"
ln -s "$scratch/recordings" "$scratch/decisions/records"
env UTH="$scratch/decisions" JOURNAL="$scratch/extracted/JOURNAL.html" CHROMIUM="$CHROMIUM" \
  PYTHONPATH="$repo/mine/campaign:$repo/mine/tools/replay" \
  "$py" -B "$hours/companion/qa/check_decisions.py"

"$py" -B "$scratch/browser_check.py" --journal "$scratch/extracted/JOURNAL.html" \
  --comparison "$scratch/kit-binjgb.json" --records "$scratch/recordings" \
  --log "$scratch/handovers.jsonl" --chromium "$CHROMIUM" \
  --slug deed/deed --slug depths/pre-giant --slug protection-post/cato-interview \
  --slug market-exchange/local-offer

"$py" -B "$scratch/campaign_check.py" --edition "$scratch/extracted" \
  --records "$scratch/recordings" --report "$scratch/campaign.json" --chromium "$CHROMIUM"

"$py" -B "$scratch/rebind.py" --linked "$scratch/linked" \
  --evidence "$hours/journeys/journals.zip" --out "$scratch/rejected"
```

The last command should exit 1 with `Controller evidence belongs to another cartridge`.
The native runners emit detailed timings and captures. The archived summary keeps
verdicts and hashes from the recorded runs. Full logs and screenshots can be
regenerated in the new scratch directory.
