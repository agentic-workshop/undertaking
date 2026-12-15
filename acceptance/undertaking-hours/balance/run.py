#!/usr/bin/env python3
"""Run reproducible same-deed policy comparisons with the host executable."""
import argparse
import csv
import gzip
import io
import random
import subprocess
import sys
from collections import Counter
from pathlib import Path

POLICIES = {"mine": 0, "city": 1, "ignore": 2, "idle": 3}
FUELS = {"small": 0, "bulk": 1, "standing": 2, "pledge": 3}
REFERENCES = (0x51A7, 0xEC1C, 0xFD10, 0x0045, 0x66D5, 0x0000, 0xFFFF)


def chart(seed):
    return ((seed >> 8) ^ (seed >> 4) ^ seed ^ 12) & 15


def cohorts(per_chart, named):
    rng = random.Random(203197224)
    sample = list(range(65536))
    rng.shuffle(sample)
    by_chart = Counter()
    chosen = {}
    for seed in sample:
        if seed in named:
            continue
        map_id = chart(seed)
        if by_chart[map_id] == per_chart * 2:
            continue
        chosen[seed] = "calibration" if by_chart[map_id] < per_chart else "heldout"
        by_chart[map_id] += 1
        if sum(by_chart.values()) == per_chart * 32:
            break
    return chosen | dict.fromkeys(named, "named")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("--per-chart", type=int, default=32, help="per chart in each cohort")
    parser.add_argument("--seed", type=lambda value: int(value, 16), action="append")
    parser.add_argument("--policy", choices=POLICIES, action="append")
    parser.add_argument("--reserve", type=int, action="append")
    parser.add_argument("--fuel", choices=FUELS, action="append")
    parser.add_argument("--funding", choices=("ordinary", "credit", "both"), default="both")
    parser.add_argument("--trace", action="store_true")
    parser.add_argument("--rescue-deposit", action="store_true",
                        help="add a $24 pit transfer after settling arrears in the rescue window")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not 0 <= args.per_chart <= 2047:
        parser.error("--per-chart must be between 0 and 2047")
    if args.trace and not args.seed:
        parser.error("--trace requires an explicit --seed")
    chosen = dict.fromkeys(args.seed, "named") if args.seed else cohorts(args.per_chart, REFERENCES)
    funding = {"ordinary": (0,), "credit": (1,), "both": (0, 1)}[args.funding]
    orders = []
    options = int(args.trace) + 2 * int(args.rescue_deposit)
    for seed in chosen:
        for policy in args.policy or POLICIES:
            for credit in funding if policy in ("mine", "city") else (0,):
                for reserve in args.reserve or [12]:
                    if not 0 <= reserve <= 36:
                        parser.error("--reserve must be between 0 and 36")
                    for fuel in args.fuel or ["small"]:
                        orders.append(f"{seed} {POLICIES[policy]} {credit} {reserve} {FUELS[fuel]} {options}")
    proc = subprocess.run(
        [str(args.model)], input="\n".join(orders) + "\n", text=True,
        stdout=subprocess.PIPE, check=True,
    )
    original = csv.DictReader(io.StringIO(proc.stdout))
    rows = [dict(cohort=chosen[int(row["seed"])], **row) for row in original]
    assert len(rows) == len(orders)
    assert all(chart(int(row["seed"])) == int(row["chart"]) for row in rows)
    assert all(int(row["sane"]) for row in rows)
    if args.output:
        if args.output.suffix == ".gz":
            with args.output.open("wb") as raw, gzip.GzipFile(fileobj=raw, filename="", mode="wb", mtime=0) as stream:
                with io.TextIOWrapper(stream, encoding="utf-8", newline="") as destination:
                    write(destination, original.fieldnames, rows)
        else:
            with args.output.open("w", encoding="utf-8", newline="") as destination:
                write(destination, original.fieldnames, rows)
    else:
        write(sys.stdout, original.fieldnames, rows)


def write(out, keys, rows):
    writer = csv.DictWriter(out, fieldnames=["cohort", *keys], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


if __name__ == "__main__":
    main()
