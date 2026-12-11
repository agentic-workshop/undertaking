# ONO-052 equipment replay

**Native drill matrix passed** on candidate `bf573055…`. The replay verified 24 full running crops, four full exhausted crops and four compact crops at 576 pixels each. Both site-panel occlusion checks passed. [Exact ROM and symbol checksums](equipment-lcd.json)

## Drill silhouettes

![Native running drill crops on bare floor, ordinary rail and fast rail](drill-matrix.png)

The two cold routes purchase both drill tiers and add ordinary and fast rail with the public pad and earned funds. Each running pose appears on both sides of the shaft across all three track conditions. West drills cut to the right and east drills cut to the left. The heavy drill's taller shell and ice highlights remain visible over every bed. The rail starts one pixel below the drill footing. The bare gallery retains its original floor.

Every retained 24 × 24 crop matches the LCD scanout, the prior frame's background and object VRAM, and the authored composition. The background reconstruction contains only the floor or rail. The complete object supplies the cutter, casing and footing. The same check rejects the exact flashed Player 01 ROM at the first starter drill, where the background contains a second machine. [Flashed drill layer reconstruction](../../undertaking-zoom-qa/layers/inspect_drill.py)

## Idle and occlusion

Separate captures record both drill tiers after the seams exhaust naturally. The site-order panel covers the selected drill and excludes its overlapping OAM entries. Full and compact samples, exact source and cartridge fingerprints, screen positions, orders and pad traces are in the [equipment receipt](equipment-lcd.json).

The compact stamp retains the handed drill silhouette and footing at local row 18. The full stamp displays both cutter poses. The crowded pose and freight review covers [loaded carts, winding cable, crew and hostile families](../visual/README.md).

## 1× regression

Both distinct 8 × 8 running poses of the starter drill match the frozen Player 01 cartridge pixel for pixel. The entire 160 × 144 image also matches at both sampled ticks.

## Reproduce

Run the equipment replay from the repository root with the local PyBoy interpreter and the exact candidate fingerprints in the receipt. Give it a fresh output directory. The overview check also verifies the archived Player 01 ROM and its symbols.

```sh
py="$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/pyboy-venv/bin/python"
"$py" mine/tests/art/zoom_equipment.py --rom "$rom" \
  --expected-sha256 "$rom_sha256" --expected-noi-sha256 "$noi_sha256" \
  --compare-overview --out /tmp/undertaking-equipment-replay
```
