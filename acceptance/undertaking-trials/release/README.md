# Local cartridge and offline kit

[Get the kit](Undertaking-Trials-4367a4aa.zip) · [Read the controls](START-HERE.txt) · [Open a decision](Saved-shifts.html) · [Full campaign](Undertaking.html) · [Interactive accounts](Accounts.html)

The [cartridge ROM](Undertaking-Trials-4367a4aa.gbc) and [symbols](Undertaking-Trials-4367a4aa.noi) have a distinct basename to keep emulator saves separate. The ROM SHA-256 is `4367a4aabe71d3d2dd140d6906c7fe9ee9501e10511c1135f1cc4172f8384924`. Both players embed this same image. The full campaign uses private trial storage. The decision picker uses a fresh, memory-only copy. Its 16 routes start from 14 different save files. Greyfriar and Glassworks each offer two decisions from one journal.

The ZIP includes the two players, the Accounts book, ROM, symbols, all 14 batteries, a short guide and its own SHA-256 manifest. The [external checksums](SHA256SUMS) include the ZIP itself.

## Verify or reproduce

From the repository root with Python 3.10 or newer, run the first command to check the published files, the two embedded ROMs, per-slot checksums and byte-for-byte archive membership. It uses local files and does not need an emulator or a connected cartridge.

```sh
python3 -B acceptance/undertaking-trials/release/kit.py
```

After the [build checks](../qa/README.md), the following commands assemble a new kit in a temporary directory. The same Python and zlib distribution should also reproduce the compressed ZIP bytes.

```sh
out=$(mktemp -d)
r=acceptance/undertaking-trials/release
python3 -B "$r/kit.py" --assemble "$out"
cmp "$r/Undertaking-Trials-4367a4aa.zip" "$out/Undertaking-Trials-4367a4aa.zip"
python3 -B -m zipfile -e "$out/Undertaking-Trials-4367a4aa.zip" "$out/unpacked"
python3 -B "$r/accounts/check.py" --kit "$out/unpacked"
```

The extracted kit passed the [paired route and touch checks](visits/browser.json), the [campaign checks](../player/browser.json), all [four endings](../player/endings.json) and the [interactive accounts checks](accounts/browser.json). The measured controller and browser limits are listed with the [qualification](../qa/README.md). Player 01 and the hosted edition have not been changed.
