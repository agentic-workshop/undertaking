# Undertaking · Clock Edition 546c5bca

[Download the game kit](Undertaking-Clock-Edition-546c5bca.zip?raw=1) · [Get the 2 MiB Game Boy Color ROM](undertaking.gbc?raw=1) · [Symbols](undertaking.noi) · [Checksums](SHA256SUMS)

Extract the whole kit into one folder and open **START-HERE.html** in a desktop browser. It works offline. The cartridge is the GBC-only `UNDERTAKINGHRS` MBC5 build with one 8 KiB battery image. The player sees one House. Internally, two rotating records protect against an interrupted save. Use **Save to cartridge** in the game, then export the browser copy if you want to keep it outside the player.

| File | Purpose |
| --- | --- |
| `Undertaking.html` | Play one campaign. This build keeps its browser journal separate from earlier versions. |
| `LESSONS.html` | Try ten practice saves. A reset discards changes in that practice copy. |
| `PLAY.html` | Enter one of 16 saved visits. |
| `JOURNAL.html` | Take over at one of 1,017 recorded screens or compare the eleven pairs of decisions. Contains spoilers. |
| `guide/Undertaking-Your-First-Shift.pdf` | Learn the game in stages with a worked campaign. |
| `guide/Undertaking-Playthrough-Atlas-Expanded.pdf` | Search by system or scene. See every recorded path and the ending conditions. |
| `EXAMPLES.txt` | Find ten more saves from the worked examples. |

## Cartridge source

[Standalone ROM source](Undertaking-Clock-Edition-546c5bca-source.zip?raw=1) · [Independent build comparison](build-proof.json) · [Guide and Atlas sources](../books/README.md)

The 318-file ROM source ZIP includes the generated-art inputs, link verifier, build instructions and source checksums. A fresh extraction built the same ROM, symbols and link report with GBDK 4.5.0 and no checkout imports. The source package is for the GBC target. The player and books have their own build instructions.

SDCC emitted six warnings with code 110 for optimized conditional flow at division expressions. They occur in settlement lighting, zoom centring, three waybill address calculations and summit timing. They were also present in the build before the final deposit warning. The checks below passed with those diagnostics.

## Verification

The [link record](link.json), [release inventory](bundle.json), [offline browser run](kit-qa.json) and [combined verification](verification.json) refer to the same cartridge. The archive contains 49 payloads plus a checksum list. A second independent package matched the first byte for byte. Chromium checked the six entry points at widths 320, 390, 768 and 1440. All 36 save files resumed on the expected LCD and exported byte for byte. No external request or page error occurred.

[Rebuild the archive](kit/README.md) · [Restore the books](../books/README.md) · [Replay the campaign](../playtest/journeys/README.md) · [Earlier hardware write](../hardware/README.md)

This is a local development release. The recorded hardware operation used an earlier binary. No physical boot or on-device timing is claimed for the Clock Edition.
