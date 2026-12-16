# Undertaking Power Menu source

The source ZIP builds the House of Hours cartridge, linker symbols, link report and standalone HTML player. It includes the original cartridge code, data and art generators, the browser template and packer, and the vendored Binjgb JavaScript, WebAssembly and license. The release hardware target is a 2 MiB CGB-only MBC5 cartridge with 8 KiB of battery-backed SRAM.

## Rebuild

The release tool records the exact GBDK, SDCC, GNU Make, Python and Node versions in `build-proof.json`. Set `GBDK_HOME` to the GBDK installation and put `python3`, `make` and `node` on `PATH`.

```sh
cd mine
make HOURS=1 campaign-hours-check
node house/pack.mjs --campaign --hours \
  --input build/campaign-hours/undertaking.gbc \
  --output build/campaign-hours/Undertaking.html
```

Find `undertaking.gbc`, `undertaking.noi`, `link.json` and `Undertaking.html` in `mine/build/campaign-hours/`. The HTML contains the cartridge and emulator and can be opened offline.

## Compare with the release

From the checkout root, run the following command with the release ROM, player and an output directory. Keep `undertaking.noi` and `link.json` alongside the release ROM.

```sh
python3 acceptance/undertaking-navigation/release/source.py \
  --rom /path/to/release/undertaking.gbc \
  --player /path/to/release/Undertaking.html \
  --out /path/to/source-proof
```

Use `--archive /path/to/release-source.zip` to check an existing trusted source ZIP. The verifier checks every archived input against `SHA256SUMS`, builds in a temporary extraction with an empty home and `PYTHONPATH` unset, then compares each of the four outputs byte for byte. It records the archive hash, output hashes and SDCC warnings in `build-proof.json`. `--incremental` checks five independent edits. A definition, a creature palette, a line of speech, a hiring portrait and an equipment badge must each reach the cartridge in a single Make invocation. Restoring the inputs must reproduce the delivered files.

The creature plates are editable 48 × 48 indexed pixels in `mine/campaign/menu/bestiary/`. The build packs them into tiles. The full-size image studies, conversion recipe, QA scripts and illustrated guide are kept separately in the project’s navigation acceptance folder.
