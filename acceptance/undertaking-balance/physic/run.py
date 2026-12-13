#!/usr/bin/env python3
"""Build unchanged R8, replay the paired policies and check the checked evidence."""
import argparse
import csv
import hashlib
import io
import json
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCE = "f70fa077efb3a06794d846ba279b871b59012aa1"
REFERENCES = ("51A7", "EC1C", "FD10", "0045", "66D5", "0000", "FFFF")
ROUTES = ("hold", "raw", "raw_work", "guest", "hand", "standing", "stocked")
PAIRS = (
    ("raw", "hold"),
    ("guest", "raw"),
    ("hand", "raw"),
    ("standing", "raw"),
    ("standing", "raw_work"),
    ("standing", "hand"),
    ("stocked", "standing"),
    ("stocked", "raw"),
)
METRICS = (
    "start_cash", "start_note", "start_mine_mail", "start_ichor", "start_salt",
    "before_sale_cash", "before_sale_tonic", "cash", "note", "mine_mail", "mine_cash",
    "cash_plus_mail_less_note", "rent", "wages", "upfront", "lease", "fitting",
    "fitting_part", "hire", "inputs", "toll", "repairs", "self_repairs", "batches",
    "tonic_posted", "tonic_sold", "tonic_cash", "raw_cash", "ichor_held", "salt_held",
    "tonic_held", "ichor_in_transit", "salt_in_transit", "tonic_in_transit",
    "productive_orders", "waiting_orders", "wage_orders", "signed_orders", "merchant_visits",
)
STOPS = ("made", "stop_fault", "stop_officer", "stop_salt", "stop_ichor",
         "stop_both_inputs", "stop_toll", "stop_space")
MOVES = ("ichor_down_1", "ichor_flat_1", "ichor_up_1", "ichor_down_3", "ichor_flat_3", "ichor_up_3")


def spread(values):
    return {"min": min(values), "median": statistics.median(values), "max": max(values)}


def summarize(raw, additional):
    deeds = {}
    for row in csv.DictReader(io.StringIO(raw)):
        different = {"deed", "route"}
        score = {k: int(v) for k, v in row.items() if k not in different}
        score["signed_orders"] = sum(score[k] for k in ("productive_orders", "waiting_orders", "wage_orders"))
        score["upfront"] = sum(score[k] for k in ("lease", "fitting", "fitting_part", "hire"))
        score["cash_plus_mail_less_note"] = score["cash"] + score["mine_mail"] - score["note"]
        routes = deeds.setdefault(row["deed"], {})
        assert row["route"] not in routes
        routes[row["route"]] = score
        assert score["tonic_posted"] == score["tonic_sold"] + score["tonic_held"]
        if row["route"] in ("standing", "stocked"):
            assert sum(score[k] for k in STOPS) == 20
            assert score["batches"] == score["made"] == score["toll"] == sum(score[k] for k in MOVES[:3])
            assert score["tonic_posted"] == 2 * score["batches"]
            assert score["tonic_in_transit"] == 0

    assert tuple(deeds)[:7] == REFERENCES and len(deeds) == len(REFERENCES) + additional
    for routes in deeds.values():
        assert tuple(routes) == ROUTES
        for k in ("start_cash", "start_note", "start_mine_mail", "start_ichor", "start_salt"):
            assert len({row[k] for row in routes.values()}) == 1
        assert routes["raw_work"]["cash"] == routes["raw"]["cash"] + routes["raw_work"]["wages"]
        assert routes["raw_work"]["wages"] == 180
        assert not any(row["wages"] for key, row in routes.items() if key != "raw_work")

    overview = {}
    for name in ROUTES:
        rows = [routes[name] for routes in deeds.values()]
        overview[name] = {"median": {k: statistics.median(r[k] for r in rows) for k in METRICS}}
        first = [r["first_made"] for r in rows if r["batches"]]
        if first:
            overview[name]["first_production_shift"] = spread(first)
            overview[name]["deeds_producing"] = len(first)
        if name in ("standing", "stocked"):
            overview[name]["shift_outcomes"] = {k: sum(r[k] for r in rows) for k in STOPS}
            overview[name]["warehouse_ichor_change_with_production"] = {k: sum(r[k] for r in rows) for k in MOVES}
            overview[name]["deeds_with_mine_mail_at_end"] = sum(r["mine_mail"] != 0 for r in rows)
            overview[name]["deeds_with_officer_at_end"] = sum(r["physic_officer"] != 0 for r in rows)

    pairs = {}
    for a, b in PAIRS:
        pair = {}
        for key in ("cash", "cash_plus_mail_less_note", "batches", "signed_orders", "merchant_visits"):
            values = [routes[a][key] - routes[b][key] for routes in deeds.values()]
            pair[key] = {**spread(values), "ahead": sum(v > 0 for v in values), "tied": values.count(0)}
        pairs[f"{a}_minus_{b}"] = pair

    example = next((code for code, routes in deeds.items() if routes["stocked"]["ichor_up_3"]), None)
    return dict(source=SOURCE, shifts=[22, 42], deeds=len(deeds), added_deeds=additional,
                pairs=pairs, route=overview, example_positive_ichor_despite_production=example,
                case_rows_sha256=hashlib.sha256(raw.encode()).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--sample", type=int, metavar="N", help="add N deeds to the seven references and print a summary")
    options.add_argument("--trace", metavar="DEED", help="print policy and stock traces for one hexadecimal deed")
    options.add_argument("--write", action="store_true", help="regenerate the three checked outputs")
    args = parser.parse_args()

    additional = 256 if args.sample is None else args.sample
    if not 0 <= additional <= 65529:
        parser.error("additional deeds must be between 0 and 65529")
    with tempfile.TemporaryDirectory(prefix="undertaking-physic-") as scratch:
        work = Path(scratch)
        source = work / "r8.tar"
        with source.open("wb") as archive:
            subprocess.run(["git", "archive", SOURCE, "mine"], cwd=ROOT, stdout=archive, check=True)
        subprocess.run(["tar", "-xf", str(source), "-C", scratch], check=True)
        binary = work / "physic"
        build = subprocess.run(["make", "-C", str(work / "mine"), "-f", "Makefile",
                                "-f", str(HERE / "physic.mk"), "campaign-physic-audit",
                                f"PHYSIC_BINARY={binary}"], stdout=subprocess.PIPE, text=True)
        if build.returncode:
            sys.stderr.write(build.stdout)
            build.check_returncode()
        if args.trace:
            subprocess.run([binary, "--trace", args.trace], check=True)
            return
        raw = subprocess.check_output([binary, str(additional)], text=True)
        summary = json.dumps(summarize(raw, additional), indent=2, sort_keys=True) + "\n"
        if args.sample is not None:
            sys.stdout.write(summary)
            return
        detail = subprocess.run([binary, "--trace", "51A7"], check=True, capture_output=True, text=True)
    reference_csv = "\n".join(raw.splitlines()[:1 + len(REFERENCES) * len(ROUTES)]) + "\n"
    assert detail.stdout == "\n".join(raw.splitlines()[:1 + len(ROUTES)]) + "\n"
    files = {"results.json": summary, "references.csv": reference_csv, "stock-51A7.csv": detail.stderr}
    if args.write:
        for name, contents in files.items():
            (HERE / name).write_text(contents, encoding="utf-8")
    else:
        for name, contents in files.items():
            if (HERE / name).read_text(encoding="utf-8") != contents:
                raise SystemExit(f"Published evidence differs from the replay in {name}.")
    print(f"PASS {len(REFERENCES)+additional} deeds × {len(ROUTES)} policies. "
          "Paired ledgers, legal refusals, action receipts and packed shifts verified.")


if __name__ == "__main__":
    main()
