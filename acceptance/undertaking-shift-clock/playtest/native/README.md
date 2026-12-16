# Native shift-clock qualification

Run from the repository root with the linked Hours build in `mine/build/campaign-hours`. Use Python with PyBoy, NumPy and Pillow, plus Node.js and GBDK `lcc`. The memory suite requires the standard ROM, its symbols and link map, and the matching volatile ROM.

```sh
py="${PYTHON:-python3}"
scratch=$(mktemp -d)
controls=acceptance/undertaking-hours/qualification/controls
native=acceptance/undertaking-shift-clock/playtest/native

"$py" -B "$controls/baselines.py" verify
"$py" -B "$controls/baselines.py" extract "$scratch/controls"
env -u PYTHONOPTIMIZE OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
  "$py" -B "$native/run.py" --jobs 4 --out "$scratch/native" \
  --baseline "$scratch/controls/candidate06/undertaking.gbc"
```

The full run requires the reader baseline and runs all 28 suites. Its summary identifies the linked inputs by SHA-256 and records an exit status and log for each suite. The launcher also accepts individual suite names and `--list`. The [original launcher and coverage notes](../../../undertaking-hours/qualification/native/README.md) describe the underlying checks.

- **Science** checks the same 24 patents, prerequisite route, returned focus and unchanged body text. The focused footer must change from `A Read` on Study notes to `A Open` on the Haulage link.
- **Recovery links** replay the original pad to the cold bunker. The expected state fixes shift, quarter, both purses, coal, ore sales, rig damage and the ore below the rig. The field entry allows tick 655 or 656 because the fixed pad schedule crosses a rendering boundary. The route checks that the field remains stopped through the jobs, coal order and context links, then verifies the same pad repairs the rig and restores extraction.
- **Reader** checks all 323 public leaves, six revealed leaves, bookmarks, controls and sprite limits. It decodes the four restored faces from the cartridge art source and independently constructs the visible journal clock from the shift, quarter and source patterns. The contextual Manual comparison checks the whole native frame against the archived baseline with the expected changes to heading position, focus marks, scroll rail, footer and clock.
- **Settlement** checks that a second Pit Union audience shows its cooldown and returns with the same focus and accounts. Only Back is available during the cooldown.
- **Colliery** checks that the unaffordable joint restoration keeps the amount due, Back and a working Find work link. Cancelling the quote and visiting the work orders both return to the selected service order with the clock, debt and pit state intact. The rest of the replay still funds, signs and verifies the restoration.
- **Opening** reuses every button on the original cold-recovery route. The old frame 20,020 now falls inside the boiler calculation at tick 756. The simulation clears supply before allocating it again. The original checks run on the preceding display frame. An extra check requires eight steam on either side of the calculation, 23 ore left after cutting and identical steam gauge pixels on frames 20,019, 20,020 and 20,024. The test retains the intermediate reading in its report.

The adapters reuse the earlier suites in memory and verify their source anchors before applying the edition changes. The results describe the emulated CGB cartridge.

The [release record](summary.json) keeps the input digests and 28 exit statuses. The [steam witness](steam.json) records the LCD meter and machine state across three samples. The launcher writes the local commands and full logs into the selected output directory.
