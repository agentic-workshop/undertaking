# Project Ono Sendai

## First step in a local checkout

Most development happens in Codex Cloud. At the start of every local session, check the current branch and sync it before planning, editing, testing or flashing. On `main`, run:

```sh
git status --short --branch
git pull --ff-only origin main
```

On a feature branch, fetch `origin`, check `origin/main` for new work and fast-forward the feature branch from its own upstream if it has one. Preserve local changes. If Git reports divergence, overlapping edits or a network failure, report the branch and the blocker before proceeding with work that depends on the update.

## Start here

The workspace root is the Notespike program for the next original cartridge game. JC requested a fresh start on 2026-12-10. Treat `SignalLostResearchStation/` as a historical experiment. New game work begins with the [product brief](PRD.md).

Run these commands from this directory before changing project records:

```sh
./.notespike-bin/notespike orient .
./.notespike-bin/notespike status .
./.notespike-bin/notespike next .
```

The local launcher references the installed Notespike package and compatible CPython on this host. For a fresh checkout, use the Notespike Init Program skill to resolve the installed CLI before running these commands.

## Where work goes

| When the work concerns | Update |
| --- | --- |
| Player experience, game rules, product scope, compatibility requirements or an accepted design | [PRD](PRD.md) and the relevant [feature packet](FEATURES/) |
| Proposed or accepted project architecture, an engine choice, a save format, a performance budget or a design tradeoff | [Architecture](ARCHITECTURE.md). Identify the decision owner, status, rationale, evidence and affected packet |
| Deliverable, dependency, implementation scope or work status | [Decomposition](FEATURE_DECOMPOSITION.md), then use the Notespike CLI for [registry and graph](dispatch/). Use the packet for the detailed contract |
| A specific build or its results | Create the named build from exact feature IDs with `build create` when its scope is known. Keep build identity, evidence paths, test verdicts and reviewer in the packet and [acceptance records](acceptance/). Source and ROM files live at the paths named by those records |
| A reusable technical fact, external example or independent experiment | Follow the [wiki schema](llm-wiki/AGENTS.md) and start from the [knowledge index](llm-wiki/wiki/index.md) |

Before implementing project work, identify its Notespike feature, scope and acceptance criteria. Use the CLI to change lifecycle state, dependencies and build membership. After a change, run `./.notespike-bin/notespike validate .` and refresh the ready queue when required. Close a feature with evidence and its actual reviewer.

Research becomes a project commitment when the decision owner adopts it in the relevant Notespike record. Link the supporting wiki page there. For example, a general account of hex coordinates belongs in the wiki. Choosing hex movement for this game belongs in the PRD, with representation and performance consequences in ARCHITECTURE.md. Keep the authoritative wording in those project records.

Use `references/` for project-specific inputs and citations needed by a packet. Link to the wiki for reusable research. Save conflicting design proposals with their status in Notespike so the project can revisit the decision later.
