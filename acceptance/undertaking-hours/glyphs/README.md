# ONO-175 · The seven wares and the menu frame

**Passed on House of Hours candidate01.** The cartridge replay checked 23 rendered rows across ten native 160 × 144 captures. PyBoy 2.9 ran 4,990 frames and 305 button presses from a fresh deed. The replay read cartridge state for assertions and used pad input for every change. [Replay and build identities](candidate01/replay.json)

- The Exchange displays the named silhouettes for Cinder, Salt, Ichor, Glass, Tonic, Coil and Seal together. The Warehouse repeats all seven across its Raw and Products tabs. Each silhouette matched its authored pixel mask. [Exchange](candidate01/exchange.png) · [Raw](candidate01/warehouse-raw.png) · [Products](candidate01/warehouse-products.png)
- Deed `51A6` carries the Salt mark from Nine Bells through its Exchange quote, signed receipt, Glass and Tonic recipe map, and the price of testimony in *The Second Sitting*. Signing the lot increased Salt stock by one. Signing the testimony used one Salt. [Pit](candidate01/pit-salt.png) · [Quote](candidate01/salt-offer.png) · [Receipt](candidate01/salt-receipt.png) · [Recipes](candidate01/salt-recipes.png) · [Testimony](candidate01/salt-testimony.png)
- The same case awarded the Iris Plate. Its offer and receipt both displayed the Glass mark, and invoking the privilege added exactly two Glass to inventory. [Offer](candidate01/iris-plate-offer.png) · [Award](candidate01/iris-plate-award.png)
- The sampled marked labels fit within their measured row limits. The longest was the 126-pixel pit statement before its five-pixel inset. The compositor may omit goods marks on a cramped row to preserve the written names and quantities.

The isolated CGB fixture also passed a colour-independent comparison of the seven silhouettes, `[i]` plaque rendering, selected-row recolouring, tab engraving, scrollbar endpoints, and preservation of all 400 survey bytes while the land map owns the backing store. Signed v5 and Trial v6 passed their host layout suites at 254,627 and 256,868 card constructions respectively. Rebuilt display objects matched the candidate Hours and archived Trial objects byte for byte. The Hours compositor occupies 11,241 bytes of ROM bank 20. Browser rendering and physical handheld appearance were outside this check.

## Reproduce

From the project root, keep the generated `mine/build/campaign-hours/face.h` and an Hours `.gbc` with its matching `.noi` sidecar. Use a Python environment with PyBoy 2.9.

```sh
python3 -B acceptance/undertaking-hours/glyphs/replay.py \
  /path/to/candidate01/undertaking.gbc --out /tmp/hours-glyphs-replay
```

For the isolated renderer fixture, use GBDK with the generated Hours face and a scratch output directory. Declare `GBDK_HOME` if the installation is outside the Chromatic toolchain's default location.

```sh
gbdk_dir="${GBDK_HOME:-$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/gbdk}"
lcc="$gbdk_dir/bin/lcc"
out=$(mktemp -d /tmp/hours-glyph-probe.XXXXXXXX)
flags=(-DMINE_BANKED_ROM -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN
       -Imine/src -Imine/campaign -Imine/house -Imine/build/campaign-hours)
"$lcc" "${flags[@]}" -Wf-bo20 -c -o "$out/display.o" mine/campaign/display.c
"$lcc" "${flags[@]}" -c -o "$out/probe.o" acceptance/undertaking-hours/glyphs/probe.c
"$lcc" -Wm-yC -Wm-ynHOURSMARKS -Wm-yt0x19 -Wm-yo32 -o "$out/marks.gbc" "$out/display.o" "$out/probe.o"
python3 -B acceptance/undertaking-hours/glyphs/capture.py "$out/marks.gbc" --out "$out/captures"
```
