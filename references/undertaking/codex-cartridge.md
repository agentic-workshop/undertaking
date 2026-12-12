# Undertaking on the supplied Codex cartridge

**ONO-060 · 12 December 2026.** The campaign uses **1 MiB**, one quarter of the flash capacity reported for the supplied Codex / DevDay cartridge. Both images require Game Boy Color mode and MBC5 bank switching. **Saving across power cycles still needs a check on Player 01.** No handheld was connected or flashed for this review.

| Image | Header at $0147–$0149 | How it saves |
| --- | --- | --- |
| `undertaking.gbc` | `1B 05 02` | Two alternating, checksummed 4 KiB records in the first 8 KiB of cartridge RAM. A failed first write with no existing save switches to a temporary bookmark. |
| `undertaking-volatile.gbc` | `19 05 00` | One bookmark in internal RAM. It disappears when power goes off. The game never needs to access cartridge RAM. |

The [build](../../mine/campaign/campaign.mk) and [header conversion](../../mine/campaign/cartridge.mjs) use the same game code. The [journal](../../mine/campaign/journal.c) opens external RAM only to scan, save or restore. **Signed and sealed** confirms immediate readback. **Temporary bookmark** means the current power session only. Neither image requires a clock, rumble, an SD card or a host computer during play.

## What the evidence establishes

* **Flash capacity has independent support.** A [DevDay cartridge detection](https://github.com/nathanjohnpayne/retrolauncher/blob/1396c4b806e4a77437b68d5602fe2f01168546c8/docs/hardware-feasibility.md#physical-cartridge-detection) and a [second supplied-cartridge report](https://github.com/kseth/modretro/blob/78e9bebe3205072831cb4575a2caa18b0fca3532/README.md#L84-L101) identify ISSI IS29GL032-70TLET-TR, 4,194,304 bytes with 64 KiB sectors.
* **MBC5 is a reasonable target.** The first report found an OPENAI image declaring MBC5, rumble, battery and 32 KiB RAM. [Another developer](https://github.com/kingbootoshi/chromatic-cli/blob/a637538ca326df6c8f9483b46426368e5ad62c02/README.md#L84-L90) used MBC5 on a cartridge with the same flash chip. The chip can appear on different boards. A header describes a game's requirements. Neither establishes the amount of independent, persistent RAM in this particular cartridge. The store and support pages returned HTTP 403 during this review.
* **The console design is public.** ModRetro’s [FPGA source](https://github.com/ModRetro/oss-chromatic-console-fpga/blob/a01aa375147943cbcd4a41f41585220d55e0c28a/esp32t/src/rtl/EMU/CORE/gb.v#L1009-L1037) implements 32 KiB of working RAM with selectors 0 and 1 both mapping bank 1. Its [video memory](https://github.com/ModRetro/oss-chromatic-console-fpga/blob/a01aa375147943cbcd4a41f41585220d55e0c28a/esp32t/src/rtl/EMU/CORE/gb.v#L882-L931) has two 8 KiB banks. The native [160 × 144 picture](https://github.com/ModRetro/oss-chromatic-console-fpga/blob/a01aa375147943cbcd4a41f41585220d55e0c28a/CHANGELOG.md#v1811) allows [40 sprites, 10 per line](https://github.com/ModRetro/oss-chromatic-console-fpga/blob/a01aa375147943cbcd4a41f41585220d55e0c28a/esp32t/src/rtl/EMU/CORE/sprites.v#L63-L137). The game uses double-speed CPU mode and the ordinary color display timing. See Pan Docs for [CGB registers](https://gbdev.io/pandocs/CGB_Registers.html), [headers](https://gbdev.io/pandocs/The_Cartridge_Header.html) and [MBC5](https://gbdev.io/pandocs/MBC5.html).

## Cold starts and bank switches

ModRetro’s [boot code](https://github.com/ModRetro/oss-chromatic-console-fpga/blob/a01aa375147943cbcd4a41f41585220d55e0c28a/esp32t/src/rtl/EMU/CORE/BootROMs/cgb_boot.asm#L820-L842) clears bank 2 and returns to bank 1. Working RAM can contain [arbitrary values at power-on](https://github.com/gbdev/pandocs/blob/7edc65a8ab4bafc8db2bed84ee2240cadebef981/src/Power_Up_Sequence.md#L211-L218). The title now initializes the [House page](../../mine/src/ui.c) at $DC10 so an initial D-pad press cannot dispatch a stale page.

[Bank 1 holds the mine view, 2 the books, 3–5 the pits and 6–7 the temporary bookmark](../../mine/campaign/campaign.h). The [switch routine](../../mine/campaign/vault.c) copies the House and live stack above $DC40. Its transfer loop makes no calls. [Display interrupts](../../mine/src/hal.c) preserve the selected working RAM bank. The [replays](../../acceptance/undertaking-campaign/hardware/) check cold boots, stack margin and save behavior in emulation. Interrupt timing, visibility and save retention on the actual unit remain physical checks.

## Player 01 checklist

1. Confirm the supplied cartridge and record firmware, detected flash, image name, size and SHA-256. Only proceed with an authorized write. Flashing erases the existing game, may lose saves and creates no backup.
2. Boot from the cartridge with USB disconnected. Open the Codex from the title with the D-pad and A. Return, enter a deed, inspect both mine scales and visit the regional and city maps. Check movement, text, sprites and sound on the handheld.
3. Save from the journal, note the seed, shift, cash and active mine, advance and restore. If the game reports **Temporary bookmark**, expect it to disappear on shutdown.
4. For a persistent save, wait for confirmation, power off fully and restart. Choose **Resume the House** and compare all four values. Save a different shift and repeat to exercise the other record. Record any failure before relying on persistence.
