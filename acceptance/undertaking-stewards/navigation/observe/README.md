# Native menu observation

The observer drives the cartridge through PyBoy. Use the adjacent symbol file from the same link. Each report records the ROM, symbol and journal hashes with the literal controller sequence for every executed edge. The Build 001 evidence contains the original signed sweep.

## Reproduce

Run the commands from the project root with PyBoy and Pillow in the active Python environment. Use a separate output directory for each ROM and checkpoint.

```sh
export UNDERTAKING_HOURS=1
export PYTHONPATH="$PWD/mine/campaign:$PWD/mine/tools/replay"
audit=acceptance/undertaking-stewards/navigation/observe
rom=acceptance/undertaking-edition/release/undertaking.gbc
out=$(mktemp -d "${TMPDIR:-/tmp}/undertaking-observe.XXXXXX")

python3 -B "$audit/sweep.py" --rom "$rom" --output "$out/early" --checkpoint early --families
python3 -B "$audit/sweep.py" --rom "$rom" --output "$out/civic" --checkpoint civic --families
python3 -B "$audit/sweep.py" --rom "$rom" --output "$out/staff" --checkpoint staff --families
python3 -B "$audit/journeys.py" --rom "$rom" --output "$out/journeys"
```

The journey runner writes a report for each case and exits with a nonzero status when a journey check or native observation fails. To replay just the rail planner, add `--journey rail`. The report contains both B inputs. The first holds the selected cell and clears the rail origin. The second returns to the exact timetable selection.

## Signed Build 001 example

The refined `early` family pass on ROM `7ff2f4da` closed its queue at 751 expanded states across 80 pages. It captured 10,518 native edges and 3,112 successful exact B probes. It withheld 35 authorizing or settings inputs and found no unsigned campaign changes, rendering faults or return mismatches. Five rail openings recorded the separate origin cancel. The paired signed journeys passed 98 checks across 215 edges, including the quote, town and rail returns and the isolated receipt screens.

The initial `civic` and `staff` family passes also closed. They expanded 961 and 855 states across 84 and 83 pages respectively. Their raw diagnostics contain Codex icon checks and first-B rail origin clears. The refined observer and paired Codex and rail journeys account for both cases.

## Evidence and coverage

- An `edges` row records one executed input. It includes the selected row, opcode, argument and label for A when the menu exposes a selection. Source and target contexts include the subject, tab, reading chunk, focus, map position, lens, draft, and active bookmarks. The original compact source and target signatures remain available for comparison. A probe result can refer back to an already recorded equivalent return route.
- Quote openings preserve the printed terms and price lines. The observer compares cash, inventory, cumulative amounts, campaign quarter, shift and location before and after each unsigned edge. Frame counts measure time spent applying and settling the input. A separate B probe checks whether the exact opening focus, options and campaign position return. The report also records bookmark depth and history before and after. On an anchored rail map the first B clears the starting station in place. The probe records that input and a second B that returns to the caller.
- An edge marked `equivalent-representative` was executed. The frontier already had a representative for the resulting menu shape. `--families` groups by page, control shape, tab, chunk, paint mode, reading state and mark. It retains the subject IDs on the holdings, risk, works, Exchange and selected contextual pages. It also retains action identity on purchase and order confirmations and the highlighted cells on map entries. Without that option, the frontier keeps the old sweep's full subject and reference key plus the complete exposed command list. Neither frontier enumerates all combinations of saved bookmarks. The captured exact bookmark stacks remain available for replay.
- Each expanded state gets focus traversal and safe A choices. Both horizontal tab directions are exercised when available. Start, Select and direct B are sampled by page and controller mode. Return probes also press B after individual openings that create a return context, unsigned quote, or inline reading. The targeted journeys test the exact multi-screen risk loops, hold B, Help, remote ride, unsigned Exchange quantity and terms links, title and restore prompts, and the isolated receipts, awakening and terminal rite.
- The map survey samples native movement and opens map selections reached by menu links. A directional edge can end at a `map-movement-boundary`. Use `--map-steps 1` to expand immediate neighbors as well. The city and ride journeys use actual movement to the Well and Station landmarks, lens changes and contextual A selection. Live mine play is a separate boundary.
- Generic sweep `boundaries` entries are focused choices whose A press would sign an order, write or restore the journal, replace the deed or change settings. The system journey restores a named journal at boot and saves into PyBoy's isolated in-memory copy. The signing journeys use copied journals for one patrol, one accepted freight invoice, a Council election, and the summit rite. Those inputs carry `isolated_commit` and the campaign values before and after the input.
- The enum inventory in each sweep accounts for every page number, including aliases. The [model inventory](../model/README.md) combines it with observed pages and source-defined root, post-commit and reader boundaries. A queue closes only when `pending` reaches zero. The optional state cap is for diagnosis.

The Codex library encodes sprite icons in the raw opcode slot. Its observed A command opens the Codex record named in the argument. The signed risk journey shows two directly playable cycles. The statement's Accounts tab returns from a dated statement to the same holding forecast while consuming the statement's bookmark. Protection's Service and patrols command reopens Upkeep and consumes another bookmark. Upkeep's Patrols tab can open the forecast again. The paired candidate journey records which of these controls it exposes and exercises the patrol quote when it is available.
