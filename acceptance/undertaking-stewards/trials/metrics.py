#!/usr/bin/env python3
"""Reduce host model tables and native controller traces to comparable results."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

MODEL_KEY = ("seed", "pit", "hands", "bid", "paid_job", "starting_funds")
MODEL_FIELDS = ("house", "pit_cash", "sold", "revenue", "wages", "debt", "fault",
                "result", "work", "budget", "spent", "bunker", "posts", "machines",
                "lift", "depth", "shape", "terrain")
LOSS = {1: "lift", 2: "boiler", 3: "strike", 4: "dry", 5: "ruin", 6: "fallen"}


def model_summary(path):
    cases = defaultdict(list)
    with path.open(newline="") as file:
        for row in csv.DictReader(file, delimiter="\t"):
            key = tuple(row[field] for field in MODEL_KEY) + (int(row["mode"]),)
            cases[key].append(row)
    output = []
    for key, frames in sorted(cases.items()):
        start, end = frames[0], frames[-1]
        last_sale = max((int(b["shift"]) for a, b in zip(frames, frames[1:])
                         if a["sold"] != b["sold"]), default=None)
        faults = [(int(b["shift"]), LOSS.get(int(b["fault"]), "clear"))
                  for a, b in zip(frames, frames[1:]) if a["fault"] != b["fault"]]
        changed = [int(b["shift"]) for a, b in zip(frames, frames[1:])
                   if a["spent"] != b["spent"]]
        parts = dict(zip(MODEL_KEY, key))
        parts["mode"] = key[-1]
        output.append(dict(setup=parts, shifts=len(frames) - 1,
                           first={field: start[field] for field in MODEL_FIELDS},
                           end={field: end[field] for field in MODEL_FIELDS},
                           last_sale=last_sale, faults=faults, spend_shifts=changed))
    return output


def model_pairs(rows):
    groups = defaultdict(dict)
    for row in rows:
        spec = row["setup"]
        args = tuple(spec[field] for field in MODEL_KEY)
        groups[args][spec["mode"]] = row
    counts = defaultdict(Counter)
    for args, pair in groups.items():
        for mode in range(1, 5):
            project, standing = pair.get(mode), pair.get(mode | 8)
            if not (project and standing):
                continue
            funding = f"hands={args[2]} bid={args[3]} paid={args[4]} funds={args[5]}"
            report = counts[mode, funding]
            report["pairs"] += 1
            a, b = project["end"], standing["end"]
            for field in ("sold", "house", "revenue", "wages", "spent"):
                diff = int(b[field]) - int(a[field])
                report[field + "_difference"] += diff
                report[field + "_better"] += diff > 0
                report[field + "_worse"] += diff < 0
            report["different_layout"] += a["shape"] != b["shape"]
            report["fewer_terminal_stoppages"] += bool(int(a["fault"])) and not int(b["fault"])
            report["terminal_stoppages"] += bool(int(b["fault"]))
            report["terminal_wage_arrears"] += int(b["debt"]) > 0
    return [{"mode": mode, "funding": funding, **values} for (mode, funding), values in sorted(counts.items())]


def standing_native(path):
    for file in sorted(path.glob("*/trace.json")):
        trace = json.loads(file.read_text())
        states = trace["states"]
        if "end" not in states:
            yield dict(name=trace["case"]["name"], incomplete=True, rom_sha256=trace["rom_sha256"])
            continue
        first, end = states["first"], states["end"]
        shifts = [v for k, v in states.items() if k.startswith("shift-")]
        fault_events = [(b["shift"], LOSS.get(b["fault"], "clear"))
                        for a, b in zip([first] + shifts, shifts) if a["fault"] != b["fault"]]
        # Observe the destination and operating stock independently of the
        # last plan ticket, which may have moved on to another survey.
        def sites(sample):
            return [dict(x=m["x"], y=m["y"], kind=m["kind"], hp=m["hp"], connected=m["connected"],
                         ore=sample["topology"]["cells"][m["y"] + 1][m["x"]],
                         staffed=bool(sample["crew"]["assigned"][i // 8] & (1 << (i % 8))))
                    for i, m in enumerate(sample["machines"])]
        def terrain(a, b):
            return [(x, y, left, right)
                    for y, (old, new) in enumerate(zip(a["topology"]["cells"], b["topology"]["cells"]))
                    for x, (left, right) in enumerate(zip(old, new))
                    if left != right and max(left, right) >= 128]
        def account(sample):
            return dict(shift=sample["shift"], house=sample["house_cash"], fault=sample["fault"],
                        shaft=sample["topology"]["shaft_bottom"], bunker=sample["crew"]["bunker"],
                        plan=sample["plan"], sites=sites(sample),
                        **{k: sample["mine"][k] for k in ("cash", "sold", "revenue", "wages_paid", "debt")})
        yield dict(name=trace["case"]["name"], setup=trace["case"], rom_sha256=trace["rom_sha256"],
                   starting=account(first), ending=account(end), faults=fault_events,
                   paid_job_income=trace["paid_job_income"], construction_cells=terrain(first, end),
                   last_sale=max((b["shift"] for a, b in zip([first] + shifts, shifts)
                                  if a["mine"]["sold"] != b["mine"]["sold"]), default=None),
                   returned=account(states["return"]) if "return" in states else None,
                   withdrawn=account(states["withdrawn"]) if "withdrawn" in states else None)


def paired_native(rows):
    groups = defaultdict(dict)
    excluded = {"name", "mode"}
    for row in rows:
        if row.get("incomplete"):
            continue
        case = row["setup"]
        group = tuple(sorted((key, value) for key, value in case.items() if key not in excluded))
        groups[group][case["mode"]] = row
    result = []
    for group in groups.values():
        for priority in range(1, 5):
            project, standing = group.get(priority), group.get(priority | 8)
            if not project or not standing:
                continue
            metrics = ("house", "sold", "revenue", "wages_paid", "debt", "shaft")
            a, b = project["ending"], standing["ending"]
            result.append(dict(
                project=project["name"], standing=standing["name"],
                project_last_sale=project["last_sale"], standing_last_sale=standing["last_sale"],
                project_faults=project["faults"], standing_faults=standing["faults"],
                ending_difference={key: b[key] - a[key] for key in metrics},
                construction_cells_project=len(project["construction_cells"]),
                construction_cells_standing=len(standing["construction_cells"]),
                project_spent=a["plan"]["spent"], standing_spent=b["plan"]["spent"],
            ))
    return result


def baseline_comparison(before, after):
    prior = {case["name"]: case for case in before if not case.get("incomplete")}
    fields = ("starting", "ending", "faults", "paid_job_income", "construction_cells", "last_sale")
    comparison = []
    for case in after:
        name = case["name"]
        if name not in prior or case.get("incomplete"):
            continue
        changes = [field for field in fields if case[field] != prior[name][field]]
        comparison.append(dict(case=name, changed=changes))
    return comparison


def evidence(path):
    traces = []
    identities = set()
    for file in sorted(path.glob("*/trace.json")):
        raw = file.read_bytes()
        trace = json.loads(raw)
        assert "end" in trace["states"], file
        identities.add((trace["rom_sha256"], trace["symbols_sha256"], trace["emulator"]))
        traces.append(dict(file=file.relative_to(path.parent).as_posix(),
                           sha256=sha256(raw).hexdigest(), shifts=trace["case"]["horizon"]))
    assert len(identities) == 1, path
    rom, symbols, emulator = identities.pop()
    return dict(rom_sha256=rom, symbols_sha256=symbols, pyboy=emulator,
                shifts=sum(trace["shifts"] for trace in traces), traces=traces)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--model", type=Path)
    parser.add_argument("--native", type=Path)
    parser.add_argument("--baseline-native", type=Path)
    parser.add_argument("--long", type=Path)
    parser.add_argument("--manifest", type=Path, help="Write a checksum index for the model and native traces")
    args = parser.parse_args()
    if args.manifest and not (args.native and args.model and args.long):
        parser.error("--manifest requires --model, --native and --long")
    rows = model_summary(args.model) if args.model else []
    native = list(standing_native(args.native)) if args.native else []
    baseline = list(standing_native(args.baseline_native)) if args.baseline_native else []
    data = dict(model=rows, model_pairs=model_pairs(rows), native=native,
                native_pairs=paired_native(native),
                build001=baseline_comparison(baseline, native))
    args.output.write_text(json.dumps(data, indent=2) + "\n")
    if args.manifest:
        manifest = dict(
            model=dict(file=args.model.name, sha256=sha256(args.model.read_bytes()).hexdigest(),
                       cases=len(rows), shifts=sum(row["shifts"] for row in rows)),
            native=evidence(args.native), extended=evidence(args.long),
        )
        if args.baseline_native:
            manifest["baseline"] = evidence(args.baseline_native)
        args.manifest.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"{len(rows)} model trials, {len(data['model_pairs'])} model pair groups, "
          f"{len(data['native'])} native traces")


if __name__ == "__main__":
    main()
