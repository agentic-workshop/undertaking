# The Reach on two CGB cores

This optional check drives the cartridge with the pad from ModRetro's open boot image. Each cold restart receives only the preceding 8 KiB battery image. SameBoy 1.0.5 in CGB-E mode runs with the [video and audio observer](../../undertaking-codex/secondcore/sound.c). PyBoy 2.9.0 independently follows the same route.

## Run

From the repository root, build the campaign with `make -C mine campaign`. Keep the ROM and matching symbols together. Use Python with PyBoy, Pillow and NumPy. Follow [the hardware replay's download and checksum instructions](../../undertaking-campaign/hardware/README.md#three-mines-and-a-cold-restart) through the boot image download. In that shell, compile the observer and start the audit.

```sh
observer=acceptance/undertaking-codex/secondcore/sound.c
clang -std=gnu11 -D_GNU_SOURCE -DGB_VERSION='"1.0.5"' -DGB_COPYRIGHT_YEAR='"2026"' \
    -I"$core" -D_USE_MATH_DEFINES -DGB_DISABLE_TIMEKEEPING -DGB_INTERNAL -fPIC -O2 \
    -shared "$core"/Core/*.c "$observer" -lm -o "$work/sound.so"
python3 -B acceptance/undertaking-reach/cores/audit.py \
    "$work/sound.so" "$work/boot.vmem" "$work/reach"
```

The default runs all six cases. For a shorter run append `--cases panorama rail`. For SameBoy alone add `--native-only`. Use `--rom path/to/undertaking.gbc` to test a separate copy with its own `.noi` file. The test expects the 1 MiB battery-backed edition of the current build.

After all six paired cases finish, export a compact report and thirteen hash-verified screenshots with

```sh
python3 -B acceptance/undertaking-reach/cores/evidence.py "$work/reach" "$work/network"
```

Each `path` in `network/summary.json` is relative to the report. The totals count every route separately, including the two independent builds of all 190 lines.

| Case | What the player does |
| --- | --- |
| `panorama` | Cross the region, take frontage at the Council, light it and take the bridge. Check every frame during 198 moves. |
| `pans` | Sweep the whole region, commission a line, then sweep both lenses with a proposal open. Check the map and its coordinates together over 716 moves. |
| `rail` | Refuse unaffordable work, commission branches, lift and restore lines, inspect fares, save twice and restart twice. |
| `services` | Visit each business type, ship goods, suspend orders and check the load book on a fresh boot. |
| `freight` | Buy all 190 direct lines. Reopen the deed and take all 12 charters. Make three tonics and three coils, sign every order and save. Reopen the busiest network, check deliveries over three shifts and lift the Oratory–Lacuna line. |
| `saturation` | Buy all 190 lines, verify the long removal preview through both lenses, lift all 190 and reload the empty network. |

## Read the evidence

`audit.json` records the input hashes and SameBoy counters for each boot. Within each case, `pad.json` records presses with frame numbers and `route.json` records state, timing and captures. Each core independently waits for the next playable screen. The comparison requires the same button sequence and matching written journal records. Unwritten battery bytes may differ after power on.

Every paired map and ledger capture is compared at RGB555 precision. The train can advance one pixel between the two cores' settled frames. The script checks the exact five-pixel light at both positions and rejects any other difference. It lists these frames under `train_steps` separately from `matched_rgb555`. All thirteen exported screens must match exactly.

The CPU observer samples the stack pointer at every instruction after boot. Reserve is the lowest observed SP minus the campaign's `$DC80` floor. `new_lows` records the frame and last input when the observer reached each new minimum. The per-frame samples in `route.json` can miss a deeper call between frames.

The write observer checks the PPU gates for VRAM, palette and direct OAM writes. It rejects OAM DMA starts at `$FF46` and scroll changes on visible scanlines. It allows an active LCDC change only when the OBJ enable bit alone changes and all sprite Y positions are hidden. It also rejects clipped 48 kHz audio samples.

After the title, the check tracks LCD enable and the sprite budget on every scanout, including off-edge X coordinates. The short handoffs during sign-up and journal restore may show up to three consecutive single-colour frames. Once the campaign is open, every frame must contain more than one colour. The [panorama](../town/panorama.py) and [regional sweep](../atlas/pans.py) checks exclude moving objects when testing for torn backgrounds. SameBoy still exposes the OAM table for the image just rendered at VBlank. PyBoy exposes the upcoming table.

This checks the exercised emulator paths. It cannot certify cartridge persistence, timing or audio on a physical Chromatic.
