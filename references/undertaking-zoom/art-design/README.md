# Native survey art studies

The detail projection enlarges the mine's world grid to 24 × 24 pixels per cell. The art uses a flat side elevation, with blue-black openings, stratum-coloured stone and brass or iron highlights on working edges. Bedding travels across the cut. Posts, cables, axles and pistons have visible bearings or end points. The 160 × 128 field ends at the fixed 160 × 16 instrument strip.

[Eleven native frames and contact sheets](../../../acceptance/undertaking-zoom/art-design/contact-sheet.png) · [Pixel, mapping and OAM checks](../../../acceptance/undertaking-zoom/art-design/measurements.json)

## Sources and composition

| Family | Readable features | Source |
| --- | --- | --- |
| Shale through deep violet | A sequence of four bedding cells, shale and seeded face variants, caps, loam with rooted subsoil, bedrock, dig faces and two-cell galleries. Ore silhouette distinguishes ironstone nodules, broken copper, cleavable copper, violet prisms and Foxfire branches. An exposed deposit uses its ore palette. A buried deposit uses the local stratum palette. Foxfire changes seven pixels in one hardware tile. | [Geology](geology.json) |
| Shaft and infrastructure | Paired vertical guide runs, mouth, dig frontier, cable and bottom. Floor and roof beams make separate openings. Lamps, joints, pipe and debris have warm highlights. Basic, lit, switching and fast track share the working datum. | [Geology](geology.json) |
| Installed plant | Brass drill and ice-tinted heavy drill, copper boiler and damped firebox, turret pedestal, capacitor and Arc gun, winding head, crane post and sectional jib. Running, exhausted, damaged, disabled and blocked states have authored treatments. Repair restores the equipment pixels. Retiring a drill reveals its surviving rail or lamp. | [Plant](plant.json) |
| Settlement | Camp tent seams and short timber jib, workshop stacks and masonry, town clock gable, water tank and latticework. The moving ridge recedes behind all three stages. Day, dusk, night and dawn follow the existing light table. Sparse night stars sit behind the sun or moon, which can pass behind the ridge and works. The boiler supplies a rising three-frame plume and adds drifting smog in town. | [Settlement](settlement.json) |
| Labour and ore custody | Two-step workers, down and up freight cages, ordinary and fast carts, loaded crane transfers and truck-grade treatments. A low pile, layered cleavage and a high prism mark the three cargo grades. Damaged and armoured cages preserve a visible carried grade. The lease and sale accounting continues in the instruments. A sold load leaves with the truck. | [Objects](objects.json) |
| Threats and defence | Coral fungus, forked mint vine, blue ooze and a destroyed state. Weapons rise and traverse toward targets. Cannon shot, muzzle, arc pulse, two impact frames and faint bats are separate motion pieces. Rook, bat and smoke can yield their OAM entries. | [Objects](objects.json) · [Plant](plant.json) |
| Selection and fixed screens | Four shadowed corners leave the interior and track clear. The existing compact text, brass panel, cashed ore and seven other readings occupy the original grid. The title atlas, New Game and Read Codex plaques, and the field-book frames and icons are separate screen atlases. | [Reticle](interface.json) · [Overview role map](inventory.json) · [Opening study](../../undertaking/title-study.md) |

Each 24 × 24 role contains 24 strings with 24 indexed pixels. `0` through `3` refer to the current RGB555 palettes. A period marks transparent source art. Opaque BG cells use index 0 as air or the darkest material. Stamp BG masks over a matching palette plane before export. For a change of material in an overlay, use an explicit palette per 8 × 8 tile. An OBJ uses three solid indices and transparent index 0 at export. `origin` is the upper-left corner of a single authored 8 × 8 piece anywhere on the cell. Other motion artwork splits into aligned, nonempty 8 × 8 pieces. Use the listed pivot when placing a sprite in world pixels. `compact` selects the authored single-piece form and preserves the full pose's anchor.

The gallery floor consumes the bottom five rows. Track occupies y19–21, with ties at y22–23 and the wheels or boots ending at y18. Machine stamps have feet at or above y18. Rail overlays on an installed machine share the bottom pattern and keep the top registers distinct. Align the winding cord at local x12. The starter sheave and shaft cell are world x10, the crane upright is x11, the hook is x15, and the truck berth is x16. The truck touches the yard admission line at local y18. Vertically clipped cells leave their authored pixel scale unchanged. Phase, mirrored sprite direction and generated variant selection leave the logical placement anchor unchanged.

Paint sky and background before plant and foreground motion. Use stage, world position and ridge relief to recover settlement source roles. Bake the ridge and skyline into the same BG tile where they overlap, carrying the current sky-ramp value in index 0 and preserving indexes 1–3 for silhouette, masonry and lit glazing. Keep the reticle foremost in a contested cell. Reserve the first entries for selection and one-piece cargo, hostile and defence cues. Restore full articulated poses from remaining entries. Move the compact threat within a shared cell to leave the cart's contact area clear. Place the effect on the impact side of the footprint. Cull smog, rook, bat and plume before consuming cue entries. Clip individual 8 × 8 pieces against the field and panel, count all touched scanlines, and preserve unoccluded selection corners. Unpresentable layouts use the overview at the same logical site, as defined by the admission profile.

## Draft cost

The reference count includes 817 distinct BG and 435 distinct OBJ patterns after exact X/Y reflection deduplication. The 20,032 bytes represent draft indexed source, with individual transparent masks zero-filled for counting. The complete production catalog also needs legal baked composites, metadata and any additional parallax variant rows.

| Family | BG patterns | OBJ patterns |
| --- | ---: | ---: |
| Geology | 274 | 0 |
| Plant | 158 | 31 |
| Settlement | 400 | 53 |
| Freight, workers and threats | 0 | 353 |
| Reticle | 0 | 2 |

The individual subtotals count shared patterns once per family. The atlas shares them across families. The most varied settlement-only viewport in the source study used 158 BG patterns, including the baked ridge and stars where visible. Subsurface tiles and separately installed plant add to that count. The gallery exercise reached ten objects on one scanline while admitting the reticle, two loaded cart roles, loaded lift, worker and bat within 32 entries. The threatened row reached ten objects per scanline with all three hostile cues, cargo and defence visible. The intentionally compact overlap used 13 objects and peaked at seven on one scanline.

A renderer can hold the 320 map entries visible in the aligned field with scene-local pattern residency. The 817-pattern catalog cannot fit in one VRAM page. The production plan separates stored cartridge patterns from current residency, retains common background/OBJ palette indices and reserves the already occupied panel and instrument patterns. Split immutable CGB patterns between ROM banks, use flipped patterns and inherited stratum colors, and share empty/background patterns. Choose the bank and cache limits from ONO-040. Store layout, object and pattern data in separate tables so the fixed screen materials remain independent of detail loading.

## Reproduce

```sh
python3 references/undertaking-zoom/art-design/studies.py
```

The command reads the authored indexed pixels and the overview palette, text and bezel sources. It writes 160 × 144 static scene composites, enlarged reference sheets and a JSON manifest with checksums. The fixture's OAM accounting models an allocation policy. Runtime capture, transfer limits, hardware palette ownership and production atlas qualification belong to the corresponding capacity and integration nodes.
