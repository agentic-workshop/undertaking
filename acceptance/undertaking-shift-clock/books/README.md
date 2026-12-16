# Undertaking Clock Edition books

*Your First Shift* is the player's guide for a new House at Nine Bells. The *Playthrough Atlas* is the rules and campaign reference, with 100 controller journeys and their frame timings. The books share a cartridge and have separate page counts.

## Restore the published source

Use the editable source ZIP for the Clock Edition and the cartridge released with it. Follow [SOURCE.md](SOURCE.md) to check the source, build the PDFs and verify their bytes. [MANUSCRIPT.md](MANUSCRIPT.md) identifies the Guide chapters and editable text. [ATLAS.md](ATLAS.md) describes the Atlas sources and replay evidence.

## Package a validated manuscript

From the game checkout root, set `CLOCK_MANUSCRIPT` to the complete manuscript directory, `CLOCK_ROM` to the cartridge and `DEST` to the packaging destination. Keep `book/` in the manuscript directory with the validated PDFs, layout inventories and checks from the same build. The packager takes an optional `--book` argument when those outputs are elsewhere.

```sh
export CLOCK_ROM
ROM_TAG=$(shasum -a 256 "$CLOCK_ROM" | cut -c 1-8)
python3 -B acceptance/undertaking-shift-clock/books/source_kit.py \
  --source "$CLOCK_MANUSCRIPT" \
  --out "$DEST/Undertaking-Clock-Edition-Source-$ROM_TAG.zip"
```

To refresh the versioned manuscript text, add `--text-out acceptance/undertaking-shift-clock/books/edition`. To provide the House of Hours journal tables from an alternate matching checkout, add `--hours` with the path of its `acceptance/undertaking-hours` directory.

The packager verifies the reference PDF reports, cartridge binding and native journey capture hashes before writing the archive. It derives the ZIP's checksum lists and capture inventory from the current inputs. With the same input bytes and Python and zlib versions, sorted entries and fixed ZIP metadata produce identical archives.

## Clock Edition 546c5bca

[Editable book sources](Undertaking-Clock-Edition-Source-546c5bca.zip?raw=1) · [Printed books in the player kit](../release/Undertaking-Clock-Edition-546c5bca.zip?raw=1) · [Text for review](edition/README.md)

The Guide contains 136 pages, 354 numbered steps and 258 image placements. Only page 68 intentionally places labels over a picture. The five labels identify the turret, shaft, fungus, track and pointer. All 1,147 internal links passed. The [reading check](checks/manual-usage-check.json) flags long explanatory sentences and verifies printed page numbers. It makes no formal language certification claim.

The [training illustration check](checks/training-illustrations.json) compares 204 native training placements and five offline browser controls. The [Atlas](checks/gazetteer-check.json) contains 630 pages, 7,657 links, 100 recorded histories and 25,543 controller inputs. The [Atlas picture review](checks/atlas-illustrations.json) includes the transfer warning on page 122. Names of temporary capture folders in the picture records identify the original test runs.

The complete source archive contains 2,785 files and a checksum list. A fresh extraction reproduced both PDFs byte for byte. The adjacent edition directory is a text mirror. Use the ZIP for the full set of artwork, journals and captures.
