# House of Hours native qualification

The launcher runs the existing controller and cartridge replay scripts in PyBoy. The suites check opening and recovery, House and mine navigation, settlement, research, audio, memory, and dense scenes with machinery, workers and beasts. Some probes seed controlled states in emulator memory. The results describe the emulated CGB cartridge.

Use the Python environment with PyBoy 2.9, Pillow and NumPy. Keep the linked `mine/build/campaign-hours` directory with its generated files. The memory audit uses the paired no-SRAM ROM and GBDK `lcc` to compile its standalone size probe. Set `GBDK_HOME`, put `lcc` on `PATH`, or pass `--lcc` when running that suite. The launcher uses the existing linked game throughout.

```sh
python3 -B acceptance/undertaking-hours/qualification/native/run.py --list
python3 -B acceptance/undertaking-hours/qualification/native/run.py \
  --out "$(mktemp -d)" navigation field opening/recovery_links
python3 -B acceptance/undertaking-hours/qualification/native/run.py \
  --out "$(mktemp -d)" --jobs 3 --baseline "$BASELINE_ROM"
```

Omit suite names to run the full set. The reader comparison needs a separate original Hours ROM with its adjacent `.noi`. The full run reports a skip when `--baseline` is omitted. Each suite keeps its evidence in its own subdirectory and logs its exact command and output under `logs/`. `summary.json` records the ROM and symbol digests, every verdict and exit status. Any failure or change to the linked build files makes the launcher exit nonzero. Choose an empty directory for every run.

The journal round-trip remains in [journal](../../journal/README.md) with its generated maximum-state fixtures. Separate records cover [contextual help](../../help_checks/README.md), [host qualification](../host/README.md), [timing](../pacing/README.md), [lens](../lens/README.md) and [browser parity](../player/README.md).

## Earlier integration

All 27 suites passed in PyBoy 2.9.0 against candidate `32b2bad1462d7dfd94161c53be6280bdad388e18b9b036e50aa5fd6c2a74dd1a`, across one full run and a targeted repeat. In the first run, settlement and last bell stopped at a shared note-book assertion that expected one line of text. The cartridge showed the expected $37 return and three shifts to collect in two separately selectable rows. Both suites passed on the same ROM after the assertion was updated to check both rows.

The reader passed 323 public leaves, six revealed leaves and the contextual Manual return against baseline `dce184ffada2a29cd2bea30495e0737842a6a6066fe505521f3b2684429fe80f`. The memory audit measured 643 free fixed ROM bytes and 29 free fixed WRAM bytes. Battery and no-SRAM routes both kept at least 542 bytes of sampled stack margin. The two crowded frames with 24 machines used 16 sprites and seven per scanline at 1x, and 25 sprites and eight per scanline at 3x.

## Cartridge 86c5c497

The complete [28-suite report](../final/native.json) shows no skips, failures or changed inputs. It retains the suite name, exit code, interpreter versions and input identities. Local command paths and log destinations are omitted. The full command in this document regenerates them. Extract the [comparison cartridges](../controls/README.md) first and use candidate 06 as `BASELINE_ROM`.

[Memory and stack](../final/memory.json) now have 560 bytes of fixed ROM and 28 bytes of fixed WRAM free. The lower of the two sampled margins is 541 bytes. The [reader pass](../final/reader.json) covered 323 public leaves across 141 entries and six revealed leaves. The [crowd run](../final/density/results.json) repeated both lenses with 24 machines, two giants, a third creature, a cart and crew. A separate [controller-only visit](../../journeys/depths/README.md) includes a fourth-wave giant without a seeded encounter.
