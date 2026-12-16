# Dove Relay and cold-boiler illustrations

The replay uses the **Four ore sold** and **Back from town** journals signed by the primary 51A7 replay. All gameplay uses the cartridge pad. The [observations](observed.json) identify the linked ROM, starting journals, pad inputs and four native 160 × 144 captures.

| Guide page | Source paths beneath `training/` | Checked against the captions |
| --- | --- | --- |
| 46 | `third/ferry/corda-quote.png` and `third/ferry/coats-next-clue.png` | Corda is ready to sign at Dove Relay for $2 and one quarter. After his testimony, Iron Depot is the next destination. Bring $3 and one Salt. |
| 64 | `fourth/recovery/bunker-empty.png` and `fourth/recovery/steam-back.png` | Both drills are in good condition and still have ore. The empty bunker has no steam. Four sacks cost $12. After relighting, the field HUD reads 8/6 and the bunker retains three sacks. |

Run from the repository root with PyBoy 2.9.0 and the ROM’s linked `.noi` beside it. The output directory must be new.

```sh
python3 -B acceptance/undertaking-shift-clock/playtest/first-shift/detours/replay.py \
  --rom /path/to/undertaking.gbc --checkpoints /path/to/primary-walk/checkpoints \
  --out /path/to/new-directory
```
