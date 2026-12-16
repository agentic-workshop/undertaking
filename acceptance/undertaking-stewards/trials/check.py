#!/usr/bin/env python3
"""Check the retail pad evidence for the required mandate outcomes."""

import argparse
import hashlib
import json
from pathlib import Path

CLOSED = 0
BELT = 1
RAID = 2
STRIKE = 3
DRY = 4
COMPLETE = 3
WITHDRAWN = 4
POST_ENDED = 5
LIMIT_USED = 22
HEW = 14
DRILL = 1
TURRET = 4
REPAIR = 13


def get(root, name):
    result = json.loads((root / name / "trace.json").read_text())
    assert "end" in result["states"], name
    return result


def states(root, name):
    return get(root, name)["states"]


def timeline(record):
    return [value for key, value in record.items() if key.startswith("shift-")]


def equipment(sample):
    return {(m["x"], m["y"], m["kind"]) for m in sample["machines"]}


def posted(sample, x, y, kind):
    for i, m in enumerate(sample["machines"]):
        if (m["x"], m["y"], m["kind"]) == (x, y, kind):
            return bool(sample["crew"]["assigned"][i // 8] & (1 << (i % 8)))
    return False


def recovered(record, prior_fault):
    samples = timeline(record)
    return any(a["fault"] == prior_fault and b["fault"] == CLOSED
               for a, b in zip(samples, samples[1:]))


def builds_after_dry(record):
    samples = timeline(record)
    dry = next(i for i, sample in enumerate(samples) if sample["fault"] == DRY)
    assert any(sample["mine"]["sold"] > samples[dry]["mine"]["sold"]
               and sample["mine"]["machine_count"] > samples[dry]["mine"]["machine_count"]
               for sample in samples[dry + 1:]), "No production recovery from dry mining"


def check_nine(root):
    no_order = states(root, "nine-control-bid")
    project = states(root, "nine-project-bid")
    standing = states(root, "nine-standing-bid")
    end = standing["end"]
    assert no_order["end"]["mine"]["sold"] < project["end"]["mine"]["sold"] < end["mine"]["sold"]
    assert no_order["end"]["house_cash"] < project["end"]["house_cash"] < end["house_cash"]
    assert project["end"]["plan"]["result"] == COMPLETE and project["end"]["fault"] == DRY
    assert equipment(end) > equipment(project["end"])
    assert posted(end, 13, 8, DRILL)
    builds_after_dry(standing)
    assert recovered(standing, BELT)

    for mode in ("project", "standing"):
        aggressive = states(root, f"nine-{mode}-bid-aggressive")
        stalled = aggressive["end"]
        assert stalled["crew"]["hands"] == 4 and stalled["fault"] == STRIKE
        assert stalled["mine"]["debt"] and stalled["plan"]["spent"] < stalled["plan"]["budget"]
        assert stalled["mine"]["machine_count"] == aggressive["first"]["mine"]["machine_count"]
    manual = get(root, "nine-standing-manual")
    paid = get(root, "nine-standing-paid")
    assert manual["states"]["end"]["mine"]["sold"] == paid["states"]["end"]["mine"]["sold"]
    assert manual["states"]["end"]["fault"] == paid["states"]["end"]["fault"] == STRIKE
    assert manual["paid_job_income"] == 0 and paid["paid_job_income"] == 180

    saved = states(root, "nine-standing-lifecycle")
    assert saved["shift-05"]["plan"] == saved["reloaded"]["plan"]
    assert saved["shift-05"]["topology"] == saved["reloaded"]["topology"]
    assert saved["end"]["plan"]["result"] == WITHDRAWN
    assert saved["withdrawn"]["plan"]["spent"] == saved["end"]["plan"]["spent"]
    recalled = states(root, "nine-standing-recalled")
    assert recalled["end"]["plan"]["result"] == POST_ENDED and recalled["end"]["steward"] == 0
    assert recalled["recalled"]["plan"]["spent"] == recalled["end"]["plan"]["spent"]


def check_away(root):
    dormant = states(root, "red-standing-dormant")
    away = timeline(dormant)
    assert all(sample["where"] == sample["active"] == 2 for sample in away)
    assert equipment(dormant["end"]) > equipment(dormant["first"])
    assert posted(dormant["end"], 3, 8, DRILL) and recovered(dormant, BELT)
    returned = dormant["return"]
    assert returned["active"] == returned["where"] == 1
    assert equipment(returned) >= equipment(dormant["end"])
    assert returned["mine"]["sold"] >= dormant["end"]["mine"]["sold"]

    project = states(root, "red-project-fuel-cold")
    standing = states(root, "red-standing-fuel-cold")
    assert project["first"]["crew"]["bunker"] == standing["first"]["crew"]["bunker"] == 0
    assert project["end"]["mine"]["sold"] == project["first"]["mine"]["sold"]
    assert standing["end"]["mine"]["sold"] > standing["first"]["mine"]["sold"]
    assert any(sample["plan"]["work"] == HEW for sample in timeline(standing))

    orphan = states(root, "orphan-standing-protection")
    project = states(root, "orphan-project-protection")
    assert posted(orphan["end"], 8, 8, TURRET)
    assert recovered(orphan, RAID) and recovered(orphan, BELT)
    assert orphan["end"]["mine"]["sold"] > project["end"]["mine"]["sold"]
    assert orphan["end"]["plan"]["spent"] > project["end"]["plan"]["spent"]


def check_identity(root, rom):
    identity = tuple(hashlib.sha256(file.read_bytes()).hexdigest()
                     for file in (rom, rom.with_suffix(".noi")))
    files = sorted(root.glob("*/trace.json"))
    assert files, root
    for file in files:
        data = json.loads(file.read_text())
        assert (data["rom_sha256"], data["symbols_sha256"]) == identity, file
        assert data["pad"]["final"] and "end" in data["states"], file
        assert len(timeline(data["states"])) == data["case"]["horizon"], file
        assert all(not measurement["looking"] for measurement in timeline(data["states"])), file
    return len(files)


def compare_routes(reference, candidate):
    names = {file.parent.name for file in candidate.glob("*/trace.json")}
    assert names and names == {file.parent.name for file in reference.glob("*/trace.json")}
    observations = 0
    for name in sorted(names):
        a, b = get(reference, name), get(candidate, name)
        for field in ("case", "paid_job_income", "fixture_sha256"):
            assert a[field] == b[field], (name, field)
        left, right = a["states"], b["states"]
        assert left.keys() == right.keys(), name
        for label, observation in left.items():
            actual = right[label]
            assert observation.keys() == actual.keys(), (name, label)
            changed = [key for key, value in observation.items() if value != actual[key]]
            assert not changed, (name, label, changed)
        observations += len(left)
    print(f"PASS: {len(names)} matched controller routes and {observations} identical state snapshots")


def shape(sample):
    return tuple(tuple(cell if cell >= 128 else 0 for cell in row)
                 for row in sample["topology"]["cells"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native", type=Path)
    parser.add_argument("--long", type=Path)
    parser.add_argument("--rom", type=Path, help="Verify provenance against this ROM and adjoining NOI")
    parser.add_argument("--reference", type=Path, help="Compare all recorded state to a previous matrix")
    parser.add_argument("--reference-long", type=Path, help="Compare all recorded state to a previous extended run")
    args = parser.parse_args()
    if args.reference_long and not args.long:
        parser.error("--reference-long requires --long")
    if args.rom:
        count = check_identity(args.native, args.rom)
        if args.long:
            count += check_identity(args.long, args.rom)
        print(f"PASS: ROM and NOI identity, controller input and complete horizons in {count} traces")

    check_nine(args.native)
    check_away(args.native)
    for seed in ("1629", "c31d"):
        standing = states(args.native, f"deed-{seed}-standing")
        project = states(args.native, f"deed-{seed}-project")
        assert standing["end"]["mine"]["sold"] > project["end"]["mine"]["sold"]
        assert recovered(standing, RAID)
        builds_after_dry(standing)
    if args.long:
        extended = states(args.long, "nine-standing-bid")
        samples = timeline(extended)
        reached = next(i for i, sample in enumerate(samples) if sample["plan"]["result"] == LIMIT_USED)
        last = samples[reached]
        for sample in samples[reached:]:
            assert sample["plan"]["spent"] == sample["plan"]["budget"] == last["plan"]["budget"]
            assert sample["plan"]["result"] == LIMIT_USED and shape(sample) == shape(last)
    if args.reference:
        compare_routes(args.reference, args.native)
    if args.reference_long:
        compare_routes(args.reference_long, args.long)
    print("PASS: native construction, cash and wages, dormant work, reload, withdrawal, "
          "recall, cold coal recovery and automatic restart")


if __name__ == "__main__":
    main()
