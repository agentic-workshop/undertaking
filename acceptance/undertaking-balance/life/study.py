#!/usr/bin/env python3
"""Rebuild and check the ONO-142 native measurements."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REFERENCE_DEEDS = ("51A7", "EC1C", "FD10", "0045", "66D5", "0000", "FFFF")
TIME = ("first_ship", "last_ship", "first_depletion", "first_dry", "first_post", "last_post")
ECONOMY = ("sold", "gross", "operating_net", "wages", "fuel", "creditor", "creditor_due",
           "pit_setup", "house_setup", "pit_till_final", "post_delivered", "post_delivered_12",
           "post_pending_12", "post_pending_peak")
ATTENTION = ("damage_field_hp_at_last_ship", "damage_abstract_hp", "equipment_shifts",
             "field_repairs", "field_repair_bill", "officer_fixes", "officer_spent",
             "guard_saves", "officer_deaths", "return_visits", "owner_repairs",
             "owner_repair_bill", "travel_shifts", "fault_notice_delay")
STOCK = ("accessible_initial", "dormant_initial", "installed_remaining", "cargo_remaining")


def summary(rows):
    result = {}
    for field in STOCK + TIME + ECONOMY + ATTENTION:
        if field == "operating_net":
            values = [
                row["gross"] - sum(row[cost] for cost in (
                    "wages", "fuel", "creditor", "pit_service_spent", "owner_repair_bill"
                ))
                for row in rows
            ]
        elif field == "fault_notice_delay":
            values = [
                row["first_fault_known"] - row["first_fault"]
                for row in rows if row["first_fault_known"]
            ]
        else:
            values = [row[field] for row in rows]
            if field in TIME:
                values = [value for value in values if value]
        if values:
            result[field] = [min(values), statistics.median(values), max(values), sum(values), len(values)]
    result["end_causes"] = dict(sorted(Counter(r["end_cause"] for r in rows).items()))
    result["fully_mined"] = sum(not row["installed_remaining"] for row in rows)
    result["with_officer_loss"] = sum(bool(row["officer_deaths"]) for row in rows)
    result["with_owner_return"] = sum(bool(row["return_visits"]) for row in rows)
    return result


def result_files(data):
    fields = {"group", "deed", "plan", "end_cause"}
    by_group = defaultdict(lambda: defaultdict(list))
    source = csv.DictReader(io.StringIO(data.decode("ascii")))
    lines = []
    for row in source:
        group = row["group"]
        if group in ("reference", "fixture"):
            lines.append(row)
        row = {k: v if k in fields else int(v) for k, v in row.items()}
        by_group[group][row["plan"]].append(row)
        if group == "fixture":
            continue
        assert row["first_ship"] <= row["last_ship"] <= 48
        assert row["abstract_shifts"] + row["field_shifts"] == 48
        assert row["field_ticks"] == row["field_shifts"] * 64
        assert row["first_fault"] <= row["first_fault_known"]
        assert row["first_depletion"] or row["installed_remaining"]
        if row["first_field_tick"]:
            assert row["first_ship"] == (row["first_field_tick"] + 63) // 64
            assert row["last_ship"] == (row["last_field_tick"] + 63) // 64

    sampled = tuple(f"{(i << 8) | ((i * 157 + 19) & 255):04X}" for i in range(256))
    reference = by_group["reference"]
    sample = by_group["sample"]
    assert len(sample) == len(reference) == 20
    assert not set(sampled).intersection(REFERENCE_DEEDS)
    assert set(sample) == set(reference)
    for name in sample:
        assert tuple(row["deed"] for row in sample[name]) == sampled
        assert tuple(row["deed"] for row in reference[name]) == REFERENCE_DEEDS
    for group in (sample, reference):
        for a, b in (("east_field", "east_field_leave"), ("deep_field", "deep_field_leave"),
                     ("east_desk", "east_orra"), ("east_shaw", "east_shaw_return")):
            for left, right in zip(group[a], group[b], strict=True):
                for key in ("accessible_initial", "dormant_initial", "pit_setup",
                            "house_setup", "pit_till_initial", "house_initial"):
                    assert left[key] == right[key]
    fixtures = {name: rows[0]["end_cause"] for name, rows in by_group["fixture"].items()}
    assert fixtures == {"lift_broken": "equipment", "route_cut": "route_or_drill",
                        "service_arrears": "arrears"}

    result = {
        "model": "R8 host C at f70fa07",
        "full_csv_sha256": hashlib.sha256(data).hexdigest(),
        "sample_size": len(sampled),
        "reference_deeds": REFERENCE_DEEDS,
        "plan_count": len(sample),
        "trials": sum(len(rows) for group in (sample, reference) for rows in group.values()),
        "horizon_shifts": 48,
        "fixture_terminal_causes": fixtures,
        "distribution_columns": ["min", "median", "max", "sum", "observed"],
        "sample": {name: summary(rows) for name, rows in sample.items()},
    }

    # Keep each distribution on one line and preserve the field names.
    serialized = json.dumps(result, indent=2)
    serialized = re.sub(r"\[\n\s+(-?[\d.]+(?:,\n\s+-?[\d.]+)*)\n\s+\]",
                        lambda match: "[" + " ".join(match[1].split()) + "]", serialized)
    refs = io.StringIO(newline="")
    writer = csv.DictWriter(refs, fieldnames=source.fieldnames, lineterminator="\n")
    writer.writeheader()
    writer.writerows(lines)
    return {"results.json": (serialized + "\n").encode(), "reference.csv": refs.getvalue().encode()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deed", metavar="HEX", help="print every plan for one deed as CSV")
    parser.add_argument("--csv", type=Path, help="also write the complete generated CSV")
    parser.add_argument("--record", action="store_true", help="regenerate the two tracked results files")
    args = parser.parse_args()
    if args.deed and args.record:
        parser.error("--deed and --record cannot be used together")

    with tempfile.TemporaryDirectory(prefix="ono-life-") as folder:
        subprocess.run(
            ["make", "--no-print-directory", "-s", "-C", str(ROOT / "mine"),
             "-f", "Makefile", "-f", "../acceptance/undertaking-balance/life/life.mk",
             f"LIFE_TMP={folder}", "campaign-life"],
            check=True,
        )
        cmd = [str(Path(folder) / "life")]
        if args.deed:
            cmd.append(args.deed)
        raw_file = Path(folder) / "all.csv"
        with raw_file.open("wb") as stream:
            subprocess.run(cmd, stdout=stream, check=True)
        if args.csv:
            shutil.copyfile(raw_file, args.csv)
        data = raw_file.read_bytes()
        if args.deed:
            sys.stdout.buffer.write(data)
            return

        files = result_files(data)
        for name, content in files.items():
            path = HERE / name
            if args.record:
                path.write_bytes(content)
            elif not path.exists() or content != path.read_bytes():
                raise SystemExit(f"{path.name} differs from the measured R8 result")
        print("PASS 5,260 paired native trials, three failure fixtures and both evidence files")


if __name__ == "__main__":
    main()
