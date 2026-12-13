"""Build the R8 host experiment, regenerate and verify the census."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import json
from operator import itemgetter
from pathlib import Path
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REFERENCE = ("51A7", "EC1C", "FD10", "0045", "66D5", "0000", "FFFF")
POLICIES = (
    "bare_wait", "bare_work", "one_wait", "one_work", "two_wait", "two_work",
    "property", "rail", "glass", "property_maintained", "glass_maintained",
)
SHIFTS = (12, 24, 48)
DESIGN = tuple(product(POLICIES, SHIFTS))
MONEY = (
    "house_cash", "home_drawn", "home_delivered", "red_delivered", "wages", "rent",
    "fares", "glass_sales", "common_capital", "branch_capital", "input_cost",
    "maintenance", "raw_stock_offer", "home_till", "red_till", "home_bag", "red_bag",
    "home_remit", "red_remit", "note_due", "note_paid",
)
QUANTITIES = (
    "extracted", "home_stock", "red_stock", "orders", "refused", "short_cash", "closed",
    "travel", "wait", "jobs", "batches", "plots", "support", "rail_saved", "probe_cost",
    "probe_shifts", "probe_receipts", "lease_quote", "three_lease_quote", "rail_quote",
)
MILESTONES = ("home_gallery", "red_lease", "red_gallery", "red_ready", "city_arrival", "project_ready", "payback")
FIELDS = MONEY + QUANTITIES + MILESTONES
INDEX = {field: index for index, field in enumerate(FIELDS)}
MATCHES = (
    ("one_wait", "bare_wait"), ("one_work", "bare_work"), ("two_wait", "one_wait"),
    ("two_work", "one_work"), ("two_wait", "bare_work"), ("property", "one_wait"),
    ("property_maintained", "one_wait"), ("rail", "one_wait"), ("glass", "one_wait"),
    ("glass_maintained", "one_wait"), ("glass_maintained", "two_wait"),
)


def describe(histogram):
    """Use nearest-rank percentiles, with no rounding until the reported mean."""
    count = histogram.total()
    if not count:
        return {"count": 0}
    total = sum(value * n for value, n in histogram.items())
    ranks = [(count * p + 99) // 100 for p in (10, 50, 90)]
    observed = []
    seen = 0
    for value, n in sorted(histogram.items()):
        seen += n
        while len(observed) < len(ranks) and seen >= ranks[len(observed)]:
            observed.append(value)
    return dict(count=count, sum=total, mean=round(total / count, 3),
                min=min(histogram), p10=observed[0], median=observed[1],
                p90=observed[2], max=max(histogram))


class Cohort:
    def __init__(self):
        self.metrics = [Counter() for _ in FIELDS]
        self.probe = Counter()
        self.counts = Counter()
        self.faults = {"home": Counter(), "red": Counter(), "workshop": Counter()}

    def add(self, values, status, leases, faults):
        for hist, number in zip(self.metrics, values):
            hist[number] += 1
        cash, _, home, red, wages, rent, fares, sales, _, capital, inputs, repairs = values[:12]
        self.probe[status] += 1
        self.counts["any_refusal"] += values[INDEX["refused"]] > 0
        self.counts["any_short_cash"] += values[INDEX["short_cash"]] > 0
        self.counts["any_house_wage"] += wages > 0
        self.counts["house_cash_covers_three_base_prices"] += cash >= values[INDEX["three_lease_quote"]]
        self.counts["three_leases_at_probe"] += leases == 3
        self.counts["complete_probe_with_starting_purse"] += status == "ok" and cash >= values[INDEX["probe_cost"]]
        self.counts["branch_expenditures_covered"] += capital > 0 and red + rent + fares + sales >= capital + inputs + repairs
        self.counts["any_home_dividend"] += home > 0
        self.counts["any_red_dividend"] += red > 0
        for lease, fault in zip(self.faults, faults):
            self.faults[lease][fault] += 1

    def report(self):
        for field, hist in zip(MILESTONES, self.metrics[-len(MILESTONES):]):
            self.counts[field + "_reached"] = hist.total() - hist.pop(255, 0)
        return {
            "metrics": {field: describe(hist) for field, hist in zip(FIELDS, self.metrics)},
            "counts": dict(self.counts), "probe": dict(self.probe),
            "faults": {lease: dict(hist) for lease, hist in self.faults.items()},
        }


def summarise(lines, expected_seeds):
    digest = sha256()
    header = next(lines)
    digest.update(header)
    columns = header.decode().rstrip().split(",")
    # C emits only plain ASCII fields with no commas or quoting within a cell.
    metrics = itemgetter(*(columns.index(key) for key in FIELDS))
    fault_ids = itemgetter(*(columns.index(field) for field in ("home_fault", "red_fault", "ward_fault")))
    identity = itemgetter(*(columns.index(field) for field in ("seed", "policy", "shift", "probe_status", "probe_leases")))
    opening = itemgetter(*(columns.index(field) for field in ("opening_ticks", "start_till", "signed_balance",
                                                              "drum", "installation", "repaired_till")))
    openings = defaultdict(Counter)
    cohorts = {design: Cohort() for design in DESIGN}
    reference_rows = defaultdict(list)
    matches = {(a, b, h): (Counter(), Counter()) for (a, b), h in product(MATCHES, SHIFTS)}
    seen = set()
    latest = {}
    current_seed = None
    for number, line in enumerate(lines):
        digest.update(line)
        cells = line.decode().rstrip().split(",")
        if len(cells) != len(columns):
            raise ValueError(f"Truncated data at row {number + 2}")
        seed, policy, shift, status, leases = identity(cells)
        shift = int(shift)
        key = (policy, shift)
        if key != DESIGN[number % len(DESIGN)]:
            raise ValueError(f"Unexpected policy order at {seed} {key}")
        if key == DESIGN[0]:
            if seed in seen or (expected_seeds == 65536 and int(seed, 16) != len(seen)):
                raise ValueError(f"Unexpected seed {seed}")
            current_seed = seed
            seen.add(seed)
            latest.clear()
            for key_name, value in zip(("ticks", "start_till", "signed_balance", "drum", "installation",
                                        "repaired_till"), opening(cells)):
                openings[key_name][int(value)] += 1
        elif seed != current_seed:
            raise ValueError(f"Unexpected seed {seed} within {current_seed} checkpoint group")
        if seed in REFERENCE:
            reference_rows[seed].append(line)
        values = tuple(map(int, metrics(cells)))
        cohorts[key].add(values, status, int(leases), tuple(map(int, fault_ids(cells))))
        latest[key] = (values[0], status == "ok")
        if len(latest) == len(DESIGN):
            for (a, b, h), (cash, outcomes) in matches.items():
                x, ax = latest[a, h]
                y, by = latest[b, h]
                cash[x - y] += 1
                outcomes["both" if ax and by else "only_first" if ax else "only_second" if by else "neither"] += 1
    if len(seen) != expected_seeds or len(latest) != len(DESIGN) or set(reference_rows) != set(REFERENCE):
        raise ValueError("Incomplete census or missing reference deeds")

    result = {
        "seeds": len(seen), "checkpoints": len(seen) * len(DESIGN), "raw_sha256": digest.hexdigest(),
        "opening": {key: describe(hist) for key, hist in openings.items()},
        "strategies": {p: {str(h): cohorts[p, h].report() for h in SHIFTS} for p in POLICIES},
        "matched": {
            a + "_vs_" + b: {
                str(h): {
                    "cash_difference": describe(matches[a, b, h][0]),
                    "first_has_more_cash": sum(n for change, n in matches[a, b, h][0].items() if change > 0),
                    "equal_cash": matches[a, b, h][0][0],
                    "probe_completion": dict(matches[a, b, h][1]),
                }
                for h in SHIFTS
            }
            for a, b in MATCHES
        },
    }
    reference = header + b"".join(line for seed in REFERENCE for line in reference_rows[seed])
    return (json.dumps(result, indent=2, sort_keys=True) + "\n").encode(), reference


def build(directory):
    binary = directory / "campaign-returns"
    subprocess.run([
        "make", "-C", str(ROOT / "mine"), "-f", "Makefile",
        "-f", str(HERE / "returns.mk"), "campaign-returns", f"RETURNS_BINARY={binary}",
    ], check=True, stdout=sys.stderr)
    return binary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_mutually_exclusive_group()
    commands.add_argument("--write", action="store_true", help="replace the validated census and reference files")
    commands.add_argument("--sample", type=int, metavar="N", help="summarise N deeds rather than verify the census")
    commands.add_argument("--trace", nargs=2, metavar=("SEED", "POLICY"), help="replay a single seed and policy")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="ono143-") as temp:
        binary = build(Path(temp))
        if args.trace:
            subprocess.run([binary, "--trace", *args.trace], check=True)
            return
        seeds = args.sample if args.sample is not None else 65536
        with subprocess.Popen([binary, str(seeds)], stdout=subprocess.PIPE) as run:
            try:
                result, reference = summarise(run.stdout, seeds)
            except BaseException:
                run.kill()
                raise
            if run.wait():
                raise subprocess.CalledProcessError(run.returncode, run.args)
    if args.sample is not None:
        print(result.decode(), end="")
        return
    for name, data in (("results.json", result), ("reference.csv", reference)):
        path = HERE / name
        if args.write:
            path.write_bytes(data)
        elif path.read_bytes() != data:
            raise SystemExit(f"Rebuilt output differs from {name}")
    print(f"Verified {seeds:,} deeds, {seeds * len(DESIGN):,} matching checkpoints and seven reference deeds.")


if __name__ == "__main__":
    main()
