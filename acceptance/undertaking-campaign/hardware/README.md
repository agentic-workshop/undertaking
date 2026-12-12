# ONO-060 hardware compatibility replays

These headless checks use the built campaign, its matching symbol table and the [project's pad route](../../../mine/campaign/playtest.py). They have no USB or flashing step. The [cartridge note](../../../references/undertaking/codex-cartridge.md) covers physical acceptance.

The [cold-start record](boot.json) includes eight successful runs and the exact ROM hashes. The [SameBoy record](sameboy.json) includes three successful journal restores. Only the trial with persistent RAM resumed after restarting. All three routes entered display interrupts with a pit or bookmark bank selected and encountered zero blocked video or palette writes.

## Cold start

From the repository root, build with `make -C mine campaign`. Use the project Python with PyBoy 2.9.0 and Pillow. The script prints JSON to standard output. An assertion failure means the run failed.

```sh
checks=acceptance/undertaking-campaign/hardware
python3 -B "$checks/boot.py"
```

`boot.py` inspects the boot logo, header, both checksums and differences between the two images. It fills RAM before the first instruction, then uses only ordinary buttons. For each of four starting patterns it opens the Codex before starting play, returns to the title, chooses the default seed and signs the deed. It checks that the cartridge RAM image remains unchanged. The lowest stack pointer here is sampled once per frame after the title appears.

## Three mines and a cold restart

The second test uses the [SameBoy 1.0.5 core](https://github.com/LIJI32/SameBoy/tree/v1.0.5/Core) in CGB-E mode with ModRetro's [open boot image](https://github.com/ModRetro/oss-chromatic-console-fpga/blob/a01aa375147943cbcd4a41f41585220d55e0c28a/esp32t/src/rtl/EMU/CORE/dpram_difV.v#L21-L25). The observer supplies the [two boot options](https://github.com/ModRetro/oss-chromatic-console-fpga/blob/a01aa375147943cbcd4a41f41585220d55e0c28a/esp32t/src/rtl/EMU/emu_system_top.v#L365-L366) at $FF50 until the ROM hands control to the cartridge. The test checks the boot image's decoded SHA-256 before executing it. SameBoy emulates the rest of the handheld.

The following Linux build uses Clang. It keeps the third-party code, boot data and compiled observer in a temporary directory.

```sh
checks=acceptance/undertaking-campaign/hardware
work=$(mktemp -d)
core="$work/SameBoy-1.0.5"
rev=a01aa375147943cbcd4a41f41585220d55e0c28a
curl -fsSL https://codeload.github.com/LIJI32/SameBoy/tar.gz/refs/tags/v1.0.5 -o "$work/same.tgz"
echo "fb61a80c829a340069c05435c05fdc861a3ef42f2d51c6f1316af55928189f60  $work/same.tgz" | sha256sum -c - &&
tar -xzf "$work/same.tgz" -C "$work"
curl -fsSL "https://raw.githubusercontent.com/ModRetro/oss-chromatic-console-fpga/$rev/esp32t/src/rtl/EMU/CORE/BootROMs/cgb_boot.mif.vmem" -o "$work/boot.vmem"
clang -std=gnu11 -D_GNU_SOURCE -DGB_VERSION='"1.0.5"' -DGB_COPYRIGHT_YEAR='"2026"' \
    -I"$core" -D_USE_MATH_DEFINES -DGB_DISABLE_TIMEKEEPING -DGB_INTERNAL -fPIC -O2 \
    -shared "$core"/Core/*.c "$checks/observer.c" -lm -o "$work/observer.so"
python3 -B "$checks/sameboy.py" "$work/observer.so" "$work/boot.vmem"
```

Each run buys both additional mines, saves, advances three shifts, restores and compares seed, shift, cash, active mine, location and ownership. A fresh emulator then tries to resume. Only the ordinary battery-backed trial receives the previous 8 KiB RAM image. The other two cases check the temporary bookmark and a fresh deed on restart.

| Case | External RAM behavior |
| --- | --- |
| Standard cartridge | Emulated MBC5 RAM, preserved between emulator instances |
| Standard header with missing RAM | Writes dropped, reads return $FF |
| Volatile cartridge | No accesses permitted at $A000–$BFFF |

The observer samples the stack pointer at instruction boundaries and counts blocked VRAM and palette writes, bank selections and display interrupt entries with a pit or bookmark bank mapped. Counters cover the code executed by these routes. They cannot establish timing on every path, simulate all open-bus values or establish physical save retention.
