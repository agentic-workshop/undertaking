# Art and sample research notes, 2026-12-10

These notes preserve source pointers and reported observations for [native art](../wiki/native-art.md) and [samples and community](../wiki/samples-and-community.md). They are research notes, not reproduced articles or project decisions.

## Installed reference material

The local ModRetro Chromatic plugin distribution is `1.0.35+codex.distribution.a52c8d5e460b7c3ea22feee3` under `/Users/bellerophon/.codex/plugins/cache/openai-curated-remote/modretro-chromatic/`. Its `skills/modretro-chromatic-pixel-art/SKILL.md` routes new static sprites to two-step design and grid recovery, existing exact edits to native tools, and animation to authored native frames and motion review. The adjacent `references/` directory contains `prompting-recoverable-grids.md`, `hardware-and-imports.md`, `native-pixel-tools.md`, and `prompting-grid-animation.md`. The plugin's `docs/wrecklight-remix.md` describes obtaining the matching full source for compact installations; `docs/wrecklight-authoring.md` identifies the manifest as part of generated sample inventory.

## Reported local experiment

The research handoff records a synthetic 32 × 32, four-value checker with transparency evaluated using `evaluate-grid.mjs`: strict status `pass-grid-fidelity` and 1,024/1,024 exact cells. The command needed `GB_STUDIO_RUNTIME_ROOT` pointing to the installed per-user `toolchain/.local/vendor/gb-studio` directory containing `pngjs`. This is a command-specific dependency resolution observation. The handoff did not report a live ImageGen run or timing. The test says nothing about the artistic quality of generated sprites or their behavior in a game.

## Sample availability observations

- [ModRetro quickstart](https://support.modretro.com/en_us/chromatic-codex-edition-quickstart-guide-By1iOlcMg) offers a Wrecklight remix prompt.
- The compact installed distribution lacks editable Wrecklight. Its guide refers to [the original pinned source at revision `a734c73e21d234e252f6637960d65ec620ce9133`](https://github.com/OpenAI-Partners/ModRetro-Chromatic-Plugin-for-Codex/tree/a734c73e21d234e252f6637960d65ec620ce9133/examples/wrecklight); the handoff reports a 404. A wider search found no verified mirror, which does not establish that none exists. The complete template requires `MANIFEST.json` covering 960 files.
- The research handoff identifies editable Signal Lost, starter and Hello Color C as other samples. Their presence does not replace the missing Wrecklight template.
- [OpenAI's showcase](https://developers.openai.com/modretro) describes games built with Codex for Game Boy Color, playable in-browser or downloadable as ROMs. That page does not itself establish availability of their editable sources.

## Examples and firsthand accounts

- [Toronto Dispatch repository](https://github.com/trancethehuman/toronto-dispatch): project README identifies GB Studio plus an original C engine extension, and separates host checks from ROM builds. Its licence and notices govern reuse.
- [Chantey developer interview](https://gbstudiocentral.com/interviews/chantey/): the developer describes the technical demands of rhythm sequences and the QA challenge from 11 locations that could be visited in any order. The combinatorial count is a description of possible orders, not evidence every order was tested.
- [Dragonyhm developer spotlight](https://modretro.com/blogs/blog/dragonyhm-developer-spotlight): its makers describe GB Studio, optional Challenge Dens and revisiting areas after capabilities expand.
