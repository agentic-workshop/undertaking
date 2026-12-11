# Detail view atlas

These are indexed 24 × 24 native pixel plates for the shared 20 × 64 mine. Each plate stays on the overview cell's existing logical coordinate. Nine 8 × 8 positions describe a BG case. Nonempty pieces make up an OBJ stamp. The physical HUD, panel, title and Codex retain their existing atlases.

[Design and composition rules](../../../references/undertaking-zoom/art-design/README.md) · [Native export evidence](../../../acceptance/undertaking-zoom/art/README.md) · [Catalog and fingerprints](manifest.json)

## Edit and rebuild

```sh
python3 mine/tools/art/zoom_export.py
python3 mine/tools/art/zoom_export.py --check --verify-capture
```

Edit the 24 rows of indexed pixels directly in the individual family JSON. Palette names and RGB555 words follow [the shared palette](../palettes.txt). A source period is transparent. BG layer masks flatten into a legal four-color tile plane before export. Column 12 anchors the winding cable. The working rail starts on row 19. OBJ equipment touches the track at row 18. An `origin` gives the local upper-left corner of a single 8 × 8 compact stamp. `pivot` denotes the mechanical or stance anchor for placement. The exporter checks dimensions, source masks, compact links and 2bpp reflection round trips.

The live 3× drill background contains the gallery floor, ordinary rail or fast rail. Each drill stamp supplies the body, cutter and footing in the selected tier and facing. The full plates carry two running poses and an exhausted pose. Compact stamps keep the footing and the tier silhouette when the scene needs more OAM slots.

The compact mapping uses a 16-bit word. The low eleven bits hold the immutable pattern ID, bits 11–13 select the palette, and bits 14–15 request X and Y reflection. Background pattern palette 0 inherits the selected overview stratum. The directory shares pattern IDs across BG and OBJ when the same bytes decode with different transparency semantics. The renderer allocates distinct BG and OBJ VRAM slots.

The three [settlement layouts](settlement.json) preserve stage and world position. The export bakes the ridge against the foreground at the hardware-row parallax offsets, applies sparse stars at night, and keeps clear sky at index 0 for the live ramp and behind-terrain priority. Sparse rows share a compact run representation. Dense rows retain direct indexing. The banked row lookup supplies a contiguous span without one bank switch per tile.

[Geology](geology.json) · [Plant](plant.json) · [Settlement](settlement.json) · [Objects](objects.json) · [Selection](interface.json) · [Overview ABI and expanded state roles](inventory.json)
