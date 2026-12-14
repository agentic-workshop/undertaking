"""Reproduce the full Estate and early-office census for every calibrated cap pair."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
from pathlib import Path
import tempfile

import run as census


CAPS = ((2, 1), (2, 2), (2, 3), (3, 1), (3, 2), (3, 3))
IN_CENSUS = {(2, 2): "playable", (3, 3): "first_trial"}
POLICIES = {"estate": "estate", "early_office": "guarded"}
GROUPS = {"all": census.DEEDS, "sample": census.council.SAMPLE, "holdout": census.council.HOLDOUT}
COUNTS = (*census.OUTCOMES, "wardens", "full", "map_majority", "devoured_clock", "devoured_rite", "study_cap")
MEDIANS = {"median_cash": "cash", "median_owned": "owned", "median_final_shift": "final_shift",
           "median_both_shift": "both_shift"}


def generate(work):
    binaries = [census.build(work / f"{chapel}-{upkeep}", chapel, upkeep=upkeep)
                for chapel, upkeep in CAPS if (chapel, upkeep) not in IN_CENSUS]
    jobs = [(exe, start, "--estate-only") for exe in binaries for start in range(0, census.DEEDS, census.SHARD)]
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(census.run_shard, jobs))


def compact(counts, group, metrics=None):
    assert counts["deeds"] == GROUPS[group]
    assert sum(counts[outcome] for outcome in census.OUTCOMES) == GROUPS[group]
    summary = {field: counts[field] for field in COUNTS}
    if metrics is not None:
        summary.update({key: metrics[field][2] if metrics[field] else None for key, field in MEDIANS.items()})
    return summary


def extract(proof, label):
    result = {}
    for policy in POLICIES:
        key = f"{label}_{policy}"
        record = proof["all_deeds"][key]
        result[policy] = {"all": compact(record["counts"], "all", record["metrics"])}
        for group in ("sample", "holdout"):
            result[policy][group] = compact(proof["accepted_cohorts"][group][key], group)
    return result


def summarize_cap(directory, caps, accepted):
    profiles = {(policy, group): census.Profile(group == "all") for policy in POLICIES for group in GROUPS}
    cohorts = census.cohorts()
    raw = hashlib.sha256()
    for start in range(0, census.DEEDS, census.SHARD):
        path = directory / f"{start:05d}.csv"
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1 << 20), b""):
                raw.update(block)
        with path.open(newline="") as stream:
            rows = census.read_rows(stream)
            for deed in range(start, start + census.SHARD):
                for policy, driver_policy in POLICIES.items():
                    row = next(rows)
                    census.audit(row, f"{deed:04X}", (caps[0], driver_policy, 31, 0, 0))
                    counts = census.profile_counts(row)
                    profiles[policy, "all"].record(row, counts)
                    group = cohorts.get(deed)
                    if group in ("sample", "holdout"):
                        profiles[policy, group].record(row, counts)
            assert next(rows, None) is None

    checked = []
    result = {}
    for policy, driver_policy in POLICIES.items():
        summary = profiles[policy, "all"].output()
        result[policy] = {"all": compact(summary["counts"], "all", summary["metrics"])}
        for group in ("sample", "holdout"):
            profile = profiles[policy, group]
            expected = accepted[*caps, group, driver_policy]
            checked.append(census.verify_profile(profile, expected, (*caps, group, policy)))
            result[policy][group] = compact(profile.counts, group)
    return result, raw.hexdigest(), checked


def summarize(work):
    proof = json.loads((census.HERE / "proof.json").read_text())
    with (census.COUNCIL / "calibration.csv").open(newline="") as stream:
        accepted = {
            (int(row["chapel_cap"]), int(row["upkeep_cap"]), row["group"], row["policy"]): row
            for row in csv.DictReader(stream)
            if row["policy"] in POLICIES.values() and row["mask"] == "31"
            and row["gift"] == row["hold_raw"] == "0"
        }
    results = {}
    hashes = {}
    checked = []
    for chapel, upkeep in CAPS:
        pair = (chapel, upkeep)
        key = f"{chapel}/{upkeep}"
        if pair in IN_CENSUS:
            results[key] = extract(proof, IN_CENSUS[pair])
            for policy, driver_policy in POLICIES.items():
                for group in ("sample", "holdout"):
                    expected = accepted[*pair, group, driver_policy]
                    assert all(results[key][policy][group][field] == int(expected[field]) for field in COUNTS)
            continue
        results[key], hashes[key], fields = summarize_cap(work / f"{chapel}-{upkeep}", pair, accepted)
        checked.extend(fields)
    assert all(fields == checked[0] for fields in checked)
    return {
        "deeds": GROUPS,
        "study_cap": census.CAP,
        "caps": results,
        "controls": {"rerun_pairs": list(hashes), "proof_pairs": ["2/2", "3/3"],
                     "accepted_summary_rows": len(checked), "accepted_fields_per_row": len(checked[0]),
                     "imported_count_rows_checked": len(IN_CENSUS) * len(POLICIES) * 2,
                     "raw_sha256_by_cap": hashes},
    }


def persist(report, write):
    target = census.HERE / "caps.json"
    data = census.evidence_json(report) + "\n"
    if write:
        target.write_text(data)
    else:
        assert target.read_text() == data, f"Evidence differs in {target.name}"
    runs = (len(CAPS) - len(IN_CENSUS)) * len(POLICIES) * census.DEEDS
    print(f"Verified {runs:,} additional native runs and {report['controls']['accepted_summary_rows']} "
          "accepted summary rows. The 2/2 and 3/3 rows came from the main census.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Refresh the six-cap census")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="ono-caps-census-") as scratch:
        work = Path(scratch)
        generate(work)
        persist(summarize(work), args.write)


if __name__ == "__main__":
    main()
