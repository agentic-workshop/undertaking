# Bind the Clock Edition offline player

The binder takes the linked Clock Edition cartridge and the matching
[100 native journeys](../journeys/README.md). It writes `PLAY.html` with 16
guided visits and 16 downloadable v7 saves, `JOURNAL.html` with 100 histories
and 11 decision pairs, and the standalone `Undertaking.html` campaign.
The journal opens a real emulator at any captured screen. It checks the live
LCD and pauses there before the player takes over. The guided visits and
journal play in sandboxed frames that keep each visit's changes in memory.
The campaign uses its own storage key, scoped to the exact ROM hash.

Run from the repository root. Set `PYTHON` to Python with PyBoy 2.9.0, NumPy
and Pillow. Keep Python assertions enabled. Use Node.js 25.9.0 or the version
used for the recorded build. Supply absolute paths to the ROM and its adjacent
`.noi` from the same link.

```sh
py=${PYTHON:-python3}
root="$PWD"
clock="$root/acceptance/undertaking-shift-clock/playtest"
rom=/absolute/path/to/undertaking.gbc
work=$(mktemp -d)
mkdir "$work/linked"
ln -s "$rom" "$work/linked/undertaking.gbc"
ln -s "${rom%.gbc}.noi" "$work/linked/undertaking.noi"
(cd "$root/mine" && node house/pack.mjs --campaign --hours \
  --input "$work/linked/undertaking.gbc" --output "$work/linked/Undertaking.html")

env PYTHON="$py" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
  sh "$clock/journeys/run.sh" "$work/routes" "$rom"

env TMPDIR="$work" "$py" -B "$clock/binding/bind.py" --linked "$work/linked" \
  --evidence "$work/routes.zip" --out "$work/edition"
(cd "$work/edition" && shasum -a 256 -c SHA256SUMS)
```

A verified route ZIP can replace `"$work/routes.zip"`. The binder checks the
ROM and symbols hashes, signed Hours economic action sequences, and archived
v7 signatures before replay. It compares each native PNG to the bundled
Binjgb LCD at five bits per channel. The replay preserves the controller
boundary even when the browser presents the LCD one frame earlier or later.
Each route independently checks the signed slots in emulator RAM and in the
record observed at export. See `edition-binjgb.json` beside the output folder
for the per-screen offsets and save verdicts. `edition/REPLAY.json` gives the
counts and source hashes for the release.

An archive recorded under a different ROM or symbol file is rejected before
emulator replay. To test that check, repeat the binding command with a fresh
output directory and `acceptance/undertaking-hours/journeys/journals.zip` as
the archive. Expect exit status 1 and `Controller evidence belongs to another cartridge`.

## Clock Edition results

The [binding receipt](REPLAY.json) records 100 histories. Every one of the 1,017 screens matched. [Per-screen comparisons](cross-core.json) show one offset of −1 LCD frame on the second Empty Chair trial. All signed records match at capture and export. The [deed battery](deed/README.md) retains each emulator's cold fill outside its single signed record.
