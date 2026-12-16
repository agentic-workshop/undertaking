# Linked clock drum

Undertaking Clock Edition `546c5bca` passed all 400 fast drum cases. For every count from 0 through 99 and each quarter from 0/4 through 3/4, the linked one-tile update, the linked full renderer, and the independent 24×24 reference agreed across all nine tiles. The full renderer also passed 32 cases at counts 100, 101, 999, 1000, 9999, 10000, 23478, and 65535.

The live bell selects the one-tile update for counts 1 through 99. Count 0 has a valid table entry, which the fixture calls directly because 0 is the live dirty flag's clean value. Live redraws at 0 and 100 or higher select the full drum.

The fixture calls the linked routines through the cartridge's bank trampoline in headless PyBoy. It runs the full renderer in work RAM and applies each fast update to the preceding face in CGB VRAM. It also reads the table addresses from the linked instructions and checks the raw ROM bytes against the [sequence pixel reference](../sequence/verify.py). A one-bit change in a temporary copy of slot 99 was rejected.

| Linked table | ROM bank and CPU address | File offset | Size |
| --- | --- | --- | ---: |
| 100 fast tiles | `6E:402D` | `0x1B802D` | 1,600 bytes |
| Four quarter faces | `6E:466D` | `0x1B866D` | 576 bytes |
| Ten glyphs | `6E:48AD` | `0x1B88AD` | 50 bytes |

The [report](report.json) gives the ROM and symbol hashes, aggregate face hashes, and a face hash for each quarter at the decimal boundaries. Run with Python and PyBoy 2.9.0. Use the matching `.noi` beside the ROM or pass it with `--noi`.

```sh
python3 -B acceptance/undertaking-shift-clock/dial/drum/verify.py \
  --rom "$HOURS_ROM" --out "$REPORT_JSON"
```
