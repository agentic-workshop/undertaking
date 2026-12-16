# Deed battery comparison

The cold-start deed was the only route in Clock Edition `546c5bca` whose
entire 8 KiB battery image differed between PyBoy and Binjgb. PyBoy starts
with zeros. Binjgb starts with nonzero values throughout parts of SRAM. The
cartridge writes one save on this route and leaves the rest of SRAM at its
startup values. [Recorded check](result.json)

| Battery file offsets, inclusive | Contents | Differing bytes |
| --- | --- | ---: |
| `0x07E0–0x0FEF` | First slot padding after the payload | 2,057 |
| `0x0FFD–0x0FFF` | First slot padding after the header | 3 |
| `0x1000–0x1FFF` | Inactive second slot | 4,077 |

The 2,016-byte payload at `0x0000–0x07DF` and all 13 header bytes at
`0x0FF0–0x0FFC` match exactly in native SRAM, Binjgb SRAM and the Binjgb
export. The v7 CRC passes in each case. The second slot has no valid
header, so the cartridge restores the identical first slot in either case.
All 12 deed LCD captures match at their recorded frames.
[Cartridge save code](../../../../../mine/campaign/journal.c)

Run from the repository root with Python 3, PyBoy 2.9.0, Pillow and Node.js
(recorded with 25.9.0). Provide the Candidate H ROM, the delivered or linked
`Undertaking.html`, and the `deed/` directory from the native journey
recording or its extracted archive. The check boots each emulator without
inputs to measure its startup fill, then replays the deed from fresh SRAM.

```sh
python3 -B acceptance/undertaking-shift-clock/playtest/binding/deed/check.py \
  /path/to/undertaking.gbc /path/to/Undertaking.html /path/to/records/deed
```
