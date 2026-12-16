# Reproduce the Clock Edition

These steps read files and use emulators. They do not write to a cartridge. Run them from the project root. Keep each test in a new scratch directory. Use an environment with GBDK 4.5.0, a C compiler, Make, Node 25.9.0 and Python 3.13.3. The test runs use PyBoy 2.9.0, Pillow, NumPy and Python assertions. The two books have [additional typesetting requirements](books/SOURCE.md).

## Check the retained evidence

```sh
set -e
proof=acceptance/undertaking-shift-clock
py=${PYTHON:-python3}
work=$(mktemp -d)
(cd "$proof/release" && shasum -a 256 -c SHA256SUMS)
"$py" -B "$proof/verify.py" > "$work/verification.json"
cmp "$proof/release/verification.json" "$work/verification.json"
```

[The verifier](verify.py) checks the cartridge in the four HTML players, ZIP contents, book sources and report identities. It recomputes the controller archive hashes and counts, checks the 1,017 comparison records and joins the native, visual, input, browser and save results to this ROM. It also checks the earlier hardware receipt against its own cartridge. It does not rerun every emulator or infer physical gameplay from the records.

## Build and compare the cartridge

Set `GBDK_HOME` to the directory containing `bin/lcc`. For an isolated build use a clean copy of the sources. The smaller cartridge source ZIP in [release](release/README.md) has its own build instructions.

```sh
make -C mine -j4 PYTHON="$py" campaign-hours-check
build=mine/build/campaign-hours
rom="$PWD/$build/undertaking.gbc"
for file in undertaking.gbc undertaking.noi link.json
do
  cmp "$build/$file" "$proof/release/$file"
done
```

The signed Classic and Trial control comparisons use the source and compressor described in the [earlier linker notes](../undertaking-hours/link/README.md). The original HTML pack used Node 24.24.0 with zlib 1.4-02826db. Matching that tool pair, the control ROMs and HTML players reproduced byte for byte. The current Hours-only change affects the valid last-quarter deposit quote.

## Play and measure

1. Follow [the native commands](playtest/native/README.md) for the 28 suites. Pass the original reader ROM as the comparison. Compare the [opening witness](playtest/native/steam.json) as well as the suite verdict.
2. Run the [continuous, repeated and simultaneous input tests](playtest/timing/README.md), then check the [live sky](dial/pit/README.md) against `acceptance/undertaking-first-shift/release/undertaking.gbc`. The original field control and the approved First Shift comparison answer different questions.
3. Verify the [full screen layout](dial/layout/README.md), [recorded and isolated faces](dial/sequence/README.md), [short drum](dial/drum/README.md), the [Well](art/appearances/README.md), [Hiring Hall](art/gallery/README.md) and [motion clips](art/motion/README.md).
4. Run the [worked campaign](playtest/first-shift/README.md), [supplementary lessons](playtest/lessons/README.md), [paid-work transfer](playtest/first-shift/paid-work/README.md) and [cartridge interchange](playtest/journals/README.md). Repeat the [decisions](controls/decisions/README.md), [button prompts](controls/footer/README.md), [field feedback](controls/field/README.md) and [bell](controls/sound/README.md).
5. Regenerate the [100 journeys](playtest/journeys/README.md). Or use the retained `playtest/journeys/clock-recordings.zip` for the [binding step](playtest/binding/README.md). Keep the new linked player with the matching symbols. Replay both the raw [deed battery](playtest/binding/deed/README.md) and the visual archive.

```sh
"$py" -B "$proof/dial/archive.py" > "$work/dial.json"
cmp "$work/dial.json" "$proof/dial/archive.json"
```

## Rebuild the books and portable player

Restore the [editable books](books/README.md). Run the [lesson builder](playtest/lessons-offline/README.md) and then [the package builder and browser checks](release/kit/README.md). The browser check uses an isolated, offline Chromium profile. Compare the final ZIP with [the inventory](release/bundle.json). The [combined verification](release/verification.json) records the hashes of the two PDFs, the source archive, the controller archive and the player kit.
