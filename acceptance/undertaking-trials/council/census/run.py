"""Reproduce the ONO-166 matched census of all 65,536 fresh deeds."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
COUNCIL = HERE.parent
spec = importlib.util.spec_from_file_location("ono_council_matrix", COUNCIL / "run.py")
council = importlib.util.module_from_spec(spec)
spec.loader.exec_module(council)


DEEDS = 1 << 16
SHARD = 8192
NAMED = {0x51A7, 0xEC1C, 0xFD10, 0x0045, 0x66D5, 0, 0xFFFF}
CAP = 210
EXTENDED_CAP = 300
LONG_CAP = 1024
ARMS = {
    "classic_warden": (2, "warden", 0, 0, 0),
    "classic_estate": (2, "estate", 0, 0, 0),
    "playable_warden_hold_raw": (2, "warden", 31, 0, 1),
    "playable_estate_prepared": (2, "estate", 31, 256, 0),
    "playable_warden": (2, "warden", 31, 0, 0),
    "playable_estate": (2, "estate", 31, 0, 0),
    "playable_early_office": (2, "guarded", 31, 0, 0),
    "first_trial_warden": (3, "warden", 31, 0, 0),
    "first_trial_estate": (3, "estate", 31, 0, 0),
    "first_trial_early_office": (3, "guarded", 31, 0, 0),
}
PAIRS = {
    "ordinary_classic_to_playable": ("classic_warden", "playable_warden"),
    "ordinary_playable_sell_to_hold": ("playable_warden", "playable_warden_hold_raw"),
    "estate_classic_to_playable": ("classic_estate", "playable_estate"),
    "estate_first_trial_to_playable": ("first_trial_estate", "playable_estate"),
    "early_office_first_trial_to_playable": ("first_trial_early_office", "playable_early_office"),
    "playable_estate_to_early_office": ("playable_estate", "playable_early_office"),
    "playable_estate_to_prepared": ("playable_estate", "playable_estate_prepared"),
}
OUTCOMES = ("both", "warden_only", "ownership_only", "neither")
FIELDS = (
    "final_shift cash min_cash owned cash_refused work clock election_cash "
    "opening_cash pit_received ward_received raw_sale_cash upkeep tonic_cost tonic_used "
    "tonic_cash_refused tonic_stock_refused"
).split()
MILESTONES = ("winning_shift", "both_shift", "election_shift", "ownership_shift")
PAIR_FIELDS = ("final_shift", "cash", "min_cash", "owned")
EXAMPLE_FIELDS = (
    "final_shift", "cash", "min_cash", "owned", "catalog", "election", "summit", "clock", "stop"
)
STRINGS = {"seed", "group", "policy", "stop", "deadline_blocker"}


def build(directory, cap, final_shift=None, *, upkeep=None):
    directory.mkdir()
    upkeep = cap if upkeep is None else upkeep
    flags = [f"council_defines=-DTRIAL_CHAPEL_CAP={cap} -DTRIAL_UPKEEP_CAP={upkeep}"]
    if final_shift:
        source = (COUNCIL / "council.c").read_text()
        substitutions = {
            f"enum {{ LIMIT_SHIFT={CAP}, LIMIT_ORDERS=1600, ": (
                f"static unsigned LIMIT_SHIFT={final_shift};\nstatic unsigned census_recovery;\n"
                "enum { LIMIT_ORDERS=4096, "
            ),
            "if (run.policy==WARDEN) must(ACT_WORK,0);":
                "if (run.policy==WARDEN || census_recovery) must(ACT_WORK,0);",
            "    claim_workshops(WARDS);": "    if (!census_recovery) claim_workshops(WARDS);",
            'play(seed,save,"trace",policy,rules,gift,funding,1);':
                'play(seed,save,"trace",policy,rules,gift,funding,0);',
        }
        for old, new in substitutions.items():
            assert source.count(old) == 1, old
            source = source.replace(old, new)
        copy = directory / "extended.c"
        copy.write_text(source)
        flags.append(f"census_defines=-DCENSUS_FOLLOWUP -DCENSUS_COUNCIL_SOURCE='\"{copy}\"'")
    subprocess.run([
        "make", "-s", "-C", council.ROOT / "mine", "-f", "Makefile", "-f", COUNCIL / "Makefile",
        "-f", HERE / "Makefile", f"council_work={directory}", *flags, "campaign-council-census",
    ], check=True)
    return directory / "census"


def run_shard(job):
    exe, start, *options = job
    target = exe.parent / f"{start:05d}.csv"
    with target.open("wb") as stream:
        subprocess.run([exe, str(start), str(start + SHARD), *options], stdout=stream, check=True)


def generate(work):
    binaries = [build(work / str(cap), cap) for cap in (2, 3)]
    jobs = [(exe, start) for exe in binaries for start in range(0, DEEDS, SHARD)]
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(run_shard, jobs))


def read_rows(stream):
    for row in csv.DictReader(stream):
        yield {field: value if field in STRINGS else int(value) for field, value in row.items()}


def histogram_points(counts):
    total = counts.total()
    if not total:
        return None
    ranks = (1, (total + 9) // 10, (total + 1) // 2, total // 2 + 1, (9 * total + 9) // 10, total)
    results = []
    seen = 0
    for value, frequency in sorted(counts.items()):
        seen += frequency
        while len(results) < len(ranks) and seen >= ranks[len(results)]:
            results.append(value)
    low, p10, left, right, p90, high = results
    return [low, p10, left if total % 2 else (left + right) / 2, p90, high]


def outcome(row):
    return OUTCOMES[(0 if council.win(row) else 2) + (0 if council.full(row) else 1)]


def audit(row, seed, arm):
    _, policy, rules, gift, hold = arm
    assert (row["seed"], row["group"], row["policy"], row["rules"], row["gift"], row["hold_raw"]) == (
        seed, "all", policy, rules, gift, hold
    )
    assert row["opening_cash"] + gift + row["income"] == row["cash"] + row["outlay"]
    assert row["ward_gross"] == row["ward_received"] + row["upkeep"] + row["ward_pending"]
    assert row["income"] == row["ward_received"] + row["pit_received"] + row["raw_sale_cash"] + row["work"] * 9
    assert row["owned"] == row["leases"] + row["blocks"] <= row["catalog"]
    assert (row["owned"] == row["catalog"]) == council.full(row)
    assert not row["wake"] or row["final_shift"] + row["clock"] == row["wake"] + 28 + row["chapel_offers"] * 5
    assert row["ending"] in (0, 1, 4) and (row["ending"] or row["final_shift"] == CAP)
    assert not council.win(row) or (row["election"] > 0 and row["summit"] > 0 and row["answers"] == 3)
    assert row["election"] or not row["bond"]
    if policy == "warden":
        assert (row["leases"], row["blocks"], row["chapel_trips"], row["upkeep"]) == (3, 0, 0, 0)


def profile_counts(row):
    won, full = council.win(row), council.full(row)
    return {
        "deeds": True,
        "wardens": won,
        "full": full,
        **{key: key == outcome(row) for key in OUTCOMES},
        "buyable_majority": row["owned"] * 2 > row["catalog"],
        "map_majority": row["owned"] * 2 > 143,
        "elected": row["election"] > 0,
        "summit_reached": row["summit"] > 0,
        "study_cap": row["ending"] == 0,
        "devoured_clock": row["ending"] == 4 and row["clock"] == 0,
        "devoured_rite": row["ending"] == 4 and row["clock"] > 0,
        "tonic_market_stockout": row["tonic_stock_refused"] > 0,
        "tonic_market_cash_refusal": row["tonic_cash_refused"] > 0,
        "tonic_cannot_extend_window": row["tonic_short_window"] > 0,
        "stand_cash_refusal": row["stand_cash_refused"] > 0,
        "hit_zero_cash": row["min_cash"] == 0,
        **{f"deadline_{key}": row["deadline_blocker"] == key
           for key in ("rite_stock", "rite_cash", "surety_cash", "votes", "travel")},
    }


class Profile:
    def __init__(self, all_deeds):
        self.counts = Counter()
        self.metrics = {field: Counter() for field in (FIELDS if all_deeds else council.COLUMNS)}
        self.milestones = {field: Counter() for field in MILESTONES} if all_deeds else {}
        self.examples = {}
        self.capped = []
        self.other_ordinary = []

    def record(self, row, counts):
        self.counts.update(counts)
        for field, histogram in self.metrics.items():
            histogram[row[field]] += 1
        if not self.milestones:
            return
        milestones = (row["final_shift"] if council.win(row) else 0,
                      row["final_shift"] if outcome(row) == "both" else 0,
                      row["election"], row["full_shift"])
        for (field, histogram), value in zip(self.milestones.items(), milestones, strict=True):
            if value:
                histogram[value] += 1
                self.example(f"{field}_earliest", row, value, min)
                self.example(f"{field}_latest", row, value, max)
        if row["deadline_blocker"] != "none":
            self.example(f"deadline_{row['deadline_blocker']}", row, 0, min)
        if not row["ending"]:
            self.capped.append(row["seed"])
        if row["policy"] == "warden" and not council.win(row):
            self.other_ordinary.append(row["seed"])

    def example(self, key, row, value, choose):
        prior = self.examples.get(key)
        if prior is None or (value != prior[0] and choose(value, prior[0]) == value):
            self.examples[key] = (value, [row["seed"], *(row[field] for field in EXAMPLE_FIELDS)])

    def output(self):
        return {
            "counts": dict(self.counts),
            "metrics": {field: histogram_points(histogram) for field, histogram in
                        (self.metrics | self.milestones).items()},
            "examples": {key: example for key, (_, example) in self.examples.items()},
            "study_cap_deeds": self.capped,
            "ordinary_non_warden_deeds": self.other_ordinary,
        }


class Pair:
    def __init__(self):
        self.transitions = [[0] * len(OUTCOMES) for _ in OUTCOMES]
        self.same_order_checksum = 0
        self.metrics = {field: Counter() for field in PAIR_FIELDS}

    def record(self, left, right):
        self.transitions[OUTCOMES.index(outcome(left))][OUTCOMES.index(outcome(right))] += 1
        self.same_order_checksum += left["order_signature"] == right["order_signature"]
        for field, histogram in self.metrics.items():
            histogram[right[field] - left[field]] += 1

    def output(self):
        return {"outcome_transitions": self.transitions, "same_order_checksum": self.same_order_checksum,
                "right_minus_left": {field: histogram_points(histogram) for field, histogram in self.metrics.items()}}


def cohorts():
    ordered = (((0x9E37 + i * 40503) % DEEDS) for i in range(DEEDS))
    eligible = (seed for seed in ordered if seed not in NAMED)
    groups = {next(eligible): "sample" for _ in range(council.SAMPLE)}
    groups.update({next(eligible): "holdout" for _ in range(council.HOLDOUT)})
    groups.update({seed: "named" for seed in NAMED})
    return groups


def verify_profile(profile, expected, label):
    counts = profile.counts.keys() & expected.keys()
    for field in counts:
        assert profile.counts[field] == int(expected[field]), (*label, field)
    for field, histogram in profile.metrics.items():
        _, p10, middle, p90, _ = histogram_points(histogram)
        assert expected[field] == f"{p10}/{middle}/{p90}", (*label, field)
    return counts | profile.metrics.keys()


def verify_controls(profiles):
    with (COUNCIL / "matrix.csv").open(newline="") as stream:
        accepted = {
            (int(row["chapel_cap"]), int(row["upkeep_cap"]), row["group"], row["policy"],
             int(row["mask"]), int(row["gift"]), int(row["hold_raw"])): row for row in csv.DictReader(stream)
        }
    matched = 0
    fields = None
    for (group, arm), profile in profiles.items():
        if group == "all":
            continue
        cap, *parameters = ARMS[arm]
        caps = (2, 3) if parameters[1] == 0 else (cap,)
        for reference in caps:
            expected = accepted[reference, reference, group, *parameters]
            checked = verify_profile(profile, expected, (group, arm, reference))
            assert fields is None or fields == checked
            fields = checked
            matched += 1
    return {"summary_rows": matched, "fields_per_row": len(fields), "fields": sorted(fields)}


def follow_cap(work, profiles):
    results = {}
    waiting = {}
    state_columns = ("agitation", "qualified_wards", "surety", "place", "ward_1_fault", "ward_2_fault",
                     "ward_3_fault", "ward_4_fault")
    ledger_fields = ("final_shift", "owned", "catalog", "ending", "clock", "stop", "deadline_blocker")
    comparison_fields = ("wake", "cash", "income", "owned", "ward_received", "pit_received", "repair_count",
                         "election", "work")

    def replay(exe, seed, parameters, mode="--trace"):
        run = subprocess.run([exe, mode, seed, *map(str, parameters), "-"], capture_output=True,
                             check=True, text=True)
        rows = list(read_rows(io.StringIO(run.stdout)))
        assert all(row["seed"] == seed for row in rows)
        return rows, [[int(value) for value in line.split(",")] for line in run.stderr.splitlines()]

    for arm, (cap, policy, rules, gift, hold) in ARMS.items():
        seeds = profiles["all", arm].capped
        if not seeds:
            continue
        directory = work / f"cap{EXTENDED_CAP}-{cap}"
        exe = directory / "census" if directory.exists() else build(directory, cap, EXTENDED_CAP)
        cases = []
        for seed in seeds:
            parameters = (policy, rules, gift, hold)
            (row,), (state,) = replay(exe, seed, parameters)
            cases.append([seed, outcome(row), *(row[field] for field in ledger_fields)])
            if row["ending"]:
                continue
            directory = work / f"cap{LONG_CAP}-{cap}"
            long_exe = directory / "census" if directory.exists() else build(directory, cap, LONG_CAP)
            (long_row,), (long_state,) = replay(long_exe, seed, parameters)
            (paused, rescue), (paused_state, rescue_state) = replay(exe, seed, parameters, "--recover")
            assert row == paused and state == paused_state
            waiting.setdefault(arm, {})[seed] = {
                "at_300": [*(row[field] for field in comparison_fields), state],
                "wait": [outcome(long_row), *(long_row[field] for field in ledger_fields),
                         *(long_row[field] for field in comparison_fields), long_state],
                "work": [outcome(rescue), *(rescue[field] for field in ledger_fields),
                         *(rescue[field] for field in comparison_fields), rescue_state],
            }
        results[arm] = {"outcomes": dict(Counter(case[1] for case in cases)), "deeds": cases}
    return {
        "cap": EXTENDED_CAP,
        "columns": ["seed", "outcome", *ledger_fields],
        "arms": results,
        "persistent_cases": {
            "cap": LONG_CAP,
            "state_columns": state_columns,
            "at_300_columns": [*comparison_fields, "state"],
            "wait_and_work_columns": ["outcome", *ledger_fields, *comparison_fields, "state"],
            "arms": waiting,
        },
    }


def summarize(work):
    groups = cohorts()
    profiles = {(group, arm): Profile(group == "all")
                for group in ("all", "sample", "holdout", "named") for arm in ARMS}
    pairs = {(group, label): Pair() for group in ("all", "sample", "holdout") for label in PAIRS}
    digests = {cap: hashlib.sha256() for cap in (2, 3)}
    for start in range(0, DEEDS, SHARD):
        paths = {cap: work / str(cap) / f"{start:05d}.csv" for cap in digests}
        for cap, path in paths.items():
            with path.open("rb") as stream:
                for block in iter(lambda: stream.read(1 << 20), b""):
                    digests[cap].update(block)
        with paths[2].open(newline="") as playable, paths[3].open(newline="") as first:
            lines = {2: read_rows(playable), 3: read_rows(first)}
            for deed in range(start, start + SHARD):
                seed = f"{deed:04X}"
                group = groups.get(deed)
                rows = {}
                for arm, configuration in ARMS.items():
                    row = next(lines[configuration[0]])
                    audit(row, seed, configuration)
                    rows[arm] = row
                    counts = profile_counts(row)
                    profiles["all", arm].record(row, counts)
                    if group:
                        profiles[group, arm].record(row, counts)
                assert rows["playable_warden"] == rows["first_trial_warden"], seed
                for label, (left, right) in PAIRS.items():
                    pairs["all", label].record(rows[left], rows[right])
                    if group in ("sample", "holdout"):
                        pairs[group, label].record(rows[left], rows[right])
            assert all(next(stream, None) is None for stream in lines.values())

    controls = verify_controls(profiles)
    assert all(profiles["all", arm].counts["deeds"] == DEEDS for arm in ARMS)
    return {
        "deeds_per_arm": DEEDS,
        "runs": DEEDS * len(ARMS),
        "study_cap": CAP,
        "arm_columns": ["chapel_and_upkeep_cap", "policy", "rule_mask", "extra_cash", "hold_raw"],
        "arms": ARMS,
        "outcome_order": OUTCOMES,
        "metric_order": ["minimum", "p10", "median", "p90", "maximum"],
        "example_columns": ["seed", *EXAMPLE_FIELDS],
        "all_deeds": {arm: profiles["all", arm].output() for arm in ARMS},
        "accepted_cohorts": {group: {arm: dict(profiles[group, arm].counts) for arm in ARMS}
                             for group in ("sample", "holdout")},
        "paired_arms": PAIRS,
        "paired": {group: {label: pairs[group, label].output() for label in PAIRS}
                   for group in ("all", "sample", "holdout")},
        "study_cap_followup": follow_cap(work, profiles),
        "controls": {"matrix": controls, "ordinary_exact_rows_between_caps": DEEDS,
                     "raw_sha256_by_cap": {cap: digest.hexdigest() for cap, digest in digests.items()}},
    }


def evidence_json(value, level=0):
    if isinstance(value, dict) and value:
        indent = "  " * (level + 1)
        members = [f"{indent}{json.dumps(str(key))}: {evidence_json(item, level + 1)}"
                   for key, item in value.items()]
        return "{\n" + ",\n".join(members) + "\n" + "  " * level + "}"
    line = json.dumps(value)
    if isinstance(value, (list, tuple)) and len(line) > 220:
        indent = "  " * (level + 1)
        members = [f"{indent}{evidence_json(item, level + 1)}" for item in value]
        return "[\n" + ",\n".join(members) + "\n" + "  " * level + "]"
    return line


def persist(report, write):
    target = HERE / "proof.json"
    data = evidence_json(report) + "\n"
    if write:
        target.write_text(data)
    else:
        assert target.read_text() == data, f"Evidence differs in {target.name}"
    print(f"Verified {report['runs']:,} native runs, {report['deeds_per_arm']:,} per arm, "
          f"and {report['controls']['matrix']['summary_rows']} accepted summary rows.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Refresh the census proof")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="ono-deed-census-") as scratch:
        work = Path(scratch)
        generate(work)
        persist(summarize(work), args.write)


if __name__ == "__main__":
    main()
