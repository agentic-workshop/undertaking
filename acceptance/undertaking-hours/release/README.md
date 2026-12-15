# House of Hours · local playtest 86c5c497

[**Open START-HERE.html**](START-HERE.html) · [Get the complete kit](Undertaking-Hours-86c5c497.zip) · [Cartridge only](undertaking.gbc) · [Quick start](START-HERE.txt) · [SHA-256 list](SHA256SUMS)

The owner can begin at the title or play independent journal copies from Mines, House, City and Old Gods. See [the guide](../README.md) for the new systems. Unpack the ZIP and keep the two HTML files together. Everything runs locally. The browser player embeds the same ROM as `undertaking.gbc`. An emulator that names the battery after the game can load a **copy** of any `journals/*.sav` as `undertaking.sav` beside the ROM.

The cartridge uses CGB double speed, 2 MiB MBC5 ROM and 8 KiB battery SRAM. Version 7 keeps two alternating slots and imports version 4, 5 and 6 records. The earlier games cannot read a v7 record. The browser uses a separate journal name. Export your previous journal before switching. Older East permits expire on import. Existing staff, workings and earned mine knowledge carry over. New regional markets and mineral descriptions follow the new rules. [Migration evidence](../qualification/final/browser/migration.json)

| Artifact | SHA-256 |
| --- | --- |
| Cartridge | `86c5c497f01b946d5b39ee0e35de7b0fed2066b6bded3c5b54560a8a0689aae3` |
| Offline campaign | `71b56932f1b325ea6c86606481a3f803f3f51d53dfed38e6a92b1b9e6424fc2a` |
| Illustrated start page | `fb0feca18e82eb5ce567a43963a4c38c276a7c8c89776c49b1107a45fb3fd243` |
| 23-member kit | `0cc88baa534b02922deb3b24caac7523fba57d4009139790ac1b734b49640a0a` |

## Reproduction

Branch `codex/r8-two-mine-economy` carries Notespike build `undertaking-hours` revision 6. The reference checkout before the expansion was `3902f10043fa7409f666064af6b754d1652be435`. [Coverage](../coverage/README.md) and [qualification](../qualification/README.md) tie the delivered files to observations on the ROM.

For a quick local verification, run the following from the repository root with Python 3.10 or later.

```sh
d=acceptance/undertaking-hours
python3 -B "$d/release/kit.py"
(cd "$d/release" && shasum -a 256 -c SHA256SUMS)
python3 -B "$d/coverage/check.py"
```

The second procedure builds from source. Use the [mine toolchain](../../../mine/README.md). This build used GBDK 4.5.0, Node 25.9.0 with zlib 1.2.12, Python 3.13.3, Pillow 13, NumPy 2.5.5 and PyBoy 2.9.0. Set `GBDK_HOME` to the GBDK installation if it differs from the Makefile default. Run in a clean checkout to check all generated sources. The current archive is sufficient to reconstruct the kit without replaying the entire dynasty.

```sh
d=acceptance/undertaking-hours
work=$(mktemp -d)
make -j3 -C mine campaign-hours campaign-hours-check
python3 -B "$d/release/kit.py" --from-build mine/build/campaign-hours --out "$work/kit"
cmp "$work/kit/Undertaking-Hours-86c5c497.zip" "$d/release/Undertaking-Hours-86c5c497.zip"
unzip -q "$work/kit/Undertaking-Hours-86c5c497.zip" -d "$work/unpacked"
(cd "$work/unpacked" && shasum -a 256 -c SHA256SUMS)
```

Two builds, one in an fresh directory populated from the source inputs, produced identical cartridge, volatile control, symbols, map, link report and offline game. Two independent [100-stage playthroughs](../journeys/README.md) reproduced identical evidence. Packing each build with its own archive produced identical ZIPs. The ZIP has its own member checksums. The external list also checks the ZIP itself. [The field book](../fieldbook/README.md) passed all 16 visits after extraction. A [second run of the extracted player](../qualification/player/extracted11.json) matched all 16 complete battery images, 83,962 signed bytes and 146 LCD checks.

Older v5 and v6 cartridges and their players still match their signed controls. [The comparison script](../link/controls.sh) needs the legacy Node 24.22.3 PNG compressor, zlib `1.3.2.1-motley-285e94b`, to reproduce those HTML bytes. The new comparison-only controls for the manual and direction sampler are packaged [separately](../qualification/controls/README.md).

## Scope of the verdict

The branch playtest passed its local software checks. Physical Chromatic timing, button contacts, LCD readability, speaker balance and battery survival remain open. This kit does not change the previously published player, any remote branch or a cartridge. The license accompanying the emulator is included [here](binjgb-LICENSE.txt).
