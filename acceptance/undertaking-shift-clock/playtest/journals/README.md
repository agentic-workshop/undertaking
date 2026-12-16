# ONO-250 cartridge journal interchange

PyBoy 2.9.0 passed 444 four-frame controller presses using First Shift `185fe5a6`, Clock Edition `546c5bca`, and its no-SRAM variant `69924367`. Each cartridge used its linked symbols. [ROM and fixture hashes, pad inputs, LCD hashes, state observations and slot records](observed.json)

| Journal | Restored House | Mine state and holdings |
| --- | --- | --- |
| Miss Finch appointment | `51A7`, Shift 2 +2/4, $12 House cash | Miss Finch in the Nine Bells seat, $28 pit cash, mine tick 149 and eight ore sold |
| Bakehouse | `51A7`, Shift 16 +1/4, $100 House cash | Nine Bells and Red Abbey owned, with 66 and nine ore sold respectively |
| Before the rite | `51A7`, Shift 33 +3/4, $115 House cash | Mount Orra, 27 crisis shifts remaining, three counted wards, Glass, Coil and Seal still held |

Both editions produced the same complete 8 KiB battery for each case. The opposite edition cold-booted through **Resume the House** and saved again. The resulting payload matched every byte of the latest offered payload, including both mines where owned. The save preserved the entire previously signed slot and wrote the other slot with the next sequence and a valid CRC. Both directions also produced the same complete 8 KiB battery after the second save.

The fallback test changed one payload byte in the newest Shift 33 record in memory. Both editions detected the bad CRC and restored the intact Shift 32 +2/4 journal at Saint Orra with $133 and no active countdown. A new signature replaced the damaged slot and preserved the older slot byte for byte.

Clock tested new play from the archived Shift 2 House using **Replay seed** (`51A7`) and **Ride to a new frontier** (`61A7`). A and B each cancelled the replacement review while its default **Cancel** was selected. The entire battery matched the starting copy, and a separate cold boot still restored Shift 2. Down, A signed the replacement. First Shift then cold-loaded the correct Shift 0 House with $0 and a vacant Nine Bells seat. The old slot remained intact after the write.

The no-SRAM variant saved a Shift 1 bookmark, opened a same-seed replacement review and cancelled with A, then restored the original bookmark. It signed a changed-seed replacement and restored the new bookmark in the same session. A separate cold boot had no bookmark. The run emitted zero battery bytes.

## Reproduce

Use Python 3 with PyBoy 2.9.0 and Pillow. Run from the repository root. The Clock symbols file and the volatile ROM must be beside the Clock ROM. Use `--volatile` to provide the no-SRAM image from a different directory. The script verifies that the volatile image differs only in cartridge header fields. The ROM hash defaults to this edition.

```sh
scratch=$(mktemp -d)
python3 -B acceptance/undertaking-shift-clock/playtest/journals/check.py \
  --clock mine/build/campaign-hours/undertaking.gbc \
  --scratch "$scratch" > "$scratch/observed.json"
cmp "$scratch/observed.json" acceptance/undertaking-shift-clock/playtest/journals/observed.json
```

The script reads only the archived practice journals and works on in-memory battery copies. The harness reads live memory for assertions and drives the game with controller input. The scratch directory holds temporary copies of the volatile ROM and symbols. In the report, mine observations list seed, pit cash, field tick and ore sold. Slot numbers are zero-based. Physical cartridge wear, power loss during a write and browser storage lie outside this check.
