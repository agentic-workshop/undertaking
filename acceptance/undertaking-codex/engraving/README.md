# Public plates

[ONO-087](../../../FEATURES/ONO-087-reuse-house-portraits-and-chapter-illustrations.md) · [Field figures](../specimens/README.md) · [Full reader replay](../replay/crawl.py)

The [illustration index](../../../mine/campaign/codex/engraving/banners.mjs) names the intended chapter, art ID and row count for each public scene. The [reference script](reference.mjs) repaints those sources independently. [Validation](../specimens/validation.py) checks the reconstructed RGB555 pixels of the entire crop, including the last row next to the heading. Run its manifest command to record each source, crop origin and all 32 palette entries in hardware order.

| Cut | Original art | Public use |
|---|---|---|
| 160 × 40, rows 0–4 | [Campaign vignettes](../../../mine/campaign/art/vignettes.mjs) | Fourteen complete House banners, including paper as a neutral fallback |
| 160 × 80, rows 0–9 | [House portraits](../../../mine/house/art/) | Inez Shaw, the stationmaster, Lady Vale and Mr Bell. The reader may blink but never speaks. |
| 160 × 40, rows 0–4 | [Saint Orra](../../../mine/campaign/art/city.mjs) | Model street in industrial order at age zero |
| 160 × 40, rows 3–7 | [Royal survey](../../../mine/campaign/art/region.mjs) | Railway, river and town from example 1. No home flag, district ownership, hidden landmark or active survey input. |

The two excerpts use signed window IDs 0–99 in VRAM bank zero. They preserve the original cell palettes and have no animated patches. All other pictures reuse the original loaders, with at most 128 BG patterns for banners and 256 for portraits. All eight background palettes are available. Palette zero holds the House text colours. No engraving claims OAM. The text begins at row 5 or 10, with the final eight rows in VRAM bank one.

The first five test-bench views are Inez, the industrial wards, neutral paper, the river chart and a cleared leaf. The checker rejects speech cels, incomplete palette transitions and any remnant of the previous portrait on that blank leaf. The campaign replay separately checks actual navigation and Back.
