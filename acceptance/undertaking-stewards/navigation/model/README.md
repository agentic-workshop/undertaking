# Undertaking controller transition checks

The checker compiles native cartridge reports into a labelled transition system for one ROM. It inventories every Undertaking Album opcode, the six reused page numbers, the inactive Album sentinel and the adjoining House, title, field and panel controllers. It also exports the choices and boundaries that did not produce a native transition.

## Model

A node is scoped to a ROM report and its starting journal. Historical nodes use the observer's abstract key. Contextual nodes retain the native page, subject reference, tab, leaf, cursor, offset, rendering mode, map cell and lens, unsigned order identity and bounded return stack. Subjects use their respective domains, such as holding, officer, city cell or commodity. A holding sheet and its upkeep page can share a holding subject without becoming the same view. The source catalogue preserves the raw page opcode and its Undertaking name. Its source references index builders and dispatch sites, including conditionally compiled older editions.

An edge records an actual input, the source and destination, the selected row and opcode when observed, the checkpoint, and its replay route. `possible` and `boundaries` carry unexecuted choices and their known reasons. Scripted journeys account for unselected rows as samples. The `controller_declarations` table identifies the adjacent state machines whose internal paths need their own harnesses. The Album cross-index includes dispatch sites in C sources and their include fragments.

Only forward choices and in-page movement enter the cycle graph. In-page moves can connect the steps needed to close a loop across tabs or leaves. Back, Start, Select, Hold B, definitions, signing and world movement stay in the full export with their own labels. A quote opens unsigned and is checked for the corresponding action and reference. A cash or location change during browsing and cancellation is a contract failure. Where present, bookmark probes compare the selected row, reading position, map lens and before/after controls. The controller may retain an exact position while disposing of an older global hub or reaching its 12-frame stack limit. The checker records the observed stack and checks any removal of an unsigned form or draft by a forward choice.

The checker asks whether a single recorded input route closes an observed cycle. The `projected` verdict means all constituent edges were observed in the same report and the replay did not establish their composition. Projected cycles identify the joins where the bookmark contexts differ or were unrecorded. The SCC record includes counts at the full-context key and the historical key. It also records a shortest representative, with reciprocal cross-page links listed separately. A literal witness includes the actual buttons. Historical witnesses identify choices by their printed label. When labels repeat, a complete archival press group establishes the row order. Journeys can include both annotated setup and literal replay inputs.

Duplicate findings compare distinct slots from one observed menu visit. Measured focus inputs identify which slots belong to that visit. The checker projects across visits only when their full ordered choice tables and campaign observations match. The patrol requirement checks each expanded Risk list against a demonstrated offer for the same holding in the same campaign state. Risk definitions and detail readings get their own coverage.

The caption check compares actionable slots in the same painted list, including when their destinations differ. It normalizes whitespace and retains the source-defined button symbol and any distinct glyphs or resource names in the caption. Reader and definition links are excluded. Captions with replacement characters have lost some inline glyph identities. Those captions, and layouts that suppress different button symbols, require LCD evidence to assess a collision.

## Run

From the checkout root, run the standard-library contract fixtures. They include positive navigation, legitimate Back, tabs, different subjects and a direct unsigned patrol quote. Mutations exercise duplicates, self-links, incorrect targets and reviews, spending, loss of a caller, unexplained gaps and checkpoint separation.

```sh
python3 -B acceptance/undertaking-stewards/navigation/model/test_check.py
```

Export the source catalogue without emulator dependencies.

```sh
python3 -B acceptance/undertaking-stewards/navigation/model/check.py inventory \
  --source-root source-tree --output output/undertaking-inventory.json
```

Generate one model per ROM. Pass the matching native reports from [the explorer](../observe/) and, for the signed cartridge, the original source checkout. Include historical inputs when a comparison needs the closed Build 001 archive and distinguish those inputs from the enhanced replays by their precision.

```sh
model=acceptance/undertaking-stewards/navigation/model/check.py
python3 -B "$model" build --build signed --source-root signed-source \
  --rom-sha256 7ff2f4da26597593316c11bb064f44ec0e46ab8bc1adb4a04a95c0a17f90ce8c \
  --output output/signed.json inputs/signed-sweep/report.json inputs/signed-journey/report.json
python3 -B "$model" build --build candidate --source-root candidate-source \
  --output output/candidate.json inputs/candidate-sweep/report.json inputs/candidate-journey/report.json
python3 -B "$model" compare --signed output/signed.json --candidate output/candidate.json \
  --output output/comparison.json
```

Status 0 means the supplied evidence passed the checked contracts. Status 1 records at least one contract error. `--strict-coverage` also fails on warnings, including projected same-subject loops and unexplained coverage gaps. The checker writes the JSON for either contract verdict. Status 2 rejects invalid inputs or mixed ROM hashes. A bounded exploration that leaves pending work reports it as a contract error. The comparison is an evidence ledger for matched journals and exits 0 when it is written.

The output feeds the [offline controller atlas](../atlas/). The comparison reports observed edge classes over checkpoints with matching journal hashes and keeps each build's coverage and findings. If one build saw a transition absent from the other, the route, source choice and guard evidence establish whether there was a change.

## Signed Build 001 verification

The signed model used three archived sweeps, three enhanced sweeps with drained queues, and twelve targeted journeys. Its 55,112 observed edges included 20,211 destination checks and 10,911 matched exact Back probes. The checker exited 1 for 20 duplicate-choice observations, four witnessed Risk to Upkeep detours and one witnessed forward cycle through Risk and Upkeep. These counts include repeat observations across checkpoints and explorer modes. None of the 40 eligible Risk lists exposed a direct patrol review.

The caption check adds 12 observations across two route families. On VOTES, three identical guard captions open distinct ward records. On the House Risk sheet, repeated holding names open the same holding.

The model exports report names and hashes with repository-relative source references. The source inventory was checked against the signed release archive. The remaining conditional pages without native entry in this corpus were WILD, LAND and RANGE.

Signed archival diagnostics identify the first B on an armed rail map as origin cancellation when the lens, map cell and stack depth stay in place. The newer signed and Beta journeys use the first B to clear the rail origin and the second B to return. The old Codex display assertion is retained as instrumentation evidence. Its directory employs the same stored byte for the icon while the actual A dispatch opens the selected Codex entry.

## Proof limits

A drained queue means the exploration has closed over that report's equivalence key. Coverage is bounded by the sampled seeds, campaign histories, money balances, patrolling states, map cells, remembered tabs and bookmark histories. The rich family sweep records each traversed concrete input and expands selected equivalent representatives. Separate native journeys supply Back traversal, definitions, selected signed actions and full caller context beyond the archival reports. Rendering probes, declared source references, guarded unexecuted actions and emulated inputs have different evidential reach. Physical cartridge controls and signed outcomes require their own evidence.
