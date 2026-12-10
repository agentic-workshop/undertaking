# ModRetro development knowledge

Start with the question in the left column. Each topic links to its sources and identifies which claims were tested locally.

| Question | Topic |
| --- | --- |
| What runs on the cartridge, and how do I build and preview it? | [Toolchain and languages](toolchain.md) |
| What limits a busy frame or a cartridge image? | [Cartridge, tile and sprite budgets](cartridges-and-budgets.md) |
| How do I graph game state, verify the consequences of faults, and test the native ROM? | [Testing and state-machine replay](testing.md) |
| How can I recover editable Game Boy pixels or fit legible text into a row of tiles? | [Native art, grid recovery and compact type](native-art.md) |
| Which examples have editable source, and what can other developers teach us? | [Samples and community](samples-and-community.md) |
| How can a seed reproduce a square or hex environment on a cartridge? | [Seeded worlds and engine tradeoffs](seeded-worlds.md) · [Reproducible hex ROM probe](../raw/seeded-probe-2026-12-10.md) |

**Sources and maintenance.** Read the [local qualification](../raw/local-qualification-2026-12-10.md), [art and sample notes](../raw/art-and-sources-2026-12-10.md), [platform references](../raw/platform-references-2026-12-10.md), or [wiki method](../raw/wiki-method-2026-12-10.md) for provenance. Use the [schema](../AGENTS.md) to ingest a source and the [log](log.md) to see what changed.

Project-specific decisions and build records live in the [Notespike program](../../AGENTS.md).
