# Native art and grid recovery

[Index](index.md) · [Toolchain](toolchain.md) · [Testing](testing.md) · [Cartridges and budgets](cartridges-and-budgets.md) · [Samples and community](samples-and-community.md)

Explore a coarse silhouette at the intended game size, then use the approved design as a reference when asking ImageGen to fill an exact blank grid. Recover one pixel per cell and inspect the result at native size. For precise edits to existing art, work directly on the native PNG. Preserve editable source art. [Installed pixel-art skill](/Users/bellerophon/.codex/plugins/cache/openai-curated-remote/modretro-chromatic/1.0.35+codex.distribution.a52c8d5e460b7c3ea22feee3/skills/modretro-chromatic-pixel-art/SKILL.md)

## Observed grid check

A synthetic 32×32 pattern with four values, including transparency, returned `pass-grid-fidelity` in `evaluate-grid.mjs`. All 1,024 recovered pixels matched their expected values. For this helper invocation, set `GB_STUDIO_RUNTIME_ROOT` to the installed per-user `toolchain/.local/vendor/gb-studio` directory containing `pngjs`. Generation speed and cleanup time for actual generated sprites remain unmeasured. [Experiment notes](../raw/art-and-sources-2026-12-10.md)

## Palette, tiles and motion

For small cartridge text, two three-pixel-wide letters with a pixel of tracking each fit one eight-pixel tile. A run of 15 such tiles fits 30 characters. Reserve space independently for the frame and cursor, and inspect words, prices and mixed digits at native scale. One font source can supply both menu labels and HUD counters. [Compact lettering experiment](../raw/compact-cartridge-type-2026-12-10.md)

A hardware object is 8×8 or 8×16 pixels and uses three visible colors plus transparency. A 16×16 character can consume two 8×16 objects on the same scanline. The standard static import profile expects a 16×16 frame. A recovered 32×32 design needs a compatible sprite sheet and metadata to enter a game at that size. Align backgrounds to 8×8 tiles. In automatic color mode, check each tile's four colors after RGB555 conversion and the palette families across the scene. [GB Studio sprites](https://www.gbstudio.dev/docs/assets/sprites/) · [GB Studio backgrounds](https://www.gbstudio.dev/docs/assets/backgrounds/)

Keep the design reference, grid edit and recovered PNG separately. Rebuild the approved silhouette on a chart, classify each cell, inspect ambiguous cells, then explicitly map the chart colors to the project's source shades and transparency. For the installed manual sprite convention the transparent key is `#65FF00`. Check native-size readability, anchor position and outlines in the actual room. For a tileset, draw reusable wall ends, corners, transitions and machine faces before composing the room.

The helper emits a candidate even when cells need review. Read `strict.status` and inspect its overlay. The [installed recovery recipe](/Users/bellerophon/.codex/plugins/cache/openai-curated-remote/modretro-chromatic/1.0.35+codex.distribution.a52c8d5e460b7c3ea22feee3/skills/modretro-chromatic-pixel-art/references/prompting-recoverable-grids.md) gives the chart geometry and command line.

For animation, keep a stable ground anchor and author each native frame from the approved still. Review the loop at game speed in a busy room, where overlapping objects can drop visible parts of a sprite. [Testing](testing.md) · [Budgets](cartridges-and-budgets.md)
