# ONO-191 · Machinery in the mine map

The House of Hours renderer kept all 16 paid yard turret bodies visible at 1× and 3×. The native registry reached 24 machines after five additional gallery placements. A passing wagon left the staffed drill visible on both lenses. [Native replay results](results.json) · [Signed predecessor failures](../crowding/README.md)

| Check | Native LCD and map result |
| --- | --- |
| Sixteen yard turrets | All 16 use the same compact background cut with the correct facing. Panning at 3× visits all 16 full bodies. No turret body occupies OAM. |
| Twenty-four registered machines | All five additional gallery turrets appear at both scales. Captured frames peak at 17 total objects and three per scanline. |
| Paid post transfer | The Crew Register removes the starter drill's posted hand and assigns the same hand to the first tower. The tower's 1× cut and 3× inlay change. Its neighbouring vacancy keeps the empty recess. |
| Drill retirement | After the last outstanding cart finishes, a normal pad sale lowers the machine count to 23. Both lenses show the released drill cell. The staffed tower keeps its figure across machine registry compaction. |
| Rail shared by cart and drill | The 1× frame retains 61 of 64 pixels. Three foreground wagon pixels show through the machine's uninked areas. The 3× image retains 411 of 576 pixels. The upper six drill tiles remain byte-identical and all three lower tiles restore when the wagon clears the pad. |
| Loaded coal crossing | The 1× cart uses the filled wagon and leaves seven soot-coloured pixels. The 3× cart marks its cargo in iron ink on the lower lane and retains the upper six machine tiles. |
| Shaft cable | The upper middle tile resolves to the native cable pattern while the cage is below. This test rejected the older candidate where the VRAM bank selector also marked rich freight. |

The 1× machine cuts occupy existing signed BG tile space in bank 0. The 3× composer leases from the original 350 slots and adds the wagons and paid hands within the existing detail atlas. The tested link used 16,180 of 16,384 bytes in ROM bank 1 and 15,835 in bank 7. The generated Hours atlas contained 1,978 of 2,016 available BG patterns and 382 OBJ patterns. The renderer adds no fixed WRAM allocation. Native replay's lowest sampled stack pointer was `0xDEA7`. The v5/v6 exporter output matched checkout `3902f10` byte for byte. The host zoom renderer fixture passed 74 latches, 24 overlapping cells and 82 bank-1 uploads.

## Reproduce

Run the probe with PyBoy 2.9 and Pillow against an Hours source tree and its matching `build/campaign-hours/undertaking.gbc` and `.noi` files.

```sh
python3 -B acceptance/undertaking-hours/machines/replay.py \
  --mine mine --out /tmp/undertaking-machines-replay
```

The dense run boots normally from deed `51A7`. It seeds the till with $500 in emulator memory to eliminate repeated wage work and deposits. Machine orders, lighting, excavation, paid post transfer and retirement use the pad. The probe zeroes the retired drill's remaining seam stock, then lets outstanding freight clear normally. The crossing run writes a controlled three-position gallery and cart fixture to simulation memory and runs the live compositor. The tile map, VRAM and OAM stay under cartridge control in both runs.

The retained replay used a scratch relink of the first integrated candidate with the corrected machinery and renderer objects from this checkout. Results record the replay ROM and symbol hashes, pad frames, machine state, pattern bytes, OAM and native LCD pixel comparisons. These are emulator observations.

[Dense yard at 1×](surface/yard-dense-1x.png) · [Full roster at 3×](surface/24-positions-3x.png) · [Staffed tower at 3×](surface/post-moved-3x.png) · [Passing wagon at 3×](gallery/drill-passing-3x.png)
