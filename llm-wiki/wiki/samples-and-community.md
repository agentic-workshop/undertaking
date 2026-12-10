# Samples and community examples

[Index](index.md) · [Native art](native-art.md) · [Toolchain](toolchain.md) · [Testing](testing.md) · [Cartridges and budgets](cartridges-and-budgets.md)

## Samples and source availability

ModRetro's Quickstart gives a Wrecklight remix prompt. On 2026-12-10, the compact 1.0.35 plugin returned `PROJECT_NOT_FOUND` and requested a local `templateSourcePath`. The external source must match the pinned revision and its 960-file manifest. The linked source returned HTTP 404 with the available access, and the public mirrors inspected supplied no verified editable copy. Recheck availability against the installed version when revisiting this workflow. [Quickstart](https://support.modretro.com/en_us/chromatic-codex-edition-quickstart-guide-By1iOlcMg) · [Pinned source](https://github.com/OpenAI-Partners/ModRetro-Chromatic-Plugin-for-Codex/tree/a734c73e21d234e252f6637960d65ec620ce9133/examples/wrecklight) · [Research note](../raw/art-and-sources-2026-12-10.md)

Signal Lost ships under `examples/dogfood-signal-lost` as a native GB Studio project. Copy the whole directory and select the copy's `project.gbsproj`. The package also contains the native starter and a standalone Hello Color C example. OpenAI's showcase offers playable games and ROM downloads. Source-based remixing requires the project files and assets. [OpenAI showcase](https://developers.openai.com/modretro)

## Community perspectives

- [Toronto Dispatch](https://github.com/trancethehuman/toronto-dispatch) publishes an editable GB Studio project with an original native C engine extension, documentation and host-side checks. Its repository describes a hybrid approach; consult its licence and notices for reuse.
- In a [GB Studio Central interview](https://gbstudiocentral.com/interviews/chantey/), Chantey's developer describes the difficulty of rhythm combat under actor, projectile and tile constraints, as well as the QA burden of locations visited in arbitrary order. The developer's account is a useful reminder to reason about route coverage when testing open progression.
- [Dragonyhm's developer spotlight](https://modretro.com/blogs/blog/dragonyhm-developer-spotlight) describes a GB Studio game with optional single-room challenges and reasons to revisit places after gaining capabilities. These are examples of an existing game's structure, not instructions for this project.
