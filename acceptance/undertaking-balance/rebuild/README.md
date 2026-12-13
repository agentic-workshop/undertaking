# ONO-147 · Reproducing The Surveyors

The stock R8 source produced `b9ea36a2` on both macOS architectures. Recompiling ten affected objects with the official Linux x86-64 GBDK 4.5.0 SDK and linking with that SDK reproduced the released `ce9aaf07` cartridge, volatile cartridge and symbols byte for byte. The verified rebuild used clean macOS objects for the remaining files.

[Rebuild results and exact SHA-256 values](results.json) · [Release manifest](../../undertaking-survey/release/ce9aaf07/checks/rebuild.json) · [Released ROM](../../undertaking-survey/release/ce9aaf07/undertaking.gbc) · [Released symbols](../../undertaking-survey/release/ce9aaf07/undertaking.noi)

## What changed the bytes

All 276 manifest inputs matched stock revision `f70fa077efb3a06794d846ba279b871b59012aa1`. The clean build used tracked `mine/`, `references/` and the browser emulator files under `SignalLostResearchStation/build/web/js/`. GNU Make 3.81 and 4.4.1 emitted the same build commands. The generated atlas, codex and ink matched the release.

Both GBDK distributions report SDCC `4.5.1 #15267`. Their generated instructions differ. On macOS, banks 15, 27, 30 and 34 grew by 21, 17, 21 and 47 bytes respectively. Those changes moved symbols and call targets. The four Linux-compiled objects restored the full symbol file and reduced the ROM difference from 13,293 to 83 bytes. Six more objects accounted for the same-length instruction differences and the resulting checksum change.

The offline player differed only in the compressed skyline PNG. Its decompressed bytes matched. Homebrew Node 25.9.0 used system zlib 1.2.12. The official Node 22.24.0 distribution with bundled zlib `1.4-02826db` reproduced the released HTML from the rebuilt ROM. All seven products matched the release manifest.

## Check a build

From the repository root, pass the folder containing the seven products. The checker reports missing or mismatched files and returns a nonzero status on failure. It reads the committed manifest and needs only Python.

```sh
python3 acceptance/undertaking-balance/rebuild/verify.py /path/to/build/campaign
```

## Controller replay

PyBoy 2.9.0 ran the same 51A7 tape on `ce9aaf07` and `b9ea36a2`. The run used 434 gestures over 32,746 frames. All 89 checkpoint records and LCD captures matched. All three signed saves, at shifts 11, 22 and 24, matched byte for byte. The route reached the Warden ending at shift 27. The [tape](../pad/pad.tsv), [release replay ledger](../pad/ledger.json) and [save files](../pad/visits/) retain the route evidence. This replay covers that route through both images.

```sh
python3 acceptance/undertaking-balance/pad/replay.py
python3 acceptance/undertaking-balance/pad/replay.py --compare /path/to/macos/undertaking.gbc
```

Use PyBoy 2.9.0 and place the matching macOS `.noi` beside its `.gbc` for the second command. Check both hashes against [the recorded result](results.json).

The Codex specimen probe launches a separate compiler. Its Make recipe now passes the resolved `GBDK_HOME` to that subprocess even when the SDK came from the Makefile default. The PNG proof check also needs the release compressor. The official Node 22.24.0 package passed all twelve source proofs and seventeen expected rejections.

## macOS qualification

The packed journal test keeps `-fpack-struct=1`. On Darwin, [`quality.mk`](../../../mine/campaign/quality.mk) passes `-Wl,-no_fixup_chains` to the default Apple linker so it can link the host test's intentionally unaligned pointers. The linker warns about their alignment and the journal test passes, including 65,536 starter surveys, 3,545 torn-write prefixes and 16 mixed-version imports.

[`qualify.py`](../../../mine/campaign/qualify.py) puts its campaign directory first on the import path before loading `playtest`. A fresh spawned worker imported the campaign harness and resolved the campaign suite with the older mine replay directory first on the inherited path.
