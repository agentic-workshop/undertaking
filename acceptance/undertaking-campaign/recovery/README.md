# ONO-080 · One missing save byte

SameBoy runs the battery-backed cartridge on a CGB-E. The player signs the deed for seed `51A7`, waits three shifts and saves. Five fresh runs open that same journal, work three more shifts, and try to save again. Each run ends with a cold boot from the exact 8 KiB battery image that the emulator returned.

| Second save | SRAM address | Intended → retained byte | On-screen result | Shift after reboot |
| --- | --- | --- | --- | --- |
| Normal | — | — | Signed and sealed | 6 |
| House cash | $B004 | $4E → $36 | Could not verify save. | 3 |
| Terrain occupancy mask | $B54B | $2B → $1B | Could not verify save. | 3 |
| Ore beneath starter drill | $B5B3 | $1E → $27 | Could not verify save. | 3 |
| Owned mines mask | $BFFC | $01 → $03 | Could not verify save. | 3 |

The [recorded run](recovery.json) used cartridge `cc678b0f2028`. The normal save restored $78 and 30 ore under the drill. Every failed save kept the first 4 KiB slot intact, then restored $54 and 39 ore. Checks include the full terrain hash, inventory, RNG state, ore sold, mine till, opening debt and House accounts.

| Normal save | Missed terrain write | Cold boot after refusal |
| --- | --- | --- |
| ![Signed and sealed at shift six](signed.png) | ![Could not verify save at shift six](refused.png) | ![Mine Bells at shift three with $54](restored.png) |

## What the test changes

Before the five runs, the harness gives the unused second slot stale data and clears its commit byte. The first slot stays exactly as the game wrote it. For the terrain case, the stale mask shifts ore one column west and preserves the count of occupied cells. That keeps the encoded length correct. A checksum calculated solely from the destination could still approve the wrong map.

All five runs start with identical bytes. The observer blocks writes to one address in the second slot during a fault trial. The harness checks that exactly one write was lost, that its value differs from the successful save, and that the game both shows the refusal and leaves the second slot uncommitted. The active shift-six game must remain unchanged. The test then destroys the emulator and starts a new instance, without editing any bytes. It also checks that loading does not write to the battery.

The v4 terrain addresses are derived by rebuilding the sparse map and ore payload from the live mine and matching them against a successful save. The script checks the committed records' CRC independently. This is emulator evidence for missed writes in the second slot. It cannot establish physical retention or cover every interruption.

## Reproduce

Run at the repository root with a built campaign and matching symbols (`make -C mine campaign`). Use the project Python with PyBoy and Pillow. Follow the [hardware setup](../hardware/README.md#three-mines-and-a-cold-restart) through its two downloads to set `work` and `core`, extract SameBoy 1.0.5 and obtain the pinned ModRetro boot image. Compile **this** observer for the missed-write callback.

```sh
checks=acceptance/undertaking-campaign/recovery
clang -std=gnu11 -D_GNU_SOURCE -DGB_VERSION='"1.0.5"' -DGB_COPYRIGHT_YEAR='"2026"' \
    -I"$core" -D_USE_MATH_DEFINES -DGB_DISABLE_TIMEKEEPING -DGB_INTERNAL -fPIC -O2 \
    -shared "$core"/Core/*.c "$checks/observer.c" -lm -o "$work/recovery.so"
python3 -B "$checks/recovery.py" "$work/recovery.so" "$work/boot.vmem" --out "$work/proof"
```

The script prints JSON and fails on any unmet assertion. The optional `--out` directory retains `recovery.json`, the shared `before.sav`, and each case's `after.sav`, save result and cold-boot screenshots. Without that option it uses a temporary directory.
