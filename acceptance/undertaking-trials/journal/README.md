# Trial journals

ONO-164 adds v6 saves in the Trial edition. A v6 record has the 1,008-byte v5 prefix, five Trial bytes, and the original mine stream. Trial reads v4's 912-byte prefix and v5's 1,008-byte prefix with their respective checksums. Restoring either starts the Trial fields at zero and opens the terms page once for that load. The first explicit save writes the alternate slot.

The Trial payload bound is 3,998 of 4,080 bytes in each of two 4 KiB slots. The no-RAM bookmark at maximum capacity uses exactly 6,176 bytes across WRAM banks 6 and 7. The Classic journal object matched its counterpart at `3306184` byte for byte when compiled with GBDK and SDCC 4.5.1.

## Reproduce

Run from the project root with the packed host compiler and a built Trial ROM pair. The scripts read the archived saves and test with disposable copies.

```sh
fixtures=$(mktemp -d)
sh acceptance/undertaking-trials/journal/host.sh "$fixtures"
replay="$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/pyboy-venv/bin/python"
"$replay" -B acceptance/undertaking-trials/journal/native.py \
  --rom mine/build/campaign-trial/undertaking.gbc \
  --volatile mine/build/campaign-trial/undertaking-volatile.gbc \
  --fixtures "$fixtures"
```

- Host tests imported two paired R8 journals and a v4 fixture with the original checksum format. They rejected 2,378 torn write prefixes, a flipped Trial byte, and 1,222 malformed Trial byte values with correct checksums. They checked fallback and failed-write isolation, v6 round trips, overflow and sequence rollover in the original Classic suite, and Classic rejection of a v6-only copy.
- The full three-pit fixture restored all 72 machines and the paid Chapel and permit states from a 3,539-byte v6 payload.
- The PyBoy replay used battery ROM `4367a4aabe71d3d2dd140d6906c7fe9ee9501e10511c1135f1cc4172f8384924` and no-RAM ROM `c6c09bf454d45f0d126fdf0596656b66147c319ce62b91a4e0b3da233c67d04b`. It selected terms for a cold R8 import using the pad, retained the older slot, and cold-resumed the v6 save with the same holdings and terms. The temporary bookmark replay seeded the full three-pit fixture, then used the game's save and restore controls to verify both spans through the final byte and loss on a cold boot.
