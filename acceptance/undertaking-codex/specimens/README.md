# Field silhouettes and workshop goods

[ONO-086](../../../FEATURES/ONO-086-show-working-mine-sprites-beside-their-explanations.md) · [Engravings](../engraving/README.md) · [Layouts](../pages/README.md)

The mine figures use the [campaign mine atlas](../../../mine/campaign/mine/export.mjs). Each marked figure has an ID and caption in [plates.mjs](../../../mine/campaign/codex/specimens/plates.mjs). Its [source table](../../../mine/campaign/codex/specimens/sources.mjs) puts the 24 × 24 pose above its 8 × 8 field mark. Decoding the pattern flips before applying the actor mask keeps the wheels and the ore in their working positions. Only the floor, back wall and struts disappear.

| Subject | Native source and treatment |
|---|---|
| Till, ore, crew, threats | First four framed HUD tiles from `mine_hud_icons`, background palette 7 |
| Steam, fuel, depth, truck | Last four tiles of the same table, in HUD order |
| Till and threat warnings | Framed cash or threat tile followed by `HUD_WARNING`, background palette 5 |
| Route | `CART_G2`, `CAGE_G2`, `CRANE_G2` and matching overview marks |
| Empty and loaded freight | Empty cart and cage beside their underground G3 forms. The surface truck and crane use G2. The truck has a single overview mark for both loads. |
| Drills | Both running cuts of the normal and heavy drills west of the shaft, facing right |
| Fungus, vine and ooze | Both full-height poses of each figure with the field's coral, mint and glass object palettes |
| Gallery fittings | Lit rail, fast rail, lamp and gallery boiler tiles with their inherited palettes |
| Rail travel | Three rows of ten cells from `campaign/crossing.inc`, including the original palette assignments |

## From seam to Seal

[Goods](../../../mine/campaign/codex/specimens/goods.mjs) runs the [Ward Engine packer](../../../mine/campaign/art/works.mjs) in a temporary directory. It decodes the native pattern and tile map behind each of the seven diagram sockets. A 16 × 16 cut uses the same circular aperture as a workshop receipt. Each material keeps its three shades throughout the cut. Transparent pixels reveal the ink ground. The same jewel appears beside the selected directory row. A matching hand-drawn 8 × 8 badge precedes its caption.

Raw samples sit at x80. Each recipe shows the ingredients at x27 and x80 and the product at x133. The plus sign and arrow take one object each.

| Plate | Left | Middle | Right |
|---|---|---|---|
| Glass | Cinder | Salt | Glass |
| Tonic | Salt | Ichor | Tonic |
| Coil | Glass | Cinder | Coil |
| Seal | Coil | Tonic | Seal |

Including the cursor, a raw sample uses six objects with at most two on a line. A recipe uses 18 with at most eight on a line.

## Ownership

The page owns slots 0–4 and uses one cursor. The figures own 5–39 and five extra palette slots, 3–7. They use patterns 56–127, clear of the House and transition card. A full directory loads its marks into 56–96. The selected picture alternates between 104–112 and 113–121, using palette pair 4–5 or 6–7. Changing a row never recolours the previous drawing. The front slot in shadow OAM selects the other buffer even across a seven-row wrap. Directory marks share the House cursor's gold and a permanent mint.

A directory can have eight badges, a nine-object aside and the cursor. The busiest specimen is the train with 30 pieces and the cursor, with 10 over the train and one at the link. The two cels of a drill or creature reside together. A pose change every 16 frames only swaps OAM. No frame advances the subject being described.

## Reproduce

Use the campaign Python, Node and the configured GBDK toolkit. Run from the repository root.

```sh
out=$(mktemp -d)
"$PYTHON" -B acceptance/undertaking-codex/specimens/validation.py "$out/sources.json"
"$PYTHON" -B acceptance/undertaking-codex/specimens/probe.py "$out/bench"
```

The first command independently decodes 48 field sources from a fresh export and validates every figure against the packed ore, machine, HUD, threat and train cells. It also decodes the workshop map separately, checks every specimen against its socket and palette, and verifies the signs, recipe order, miniatures and directory previews. Missing names fail generation.

The second builds a temporary cartridge with only the real drawing routines, the HAL and a pad-driven test program. Its 119 views exercise every public illustration, a cleared page, all object plates and cels, all directory marks and a seven-row wrap. The probe rejects even one mixed LCD frame during an in-place pose or selection change. Its JSON includes the fixture hash, linked sizes, frame numbers, object counts and per-scanline peaks.

The [reader replay](../replay/crawl.py) imports the same checker for the full campaign ROM. It supplies actual settled 160 × 144 LCD frames and OAM. The probe alone cannot attest to links, curtain timing, a return to the working mine or physical display quality.
