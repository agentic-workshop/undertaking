#!/usr/bin/env python3
"""Check goal journeys against the Undertaking transition model and index coverage."""

from argparse import ArgumentParser
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "acceptance/undertaking-stewards/navigation/model"))

import check as lts
import itinerary
import evidence

SCHEMA = "undertaking.goal-conformance/v1"
ACCOUNT_FIELDS = ("cash", "receipts", "expenses", "turn", "quarter", "where", "active")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def same(label, expected, observed):
    if expected != observed:
        raise ValueError(f"{label}: expected {expected!r}, saw {observed!r}")


def target_matches(tag, observed_context, observed_account, step_context, step_account):
    same(f"{tag} page", step_context["selection"]["page"], observed_context["raw_page"])
    same(f"{tag} ledger", {key: step_account[key] for key in ACCOUNT_FIELDS},
         {key: observed_account[key] for key in ACCOUNT_FIELDS})
    for field in ("ref", "tab", "leaf", "cursor", "city", "anchor"):
        if field in observed_context:
            same(f"{tag} {field}", step_context["selection"][field], observed_context[field])


def inspect_press_groups(journey, sessions):
    """Make sure each step's compiled path is the same path the player took."""
    pad = journey["pad"]
    steps = {step["id"]: step for step in journey["steps"]}
    used = []
    by_step = defaultdict(list)
    for session in sessions:
        edges = session["edges"]
        boot = session["boot_observation"]
        if boot["milestone"]:
            by_step[boot["milestone"]].append((boot["pad_index"], boot["context"], boot["campaign"]))
        route = []
        for i, edge in enumerate(edges):
            route.append(edge["button"])
            same("Literal route prefix", route, edge["route"])
            if i == 0:
                same("Power-on state", boot["context"], edge["source_context"])
                same("Power-on ledger", boot["campaign"], edge["campaign_before"])
            if i:
                same("Consecutive menu context", edges[i - 1]["target_context"], edge["source_context"])
                same("Consecutive ledger", edges[i - 1]["campaign_after"], edge["campaign_before"])
            indices = edge["pad_events"]
            if not indices or any(not 0 <= n < len(pad) for n in indices):
                raise ValueError(f"Invalid physical input span in {session['journey']} at {route[-1]}")
            recorded = [pad[n] for n in indices]
            step = steps[edge["milestone"]]
            same("Recorded physical event session", {session["session"]}, {row["session"] for row in recorded})
            same("Recorded physical event milestone", {step["id"]}, {row["step"] for row in recorded})
            same("Physical event lies within milestone", True,
                 all(step["first_input"] <= n < step["next_input"] for n in indices))
            same("Recorded frame", edge["frame"], recorded[0]["frame"])
            taps = [(row["button"], row["hold_frames"]) for row in recorded if row["event"] != "release"]
            actual = "+".join(sorted(button for button, _ in taps))
            if actual == "b" and (taps[0][1] or 0) >= 30:
                actual = "hold-b"
            same("Observed buttons agree with the labelled edge", actual, edge["button"])
            used.extend(indices)
            by_step[step["id"]].append((indices[0], edge["source_context"], edge["campaign_before"]))
            by_step[step["id"]].append((indices[-1], edge["target_context"], edge["campaign_after"]))
    same("All physical controller events accounted for once", list(range(len(pad))), used)
    same("One physical group per recorded logical input",
         sum(s["inputs_used"] for s in journey["steps"]), sum(len(s["edges"]) for s in sessions))
    end_states = {}
    for name, step in steps.items():
        if not by_step[name]:
            raise ValueError(f"No native observation for milestone {name}")
        first, *_, last = by_step[name]
        target_matches(f"{name} begins at", first[1], first[2], step["from_context"], step["account_before"])
        target_matches(f"{name} ends at", last[1], last[2], step["to_context"], step["account_after"])
        end_states[name] = dict(first=first[0], last=last[0])
    return end_states


def indexed(model):
    docs = {row["id"]: row for row in model["inputs"]}
    nodes = {node["id"]: node for node in model["nodes"]}
    for edge in model["edges"]:
        yield (edge, docs[edge["input"]], nodes[edge["source"]], nodes[edge["target"]])


def starting_identity(document):
    return document["journal_sha256"] or ("blank-cartridge" if document["checkpoint"] == "blank-cartridge" else None)


def raw_key(edge, document, source, target):
    """Match populated full contexts, including the actual before/after ledgers."""
    journal = starting_identity(document)
    if not journal or source["precision"] != "context" or target["precision"] != "context":
        return None
    contexts = [{field: node.get(field) for field in lts.CONTEXT_FIELDS if field != "raw_page"}
                for node in (source, target)]
    selected = edge["selection"]
    exact_choice = (
        {key: selected.get(key) for key in ("index", "row", "opcode", "command", "action", "arg", "label")}
        if selected else None
    )
    return lts.stable(journal, contexts, edge["button"], exact_choice,
                      edge["campaign_before"], edge["campaign_after"])


def edge_class(edge, source, target):
    """Project to controller and typed action class, with every ID traceable to context."""
    selected = edge["selection"] or {}
    return (source["page"], edge["kind"], edge["button"], selected.get("command"),
            selected.get("action"), target["page"])


def no_errors(model):
    return not any(row["severity"] == "error" for row in model["findings"])


def negative_fixtures(model, raw_inputs, source_root, output):
    node_index = {node["id"]: node for node in model["nodes"]}
    input_index = {row["id"]: row for row in model["inputs"]}
    output.mkdir(parents=True, exist_ok=True)
    inventory = {page["page"]: page for page in model["inventory"]}

    def typed_subject(edge):
        source, target = (node_index[edge[k]] for k in ("source", "target"))
        destination = lts.expected_destination(edge, source, target, inventory)
        return destination and "ref" in destination

    def shifted_subject(row):
        row["target_context"]["ref"] += 1
        row["target"] = list(lts.historical_signature(row["target_context"]))

    def unintended_back(row):
        point = row["target_context"]
        point["cursor"] += 1
        row["return_probe"]["observed"]["cursor"] = point["cursor"]
        row["return_probe"]["matched"] = False

    cases = (
        ("shifted-subject", "invalid-destination", shifted_subject, typed_subject),
        ("unintended-back", "unsafe-return", unintended_back, lambda edge: (
            edge["button"] == "b" and (edge["return_probe"] or {}).get("matched"))),
    )
    verdicts = {}
    for name, expected, mutate, predicate in cases:
        matching = [edge for edge in model["edges"] if predicate(edge)]
        if not matching:
            raise ValueError(f"{name} needs an observed witness. Run the full set of player journeys.")
        original = next((edge for edge in matching if (edge["selection"] or {}).get("command") == "GOOD"),
                        matching[0])
        document = raw_inputs[input_index[original["input"]]["journey"]]
        raw = next(row for row in document["edges"] if row["route"] == original["route"])
        row = deepcopy(raw)
        mutate(row)
        fixture = {**document, "journey": name, "edges": [row], "faults": []}
        path = output / f"{name}.json"
        lts.write_json(path, fixture, compact=True)
        broken = lts.Model(name, source_root)
        broken.consume(path, fixture)
        broken.check()
        errors = [item for item in broken.findings if item["severity"] == "error"]
        verdicts[name] = dict(expected=expected, passed=[item["code"] for item in errors] == [expected],
                              original_edge=original["id"], errors=errors, fixture="negative/" + path.name)
    return verdicts


def reference_index(ref_rows, inventory):
    """Keep one lookup per source page, shared by every objective."""
    by_page = defaultdict(lambda: dict(starts=set(), exact=defaultdict(lambda: defaultdict(list)),
                                      classes=defaultdict(list)))
    external = {page for page, meta in inventory.items() if meta["disposition"] == "external"}
    for edge, document, a, b in ref_rows:
        if a["page"] in external or b["page"] in external:
            continue
        group = by_page[a["page"]]
        group["classes"][edge_class(edge, a, b)].append(edge["id"])
        start = starting_identity(document)
        if start:
            group["starts"].add(start)
            key = raw_key(edge, document, a, b)
            if key:
                group["exact"][start][key].append(edge["id"])
    return {
        page: dict(starts=sorted(group["starts"]), exact=group["exact"],
                   classes=[dict(key=key, reference=ids) for key, ids in group["classes"].items()])
        for page, group in sorted(by_page.items())
    }


def coverage_for(objective, raw_inputs, model_rows, reference, end_states, failures, inventory):
    by_step = defaultdict(list)
    adjacent = []
    raw_records = {}
    for doc in raw_inputs:
        for raw in doc["edges"]:
            raw_records[(doc["journey"], tuple(raw["route"]))] = raw

    relevant_pages = set()
    goal_exact = defaultdict(list)
    goal_classes = defaultdict(list)
    for edge, document, a, b in model_rows:
        key = document["journey"], tuple(edge["route"])
        raw = raw_records.pop(key)
        destination = lts.expected_destination(edge, a, b, inventory)
        destination_check = (
            dict(expected=destination, observed={key: b.get(key) for key in destination},
                 passed=lts.matches(b, destination)) if destination else None
        )
        record = dict(edge=edge["id"], input=document["id"], source=a["id"], target=b["id"],
                      pad=raw["pad_events"], source_page=a["page"], target_page=b["page"],
                      model_kind=edge["kind"], adjacent=raw["controller_boundary"],
                      destination=destination_check, back_witness=edge["return_probe"],
                      return_after_effect=raw.get("return_after_effect"),
                      model_errors=failures.get(edge["id"], []))
        by_step[raw["milestone"]].append(record)
        if raw["controller_boundary"]:
            adjacent.append(edge["id"])
            continue
        relevant_pages.add(a["page"])
        exact = raw_key(edge, document, a, b)
        if exact:
            goal_exact[exact].append(edge["id"])
        goal_classes[edge_class(edge, a, b)].append(edge["id"])
    same("Every milestone edge compiled into the LTS", {}, raw_records)

    journals = {starting_identity(report) for report in raw_inputs} - {None}
    comparable = set()
    ref_exact, ref_classes = defaultdict(list), defaultdict(list)
    for page, group in reference.items():
        starts = journals.intersection(group["starts"])
        comparable.update(starts)
        if page in relevant_pages:
            for row in group["classes"]:
                ref_classes[row["key"]].extend(row["reference"])
            for start in sorted(starts):
                for key, ids in group["exact"].get(start, {}).items():
                    ref_exact[key].extend(ids)

    def compare(goals, reference):
        shared = goals.keys() & reference.keys()
        return {
            "covered": [dict(key=key, observed=goals[key], reference=reference[key])
                        for key in sorted(shared, key=str)],
            "omitted": [dict(key=key, reference=reference[key])
                        for key in sorted(reference.keys() - goals.keys(), key=str)],
            "novel": [dict(key=key, observed=goals[key])
                      for key in sorted(goals.keys() - reference.keys(), key=str)],
        }

    goal_steps = {step: dict(witness=end_states[step], edges=edges) for step, edges in by_step.items()}
    for step, witness in end_states.items():
        goal_steps.setdefault(step, dict(witness=witness, edges=[]))
    return dict(goal=objective["goal"], actor=objective["actor"],
                starting_identities=sorted(journals), comparable_reference_starts=sorted(comparable),
                relevant_source_pages=sorted(relevant_pages),
                adjacent_edges=adjacent, milestones=goal_steps,
                exact=compare(goal_exact, ref_exact), classes=compare(goal_classes, ref_classes),
                unvisited_reference=dict(pages=sorted(reference.keys() - relevant_pages)))


def main(argv=None):
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--journeys", required=True, type=Path, help="Output from journeys/run.py")
    parser.add_argument("--source-root", required=True, type=Path, help="Source tree of the linked ROM")
    parser.add_argument("--reference", required=True, type=Path, nargs="+",
                        help="Independent model exports of the same linked ROM")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    run = evidence.inspect(args.journeys, negative_tests=False)
    args.out.mkdir(parents=True, exist_ok=True)
    compiled = lts.Model("objective-conformance", args.source_root)
    reviewed = itinerary.read()
    expected_hash = sha256(itinerary.TABLE.read_bytes()).hexdigest()
    same("Reviewed itineraries", expected_hash, run["itineraries_sha256"])
    same("Full objective set", sorted(reviewed), sorted(run["journeys"]))
    action_names = {value: key.removeprefix("ACT_") for key, value in compiled.action_codes.items()}
    docs, raw_inputs, endpoints = {}, {}, {}
    for name, entry in run["journeys"].items():
        path = args.journeys / entry["report"]
        native = docs[name] = read(path)
        same("Goal and summary ROM hash", run["rom_sha256"], native["rom_sha256"])
        reports = []
        for file in native["controller_reports"]:
            raw_path = path.parent / file
            raw = read(raw_path)
            same("Session and goal ROM hash", native["rom_sha256"], raw["rom_sha256"])
            same("Session and goal symbol hash", native["symbols_sha256"], raw["symbols_sha256"])
            reports.append(raw)
            raw_inputs[raw["journey"]] = raw
            compiled.consume(raw_path, raw)
        same("Itinerary at time of play", expected_hash, native["itineraries_sha256"])
        endpoints[name] = inspect_press_groups(native, reports)
        contract = itinerary.validate(name, native["steps"], reports, reviewed[name], action_names)
        for slug, observed in contract.items():
            endpoints[name][slug]["itinerary"] = observed
    compiled.check()
    model = compiled.export()
    lts.write_json(args.out / "goal-model.json", model, compact=True)
    reference_rows = []
    reference_provenance = []
    for path in args.reference:
        payload = path.read_bytes()
        reference = json.loads(payload)
        reference_provenance.append(dict(path=path.name, sha256=sha256(payload).hexdigest()))
        same("Reference schema", lts.SCHEMA, reference["schema"])
        same("Reference ROM hash", {run["rom_sha256"]}, {row["rom_sha256"] for row in reference["inputs"]})
        same("Reference symbols hash", {run["symbols_sha256"]},
             {row["symbols_sha256"] for row in reference["inputs"]})
        same("Independent reference checks", True, no_errors(reference))
        reference_rows.extend(indexed(reference))

    by_objective = defaultdict(list)
    failures = defaultdict(list)
    for issue in model["findings"]:
        if issue["severity"] == "error":
            for edge in issue["edges"]:
                failures[edge].append(issue["id"])
    for row in indexed(model):
        by_objective[raw_inputs[row[1]["journey"]]["objective"]].append(row)
    reference_pages = reference_index(reference_rows, compiled.inventory)
    matrix = {}
    for name, native in docs.items():
        raw = [row for row in raw_inputs.values() if row["objective"] == name]
        matrix[name] = coverage_for(native, raw, by_objective[name], reference_pages, endpoints[name], failures,
                                    compiled.inventory)
    negatives = negative_fixtures(model, raw_inputs, args.source_root, args.out / "negative")
    passed = no_errors(model) and all(item["passed"] for item in negatives.values())
    checks = dict(schema=SCHEMA, passed=passed, rom_sha256=run["rom_sha256"], symbols_sha256=run["symbols_sha256"],
                  itineraries_sha256=run["itineraries_sha256"],
                  journey_summary_sha256=evidence.digest(args.journeys / "summary.json"),
                  reports_sha256={name: evidence.digest(args.journeys / entry["report"])
                                  for name, entry in run["journeys"].items()},
                  objective_matrix=matrix, negative_fixtures=negatives,
                  references=reference_provenance, reference_pages=reference_pages,
                  contract_checks=model["coverage"]["contract_checks"],
                  findings=model["findings"])
    lts.write_json(args.out / "conformance.json", checks, compact=True)
    write_matrix(args.out / "coverage.md", checks)
    print(f'{"PASS" if passed else "FAIL"} {len(matrix)} objectives, {len(model["edges"])} edges, '
          f'{len(negatives)} transition mutations. Report: {args.out / "conformance.json"}')
    return 0 if passed else 1


def write_matrix(path, checks):
    lines = [
        "# Goal transition coverage", "", f'ROM `{checks["rom_sha256"]}`', "",
        "Each row compares the observed goal route with independent model exports from the same ROM.",
        "Exact comparisons require the same starting journal and full endpoint, input and ledger evidence.",
        "Projected classes retain pages, model kind, button and typed command. They omit subject values, focus and ledger.",
        "Omitted transitions occur in reference evidence within the covered source pages. Novel transitions are new to"
        " the provided evidence. A novel exact transition with no comparable start has no reference counterpart to check."
        " Adjacent inputs are observed outside Album contracts.", "",
        "| Objective | Milestones | Model edges | Adjacent inputs | Comparable starts | Exact covered / omitted / novel | Class covered / omitted / novel | Reference source pages unvisited |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, data in checks["objective_matrix"].items():
        counts = [" / ".join(str(len(data[kind][key])) for key in ("covered", "omitted", "novel"))
                  for kind in ("exact", "classes")]
        observed = sum(len(step["edges"]) for step in data["milestones"].values())
        lines.append(f'| `{name}` | {len(data["milestones"])} | {observed} | {len(data["adjacent_edges"])} | '
                     f'{len(data["comparable_reference_starts"])} | '
                     f'{counts[0]} | {counts[1]} | {len(data["unvisited_reference"]["pages"])} |')
    lines.extend(("", "The JSON report links every milestone to the exact recorded model edges and the original pad indices."))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyError, ValueError) as error:
        print(f"Invalid conformance input: {error}", file=sys.stderr)
        sys.exit(2)
