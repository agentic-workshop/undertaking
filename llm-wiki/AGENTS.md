# ModRetro LLM wiki schema

Start a knowledge query at the [index](wiki/index.md). The [maintenance log](wiki/log.md) records changes to the knowledge base. This is a local Markdown collection. A text editor or Obsidian can open it directly.

## Record types

| Location | Contents | Maintenance |
| --- | --- | --- |
| `raw/` | Attributed source captures, research notes and bounded experiment records | Preserve an ingested record. Add a dated correction or superseding source when new evidence appears |
| `wiki/` | Linked, editable syntheses of reusable ModRetro development knowledge | Revise the relevant pages on ingest. Cite raw evidence, primary references, and version or measurement scope |
| `wiki/index.md` | Catalog with a short description per topic | Add or revise entries whenever topics change |
| `wiki/log.md` | Dated history of ingests, filed queries, corrections and lint passes | Append entries in date order |

## Ingest

1. Establish source identity, author, date or version, and origin. Preserve the input under `raw/` as a lawful local copy or a dated original source note with the URL and key observations. Use a distinct filename for each new record.
2. Update existing topic pages where possible. Link the evidence beside the claim and connect related topics with relative Markdown links. Label hardware measurements, emulator observations, source-author claims and proposed experiments explicitly.
3. When sources disagree, describe the discrepancy and its exact scope. Keep unresolved facts open until a dated source or a measured result resolves them.
4. Update the index and append an ingest entry to the log. Run `python3 llm-wiki/lint.py` from the workspace root.

## Query and maintain

Read the index, follow relevant pages, and check the source before answering. File reusable new findings with their provenance. Put an actual game choice, implementation plan, named build, or acceptance verdict in the [Notespike records](../AGENTS.md). A wiki page can supply technical evidence for a decision.

Use lint to find broken local links, missing source references and unindexed pages. Also read for stale tool versions, conflicting claims, and claims that overstate the experiment. Check the original source when availability or a device limit might have changed.

This schema adapts Karpathy's local wiki pattern. [Method source note](raw/wiki-method-2026-12-10.md)
