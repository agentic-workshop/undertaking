# The developed shaft on two CGB cores

This replay exercises the full-size machinery in the campaign. It plays from cold boot on PyBoy and SameBoy 1.0.5 in CGB-E mode. SameBoy starts with the open ModRetro boot image. Neither run flashes a cartridge, changes game memory or loads an emulator checkpoint. Physical LCD timing and speaker quality still require a Chromatic.

From the repository root, build `make -C mine campaign`. Use the replay Python with PyBoy 2.9.0, Pillow and NumPy. Follow the [hardware instructions](../hardware/README.md#three-mines-and-a-cold-restart) to obtain the pinned SameBoy sources and boot image in `$work`. Keep `$core` set to the extracted SameBoy directory. The following commands build the extended observer and run the camera test separately from the journal replay.

```sh
checks=acceptance/undertaking-campaign/secondcore
clang -std=gnu11 -D_GNU_SOURCE -DGB_VERSION='"1.0.5"' -DGB_COPYRIGHT_YEAR='"2026"' \
    -I"$core" -D_USE_MATH_DEFINES -DGB_DISABLE_TIMEKEEPING -DGB_INTERNAL -fPIC -O2 \
    -shared "$core"/Core/*.c "$checks/monitor.c" -lm -o "$work/monitor.so"
out="$work/shaft"
mkdir -p "$out"
python3 -B "$checks/compare.py" "$work/monitor.so" "$work/boot.vmem" "$out" > "$out/report.json"
```

The route signs the default deed, works shifts to fund the mine and places 75 orders. It develops two galleries, switches lenses three times and waits for simulation tick 112. It begins the bottom galleries at tick 80 and samples their gauges at tick 106. This keeps the newest machines on the same production cycle across cores. Each order and its installation tick are recorded in the relevant core’s `orders.json`. Both cores must accept identical buttons and pay the same prices. Each press lasts four frames. The replay waits for the cartridge to finish drawing before issuing the next order, so `pad.csv` records a separate frame number for each core. Reusing fixed frame numbers across emulators can drop inputs when a menu is still opening.

The report includes SHA-256 hashes of the ROM, boot image, pad record and native PNGs. Colors are compared at RGB555 precision across the 160×128 field and the 160×16 gauges separately. Captures immediately after switching can fall on adjacent simulation ticks. The synchronized capture requires equality of the observed mine, machines, carts, lift, enemies, UI and camera at tick 112. The replay hashes that shared snapshot. It checks the same tick again two frames later in `held.png`, allowing for a pending redraw. Pixel differences are reported independently from the simulation assertions.

Each switch starts with A on the zoom command. The report records the frames with a uniform field while the gauges remain visible, the cartridge's settled signal and the first nonuniform picture with the new scale. The first visible pictures are saved as `switch-1.png` through `switch-3.png` under each core. Frame numbers are local to the emulator. A CGB refresh takes about 16.74 ms.

SameBoy checks the PPU access flags when the CPU writes VRAM, palette data or OAM. It also records DMA starts, scroll changes and LCD control changes during displayed lines. The field counters cover the developed-mine session beginning after the House deposit. The audio counters use the SameBoy high-pass filter at 48 kHz and count stereo samples. Each switch also includes a peak measured from A through the second nonuniform frame at the destination scale. A peak of 32767 or above indicates full scale. OAM occupancy is sampled once per frame.
