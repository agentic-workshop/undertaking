# Illustrated reader on two CGB cores

This replay starts a fresh PyBoy and a fresh SameBoy CGB-E with ModRetro's open boot image. It follows the same controller route on both, without a preloaded save, state injection or memory edits. It checks the title before signing a deed, then returns from the reader to an already paused pit at both magnifications.

## Reproduce

From the repository root build the campaign with `make -C mine campaign`. Keep the matching `undertaking.gbc`, `undertaking.noi` and `codex.json` in `mine/build/campaign`. Use Python with PyBoy 2.9.0, NumPy and Pillow. Follow [the hardware replay's download and checksum steps](../../undertaking-campaign/hardware/README.md#three-mines-and-a-cold-restart) through the boot image download. In the same shell, compile the extended observer and run both checks.

```sh
checks=acceptance/undertaking-codex/secondcore
clang -std=gnu11 -D_GNU_SOURCE -DGB_VERSION='"1.0.5"' -DGB_COPYRIGHT_YEAR='"2026"' \
    -I"$core" -D_USE_MATH_DEFINES -DGB_DISABLE_TIMEKEEPING -DGB_INTERNAL -fPIC -O2 \
    -shared "$core"/Core/*.c "$checks/sound.c" -lm -o "$work/sound.so"
python3 -B "$checks/read.py" "$work/sound.so" "$work/boot.vmem" "$work/reader" > "$work/reader.json"
python3 -B "$checks/read.py" "$work/sound.so" "$work/boot.vmem" "$work/prior" --prior > "$work/prior.json"
```

The optional `--prior` run uses [the preserved campaign](../../undertaking-campaign/cartridge/) for comparable entry and return timings. That edition has a shorter guide. The replay opens and closes it twice on the title and once at each mine scale. Each report includes input hashes and both cores' counters or observations. Each output directory holds `pad.json` and 160×144 PNGs from both cores. Failed assertions stop the run.

## What the route checks

* From Read Codex, follow Freight into the ore route, a stalled load and the cage. Retrace the link, visit the loaded cart and watch the drill move. Return to Contents with Select, open Inez's engraving and the train illustration, then open The Reach. Follow the link from the last page of Freight orders to Lift a line. Retrace the link and press Start. Require the selected title screen and its sound routing to return.
* Reopen at Contents. Look up “No dividend” in the alphabetic index, follow a statement to the relay, then retrace every selected row and leaf with B. B at the root returns to the title.
* Sign deed 51A7, stay in the field, pause and open the reader. Return with B, change to 3× with A+B while still paused, then repeat. Require matching paused pixels, channel routing and a digest of the 10-byte mine UI, 383-byte simulation and first 14 bytes of zoom telemetry on either side of each visit. Cache generation can advance during restoration.

## Reading the evidence

Each press lasts four frames, followed by at least three released frames. The script reads symbols and the catalogue to wait for each destination. In `pad.json`, an array destination gives the zero-based topic, leaf, focused row and history depth. Timing arrays give the frame before the press, then the offsets to first visible change, ready state, and the start of the final run of identical scanouts in the observation window. Offsets can differ between cores. For animated scenes, the first visible change can come from the animation.

Every paired capture must match on every RGB555 pixel. The test also checks for a visible cursor in the selected row, animation confined to the drill band and identical frames after retracing. The illustrated title route rejects single-colour frames, LCD shutdown, active-line LCDC changes, active-line scroll and DMA changes, and cartridge RAM traffic. SameBoy additionally counts blocked video, palette and OAM writes and samples the stack at instruction boundaries. Whole-run counters include startup and signing the deed. The observer separates active-line OBJ enable changes with all sprites hidden from changes during the reader.

SameBoy records trigger writes and 48 kHz stereo peaks. Neither title visit allows a new note while reading. Both cores allow the preceding title note to decay for up to 64 frames from the opening press, then require a peak of at most one sample unit. The title must play again after both exits. The checks cover these emulator routes only. They do not establish timing, sound or colour on a physical handheld.
