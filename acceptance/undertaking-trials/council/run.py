"""Reproduce the matched native campaigns, archived replay, and cap calibration."""
import argparse
from collections import Counter, defaultdict
import concurrent.futures
import csv
import hashlib
import io
import json
from math import ceil
from pathlib import Path
from statistics import median
import subprocess
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ARCHIVE = HERE.parents[1] / "undertaking-balance"
SAVE = ARCHIVE / "pad/visits/shift-11.sav"
SAVE_SHA256 = "f6877d2c282eaffdde4b33214db1aff7e9cb057f933deea3220e5e8e1c92e752"
R8_COMMIT = "f70fa077efb3a06794d846ba279b871b59012aa1"
SAMPLE = 1024
HOLDOUT = 128
FIRST_TRIAL = (3, 3)
PLAYABLE = (2, 2)
MATRICES = (FIRST_TRIAL, PLAYABLE)
CAPS = (FIRST_TRIAL, (2, 3), (3, 2), PLAYABLE, (3, 1), (2, 1))
BITS = {1: "market", 2: "chapel", 4: "estate", 8: "seams", 16: "steward"}
COLUMNS = (
    "arrival opening_cash opening_work owned final_shift cash min_cash election election_cash "
    "election_clock summit leases blocks income outlay "
    "ward_received ward_pending pit_received first_sale_cash raw_sale_cash upkeep "
    "tonic_bought tonic_cost tonic_used chapel_offers chapel_turns chapel_trips "
    "cash_refused stock_refused tonic_cash_refused tonic_stock_refused tonic_short_window "
    "work wait_cash wait_stock rejected_deeds repair_count pit_fault_lag pit_cash_lag bond"
).split()
PAIRS = (
    "owned final_shift cash min_cash raw_sale_cash pit_received ward_received "
    "upkeep tonic_cost tonic_used chapel_offers cash_refused tonic_stock_refused"
).split()
FOCUSED_MASKS = {0, 1, 2, 4, 6, 8, 15, 16, 31}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make(source, work, target, caps=None):
    args = [
        "make", "-s", "-C", source, "-f", "Makefile", "-f", HERE / "Makefile",
        f"council_work={work}",
    ]
    if caps:
        chapel, upkeep = caps
        args.append(f"council_defines=-DTRIAL_CHAPEL_CAP={chapel} -DTRIAL_UPKEEP_CAP={upkeep}")
    subprocess.run([*args, f"campaign-council-{target}"], check=True)


def measure(exe, args, target):
    with target.open("wb") as stream:
        subprocess.run([exe, *map(str, args)], stdout=stream, check=True)
    return target


def write_csv(rows):
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def integer_rows(path):
    with path.open(newline="") as stream:
        for row in csv.DictReader(stream):
            yield {k: (v if k in {"seed", "group", "policy", "stop", "deadline_blocker"} else int(v))
                   for k, v in row.items()}


def metrics(values):
    values = sorted(values)
    return "/".join(map(str, (values[ceil(len(values) * .1) - 1], median(values),
                              values[ceil(len(values) * .9) - 1])))


def win(row):
    return row["ending"] == 1


def full(row):
    return row["full_shift"] != 0


def bins(path):
    groups = defaultdict(dict)
    for row in integer_rows(path):
        key = tuple(row[field] for field in ("group", "policy", "rules", "gift", "hold_raw"))
        assert row["seed"] not in groups[key]
        groups[key][row["seed"]] = row
        assert row["opening_cash"] + row["gift"] + row["income"] == row["cash"] + row["outlay"]
        assert row["ward_gross"] == row["ward_received"] + row["upkeep"] + row["ward_pending"]
        assert row["income"] == row["ward_received"] + row["pit_received"] + row["raw_sale_cash"] + row["work"] * 9
        assert row["owned"] == row["leases"] + row["blocks"] <= row["catalog"]
        assert not row["wake"] or row["final_shift"] + row["clock"] == row["wake"] + 28 + row["chapel_offers"] * 5
        assert (row["owned"] == row["catalog"]) == full(row)
        assert not win(row) or (row["election"] > 0 and row["summit"] > 0 and row["answers"] == 3)
        assert row["election"] or not row["bond"]
    return groups


def summarize(groups):
    rows = []
    for (group, policy, mask, gift, hold), deeds in sorted(groups.items()):
        cases = list(deeds.values())
        deadlines = Counter(r["deadline_blocker"] for r in cases)
        permit_states = Counter(r["permit_state"] for r in cases)
        assert len(cases) == {"signed": 1, "named": 7, "sample": SAMPLE, "holdout": HOLDOUT}[group]
        rows.append({
            "group": group, "policy": policy, "mask": mask, "gift": gift, "hold_raw": hold,
            "deeds": len(cases), "wardens": sum(map(win, cases)), "full": sum(map(full, cases)),
            "both": sum(win(r) and full(r) for r in cases),
            "warden_only": sum(win(r) and not full(r) for r in cases),
            "ownership_only": sum(full(r) and not win(r) for r in cases),
            "neither": sum(not win(r) and not full(r) for r in cases),
            "buyable_majority": sum(r["owned"] * 2 > r["catalog"] for r in cases),
            "map_majority": sum(r["owned"] * 2 > 143 for r in cases),
            "buyable_majority_and_warden": sum(r["owned"] * 2 > r["catalog"] and win(r) for r in cases),
            "map_majority_and_warden": sum(r["owned"] * 2 > 143 and win(r) for r in cases),
            "acquired_before_wake": sum(full(r) and (not r["wake"] or r["full_shift"] <= r["wake"]) for r in cases),
            "elected": sum(r["election"] > 0 for r in cases),
            "summit_reached": sum(r["summit"] > 0 for r in cases),
            "study_cap": sum(r["ending"] == 0 and r["final_shift"] == 210 for r in cases),
            "devoured_clock": sum(r["ending"] == 4 and r["clock"] == 0 for r in cases),
            "devoured_rite": sum(r["ending"] == 4 and r["clock"] > 0 for r in cases),
            "deadline_rite_stock": deadlines["rite_stock"], "deadline_rite_cash": deadlines["rite_cash"],
            "deadline_surety_cash": deadlines["surety_cash"], "deadline_votes": deadlines["votes"],
            "deadline_travel": deadlines["travel"],
            "tonic_market_stockout": sum(r["tonic_stock_refused"] > 0 for r in cases),
            "tonic_market_cash_refusal": sum(r["tonic_cash_refused"] > 0 for r in cases),
            "tonic_cannot_extend_window": sum(r["tonic_short_window"] > 0 for r in cases),
            "stand_cash_refusal": sum(r["stand_cash_refused"] > 0 for r in cases),
            "bond_differs_from_current_pits": sum(r["bond"] != r["bond_actual"] for r in cases),
            "permit_approved": sum(r["permit_signed"] > 0 for r in cases),
            "permit_done": permit_states[7], "permit_review": permit_states[8],
            "permit_still_active": sum(permit_states[i] for i in range(1, 7)),
            **{field: metrics(r[field] for r in cases) for field in COLUMNS},
        })
    return rows


def compare(group, policy, label, left, right):
    assert left.keys() == right.keys()
    cases = [(a, right[seed]) for seed, a in left.items()]
    return {
        "group": group, "policy": policy, "comparison": label,
        "before_mask": cases[0][0]["rules"], "after_mask": cases[0][1]["rules"],
        "deeds": len(cases),
        "wardens_gained": sum(not win(a) and win(b) for a, b in cases),
        "wardens_lost": sum(win(a) and not win(b) for a, b in cases),
        "full_gained": sum(not full(a) and full(b) for a, b in cases),
        "full_lost": sum(full(a) and not full(b) for a, b in cases),
        "both_gained": sum(not (win(a) and full(a)) and win(b) and full(b) for a, b in cases),
        "both_lost": sum(win(a) and full(a) and not (win(b) and full(b)) for a, b in cases),
        "identical_orders": sum(a["order_signature"] == b["order_signature"] for a, b in cases),
        **{field: metrics(b[field] - a[field] for a, b in cases) for field in PAIRS},
    }


def paired(groups):
    rows = []
    for group in ("sample", "holdout"):
        for policy in ("warden", "estate"):
            for mask in range(32):
                for bit, rule in BITS.items():
                    if mask & bit:
                        continue
                    left = groups[group, policy, mask, 0, 0]
                    right = groups[group, policy, mask | bit, 0, 0]
                    if bit == 16:
                        fields = left[next(iter(left))].keys() - {"rules"}
                        assert all(all(row[k] == right[seed][k] for k in fields) for seed, row in left.items())
                    rows.append(compare(group, policy, rule, left, right))
            classic = groups[group, policy, 0, 0, 0]
            combined = groups[group, policy, 31, 0, 0]
            prepared_classic = groups[group, policy, 0, 256, 0]
            prepared_combined = groups[group, policy, 31, 256, 0]
            rows.extend((
                compare(group, policy, "full charter", classic, combined),
                compare(group, policy, "full charter, hold samples",
                        groups[group, policy, 0, 0, 1], groups[group, policy, 31, 0, 1]),
                compare(group, policy, "full charter, prepared purse", prepared_classic, prepared_combined),
                compare(group, policy, "gift under classic", classic, prepared_classic),
                compare(group, policy, "gift under full charter", combined, prepared_combined),
            ))
        rows.append(compare(group, "warrant", "warrant under classic",
                            groups[group, "warrant", 0, 0, 0], groups[group, "warrant", 16, 0, 0]))
        rows.append(compare(group, "warrant", "warrant with economic rules",
                            groups[group, "warrant", 15, 0, 0], groups[group, "warrant", 31, 0, 0]))
        rows.append(compare(group, "guarded", "office first under full charter",
                            groups[group, "estate", 31, 0, 0], groups[group, "guarded", 31, 0, 0]))
        rows.append(compare(group, "acquire", "acquisition only under full charter",
                            groups[group, "estate", 31, 0, 0], groups[group, "acquire", 31, 0, 0]))
    return rows


def assert_matched(groups, baseline, focus=False):
    masks = (0, 2, 4, 6, 15, 31) if focus else range(32)
    fixed = {(policy, mask, 0, 0) for policy in ("warden", "estate") for mask in masks}
    fixed.update(("acquire", mask, 0, 0) for mask in (0, 2, 4, 6, 31))
    fixed.update(("guarded", mask, gift, 0) for mask, gift in ((0, 0), (31, 0), (31, 256)))
    for policy in ("warden", "estate"):
        for mask in (0, 31):
            fixed.update(((policy, mask, 256, 0), (policy, mask, 0, 1)))
    expected = {
        (group, *arm) for group in ("signed", "named", "sample", "holdout") for arm in fixed
    }
    if not focus:
        expected.update((group, "warrant", mask, 0, 0)
                        for group in ("named", "sample", "holdout") for mask in (0, 15, 16, 31))
    assert groups.keys() == expected, (groups.keys() - expected, expected - groups.keys())
    for key, deeds in groups.items():
        assert deeds.keys() == baseline[key].keys(), key
    for group in ("sample", "holdout"):
        assert len({tuple(deeds) for key, deeds in groups.items() if key[0] == group}) == 1
    sample = groups["sample", "warden", 0, 0, 0]
    holdout = groups["holdout", "warden", 0, 0, 0]
    assert not sample.keys() & holdout.keys()
    assert not sample.keys() & groups["named", "warden", 0, 0, 0].keys()


def archive_model(where):
    raw = subprocess.check_output(["git", "archive", R8_COMMIT, "mine"], cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
        archive.extractall(where, filter="data")
    return where / "mine"


def r8_control(work, groups):
    archived = archive_model(work)
    make(archived, work, "r8")
    make(ROOT / "mine", work, "r8-classic")
    arguments = [SAMPLE, SAVE]
    reference = measure(work / "r8", arguments, work / "r8.csv")
    classic = measure(work / "classic", arguments, work / "classic.csv")
    assert reference.read_bytes() == classic.read_bytes()

    published = json.loads((ARCHIVE / "chapel/results.json").read_text())
    expected = next(row for row in published["groups"]
                    if row["group"] == "sample" and row["gift"] == 0
                    and row["policy"] == "repeat" and row["rent_percent"] == 100)
    archive_rows = list(integer_rows(reference))
    primary_rows = [r for r in archive_rows if r["policy"] == "repeat" and r["gift"] == 0]
    sample_rows = [r for r in primary_rows if r["group"] == "sample"]
    assert len(sample_rows) == SAMPLE
    assert sum(full(r) and win(r) for r in sample_rows) == expected["full_and_warden"] == 1016

    mapping = {
        "arrival_cash": "opening_cash", "town_work": "work", "minimum_cash": "min_cash",
        "chapel_gifts": "chapel_offers", "last_purchase_phase": "leave_land",
        "post_arrival_receipts": "income", "post_arrival_outlay": "outlay",
        "ward_earned": "ward_gross", "repairs": "repair_count", "study": "research",
        "tonic_price": "tonic_cost", "chapel_travel": "chapel_turns", "wait_finance": "wait_cash",
        "wait_access": "wait_frontage", "resolve_end": "resolve", "rite_offerings": "answers",
    }
    equal_fields = (
        "arrival opening_work catalog owned full_shift final_shift wake clock stop ending cash "
        "tonic_bought tonic_used tonic_held chapel_trips election election_clock summit orders "
        "order_signature bond stock_refused cash_refused tonic_cash_refused tonic_stock_refused "
        "wait_stock repair_price"
    ).split()
    mapping["repair_price"] = "repair_cost"
    mapping.update({field: field for field in equal_fields if field not in mapping})
    for prior in primary_rows:
        current = groups[prior["group"], "estate", 0, 0, 1][prior["seed"]]
        for a, b in mapping.items():
            assert prior[a] == current[b], (prior["seed"], a, prior[a], current[b])
    return {
        "source_commit": R8_COMMIT, "classic_equal_native_rows": len(archive_rows),
        "classic_equal_sha256": digest(classic),
        "estate_hold_raw_equal_rows": len(primary_rows),
        "estate_hold_raw_equal_fields": sorted(mapping.values()),
        "sample_full_and_warden": expected["full_and_warden"],
    }


def measure_cap(work, cap):
    directory = work / f"{cap[0]}-{cap[1]}"
    directory.mkdir()
    make(ROOT / "mine", directory, "matrix", cap)
    exe = directory / "matrix"
    focus = cap not in MATRICES
    primary = measure(exe, [SAMPLE, 0, 1, int(focus), SAVE], directory / "sample.csv")
    holdout = measure(exe, [HOLDOUT, SAMPLE, 0, int(focus), SAVE], directory / "holdout.csv")
    return primary, holdout


def persist(name, data, write):
    target = HERE / name
    if write:
        target.write_text(data)
    else:
        assert target.read_text() == data, f"Evidence differs in {target.name}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--write", action="store_true", help="Refresh the evidence tables")
    options.add_argument("--trace", nargs=5, metavar=("DEED", "POLICY", "MASK", "GIFT", "HOLD_RAW"))
    parser.add_argument("--caps", type=int, nargs=2, metavar=("CHAPEL", "UPKEEP"),
                        help="Compile a trace with explicit Chapel and upkeep caps")
    args = parser.parse_args()
    if args.caps and (not args.trace or not all(1 <= cap <= 3 for cap in args.caps)):
        parser.error("--caps takes two values from 1 to 3 and requires --trace")
    assert digest(SAVE) == SAVE_SHA256
    with tempfile.TemporaryDirectory(prefix="ono-council-") as temp:
        work = Path(temp)
        if args.trace:
            make(ROOT / "mine", work, "matrix", args.caps or PLAYABLE)
            deed, *orders = args.trace
            save = SAVE if deed == "signed" else "-"
            seed = "51A7" if deed == "signed" else deed
            subprocess.run([work / "matrix", "--trace", seed, *orders, save], check=True)
            return

        paths = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            runs = {cap: pool.submit(measure_cap, work, cap) for cap in CAPS}
            for cap, result in runs.items():
                paths[cap] = result.result()

        primary, holdout = paths[FIRST_TRIAL]
        master = bins(primary)
        master.update(bins(holdout))
        assert_matched(master, master)

        matrix_rows = []
        paired_rows = []
        named_rows = []
        calibration = []
        raw_audits = []
        for cap, (main, held) in paths.items():
            cases = master if cap == FIRST_TRIAL else bins(main)
            if cases is not master:
                cases.update(bins(held))
            assert_matched(cases, master, focus=cap not in MATRICES)
            caps = {"chapel_cap": cap[0], "upkeep_cap": cap[1]}
            summary = [{**caps, **row} for row in summarize(cases)]
            if cap in MATRICES:
                matrix_rows.extend(summary)
                paired_rows.extend({**caps, **row} for row in paired(cases))
                named_rows.extend(
                    {**caps, **row} for key, deeds in cases.items() for row in deeds.values()
                    if key[0] == "signed" or (key[0] == "named" and key[2] in FOCUSED_MASKS)
                )
                if cap == PLAYABLE:
                    for key, deeds in cases.items():
                        if not key[2] & (2 | 4) or key[1] == "warden":
                            assert deeds == master[key], key
            calibration.extend(
                row for row in summary
                if row["mask"] in {0, 2, 4, 6, 15, 31} and row["policy"] != "warrant"
            )
            raw_audits.append({**caps, "sample_with_named_sha256": digest(main),
                               "holdout_sha256": digest(held), "rows": sum(map(len, cases.values()))})
        persist("matrix.csv", write_csv(matrix_rows), args.write)
        persist("paired.csv", write_csv(paired_rows), args.write)
        persist("named.csv", write_csv(named_rows), args.write)
        persist("calibration.csv", write_csv(calibration), args.write)

        qa = {"feature": "ONO-166", "sample": SAMPLE, "holdout": HOLDOUT, "named_fresh": 7, "signed": 1,
              "signed_sha256": SAVE_SHA256, "raw_audits": raw_audits, "r8_control": r8_control(work, master)}
        persist("qa.json", json.dumps(qa, indent=2) + "\n", args.write)
        print(f"Verified {sum(row['rows'] for row in raw_audits):,} native study runs and "
              f"{qa['r8_control']['classic_equal_native_rows']:,} exact classic controls.")


if __name__ == "__main__":
    main()
