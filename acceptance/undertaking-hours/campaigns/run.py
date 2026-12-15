#!/usr/bin/env python3
"""Run full House of Hours profession cohorts against the actual host model."""
import argparse
import csv
import gzip
import io
from pathlib import Path
import runpy
import subprocess
import sys

OPENING = runpy.run_path(str(Path(__file__).resolve().parent.parent / "balance" / "run.py"))
PROFESSIONS = dict(zip(("miner", "industrialist", "official", "investigator"), range(4)))
STYLES = dict(zip(("prepared", "lean", "walk-away", "timed-freight", "press-on"), range(5)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("--per-chart", type=int, default=16)
    parser.add_argument("--profession", choices=PROFESSIONS, action="append")
    parser.add_argument("--style", choices=STYLES, action="append")
    parser.add_argument("--seed", type=lambda v: int(v, 16), action="append")
    parser.add_argument("--trace", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not 0 <= args.per_chart <= 2047:
        parser.error("--per-chart must be between 0 and 2047")
    if args.trace and not args.seed:
        parser.error("--trace requires an explicit --seed")
    deeds = dict.fromkeys(args.seed, "named") if args.seed else OPENING["cohorts"](
        args.per_chart, OPENING["REFERENCES"])
    inputs = [f"{seed} {PROFESSIONS[role]} {STYLES[style]} {int(args.trace)}"
              for seed in deeds for role in args.profession or PROFESSIONS
              for style in args.style or ["prepared"]]
    proc = subprocess.run([str(args.model)], input="\n".join(inputs)+"\n", text=True,
                          stdout=subprocess.PIPE, check=True)
    raw = csv.DictReader(io.StringIO(proc.stdout))
    rows = [dict(cohort=deeds[int(row["seed"])], **row) for row in raw]
    assert len(rows) == len(inputs)
    assert all(row["sane"]=="1" and int(row["chart"])==OPENING["chart"](int(row["seed"])) for row in rows)
    if not args.output:
        OPENING["write"](sys.stdout, raw.fieldnames, rows)
    elif args.output.suffix == ".gz":
        with args.output.open("wb") as target, gzip.GzipFile(fileobj=target, filename="", mode="wb", mtime=0) as stream:
            with io.TextIOWrapper(stream, encoding="utf-8", newline="") as dest:
                OPENING["write"](dest, raw.fieldnames, rows)
    else:
        with args.output.open("w", encoding="utf-8", newline="") as dest:
            OPENING["write"](dest, raw.fieldnames, rows)


if __name__ == "__main__":
    main()
