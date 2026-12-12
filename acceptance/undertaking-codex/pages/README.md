# Field Codex page studies

[ONO-085](../../../FEATURES/ONO-085-set-a-consistent-illustrated-page-at-native-size.md) · [Native sheet](native.png) · [Double size](contact.png) · [Pixel bounds and rejections](proof.json)

These twelve 160 × 144 compositions use the campaign artwork, House glyph cuts and real specimen masks. The numbers and copy are examples. Cartridge scanout, timings, animated frames and device observations belong to the [reader qualification](../../../gates/UNDERTAKING-CODEX.md).

![Native studies showing Contents, Freight, ore route, threats, Inez, rail travel, index, stalled loads, dated statements, cart poses, gauges and warnings](native.png)

## Reading grid

The [layout module](../../../mine/campaign/codex/pages/layout.mjs) accepts resolved labels. Each run records its native x coordinate, zero-based tile row, measured width, width limit, style and ink. Art uses pixel coordinates. The marker list describes possible positions for one cursor. Every row is 20 tiles wide, every tile is 8 × 8 and the final control strip occupies row 17.

| Template | Engraving rows | Title and parent | Reading rows | Link rows |
| --- | --- | --- | --- | --- |
| Section | 0–4 | 5, 6 | 8–15 with badges | The items are links |
| Index | 0–4 | 5, 6 | 8–15 | The items are links |
| Article | 0–4 | 5, 6 | 7–14 | 15, 16 |
| Text | None | 0, 1 | 2–14 | 15, 16 |
| Portrait | 0–9 | 10, 11 | 12–14 | 15, 16 |
| Specimen | 0–4 | 5, 6 | Figures 7–10, captions 11, body 12–14 | 15, 16 |

A 144-pixel title leaves room for brass rules and a diamond at each end. The parent has 90 pixels and 27 bytes, including room alongside it for a counter as long as `L/R 99/99`. The 149-pixel control strip is centered. Body lines start at x5 and stop before x155. Each string fits 39 printable characters and one terminator.

The quill sits at x3. Ordinary entries begin at x14 with 141 pixels available. Section badges sit at x13 and text begins at x25, with 130 pixels available or 72 beside a specimen. An empty alphabetical range shows “No entries here.” without an active quill. Single, paired and three-part specimens have room for labels of 130, 58 and 40 pixels respectively. A strip of four gauges allows 36 pixels per label. Prefix icons use 8 pixels with 2 pixels of space before the text.

The shared RGB555 palette assigns slot 0 to the ink ground, 1 to etched dots and rules, 2 to brass type and 3 to warm paper type. Only illustrated subjects use other palettes. The train reaches ten objects per scanline. Its marker stays below the illustration. The loaded cart, hazard silhouettes, warning signs, final link and two-digit counters were checked at native size.

## Repeat the checks

From the checkout root run `node acceptance/undertaking-codex/pages/proof.mjs` to compare all artifacts. Append `--lint` for just the layout checks or pass a scratch directory to regenerate the sheets. The module builds its own temporary House lettering table and never opens the live cartridge or a host font.

The 17 expected rejections include a 143-pixel index label on a 141-pixel line, a missing glyph which would print as a question mark, an unlabelled figure and a body that reaches into the link area. The positive controls include punctuation, $65,535, 39 narrow characters, a 25-letter unbroken word, the final list position and page 99 of 99.
