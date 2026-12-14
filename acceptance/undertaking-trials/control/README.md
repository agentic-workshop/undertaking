# The signed control

The trial starts from the signed local commit `3306184f992f38a0ff367ba1a8791cecce66e9d3` on `codex/r8-two-mine-economy`. Its cartridge is [Pit Books 6de07564](../../undertaking-pit-books/release/README.md). The signature was checked over the commit object with OpenSSH. The reference for the earlier R8 playthrough is [The Surveyors](../../undertaking-survey/README.md). The Linux and macOS compilers produce different bytes for R8. All comparisons here use the same macOS tools.

## Rebuilding

Use GBDK 4.5.0, Node 22.24.0 and Python 3.13 on macOS arm64. Set `GBDK_HOME` to the unpacked toolchain if it is outside the ModRetro default. Run from the repository root.

```sh
make -C mine campaign-player
make -C mine campaign-trial
python3 -B acceptance/undertaking-trials/control/rebuild.py
```

The [comparison](rebuild.py) exports only the required trees at the signed commit and copies current source files to an independent empty tree. It leaves the current checkout and Git references in place. It builds the signed edition once and the working sources twice. It checks the normal products again after the opt-in link and compares the two fresh sets with the working builds. The [receipt](rebuild.json) lists byte counts, hashes and the exact source input differences.

All seven signed products reproduce the archived hashes. The new sources with the switches compiled out reproduce the signed battery and volatile images, symbols, HTML, atlas and ink manifest. The source fingerprints in `codex.json` change. The comparison removes just those input fingerprints, checks them against the respective source trees, and requires identity of the complete remaining manifest including every leaf and generated stream.

## Conditions

| Bit | Rule | Economic comparison |
| ---: | --- | --- |
| 1 | Exchange bids | Four raw or sixteen finished units per band above normal supply. A split lot must settle for the same total. |
| 2 | Chapel dues | A first paid visit costs one Tonic per offering. Later visits cost up to two in the playable trial. |
| 4 | Idle holdings | An open ward pays upkeep on blocks beyond three out of its own rent, capped at $2 per shift. A successful standing batch waives the fee. |
| 8 | Long seams | Add up to half the remaining ore to new shallow faces once. Slow mature production after a pit's first sale. |
| 16 | East permits | An eligible signatory may grant one named steward a $23 gallery. An unsigned permission has no spending effect. |

Selecting no rules gives a v6 control with the original economy. Selecting all five gives mask 31. A new or imported House starts on the terms screen. An import retains the original mine stock. The [controller proof](../charter/README.md) checks all 32 settings against one another and against the v5 control. Trial browser storage stays separate from the original. The [battery checks](../journal/README.md) measure the cost of the extra fields. The trial clock and upkeep caps were chosen after [six comparisons](../council/README.md).
