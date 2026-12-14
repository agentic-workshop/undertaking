"""Build and replay the current native C trial orders on matched deeds."""

import argparse
import csv
import hashlib
from io import StringIO
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RETURNS = HERE.parents[1] / "undertaking-balance" / "returns" / "reference.csv"
KEYS = (
    "group deed plan cutoff rules home_sold red_sold cash note_due net_of_note mine_received "
    "home_received red_received mail till first_ship last_ship first_fault first_reported_fault "
    "store_at_failure cargo_at_failure home_installed home_cargo raw_held raw_pending "
    "owner_orders wait_orders travel_bells home_return_visits first_departure first_return "
    "service_orders service_cost commission first_east_use officer_deaths shaw_dead "
    "warrant_short_house warrant_short_till warrant_equipment warrant_stalled_before_trigger warrant_death warrant_unseen_loss warrant_review alert_short_cash "
    "red_lease red_capital red_recovery shop_setup shop_inputs shop_recovery maker_net "
    "hand_batches staff_batches raw_proceeds tonic_proceeds wages city_orders counter_sessions "
    "town_probe_leases town_probe_plots town_probe_spent town_probe_bells"
).split()
MEDIANS = (
    "cash note_due net_of_note home_sold red_sold mine_received mail first_ship last_ship "
    "first_fault first_reported_fault home_installed home_cargo raw_held raw_pending "
    "owner_orders wait_orders travel_bells home_return_visits first_return "
    "service_orders commission first_east_use red_lease red_capital red_received red_recovery "
    "maker_net hand_batches staff_batches counter_sessions city_orders raw_proceeds tonic_proceeds "
    "wages shop_recovery town_probe_leases town_probe_plots town_probe_spent warrant_unseen_loss warrant_review"
).split()
EVENTS = {
    "first_ship", "last_ship", "first_fault", "first_reported_fault", "first_return",
    "commission", "first_east_use", "red_lease", "red_recovery", "shop_recovery",
    "warrant_unseen_loss", "warrant_review",
}
REMOTE_PAIRS = (
    ("longer", "baseline"), ("steward", "baseline"), ("combined", "longer"),
    ("combined_service", "combined"), ("combined", "manual_longer"),
    ("combined_service", "manual_service"), ("steward", "manual"), ("combined_all", "combined"),
)


def build(where):
    command = [
        "make", "-s", "-C", str(ROOT / "mine"), "-f", "Makefile",
        "-f", "../acceptance/undertaking-trials/workload/workload.mk",
        "campaign-workload", f"WORKLOAD_TMP={where}",
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        sys.stderr.write(result.stdout + result.stderr)
        result.check_returncode()


def load_rows(path):
    with path.open(newline="") as stream:
        return [
            {key: val if key in ("group", "deed", "plan") else int(val)
             for key, val in row.items()}
            for row in csv.DictReader(stream)
        ]


def previous_control(rows):
    current = {(r["deed"], r["cutoff"]): r for r in rows if r["plan"] == "two_hold"}
    matched = 0
    for r in csv.DictReader(RETURNS.open(newline="")):
        if r["policy"] != "two_wait":
            continue
        key = (r["seed"], int(r["shift"]))
        if key not in current:
            continue
        now = current[key]
        assert now["cash"] == int(r["house_cash"]), (key, "House cash")
        assert now["note_due"] == int(r["note_due"]), (key, "note principal")
        assert now["home_sold"] + now["red_sold"] == int(r["extracted"]), (key, "mine sales")
        assert now["home_received"] == int(r["home_delivered"]), (key, "Home receipts")
        assert now["red_received"] == int(r["red_delivered"]), (key, "Red receipts")
        assert now["town_probe_leases"] == int(r["probe_leases"]), (key, "leases")
        assert now["town_probe_plots"] == int(r["probe_plots"]), (key, "plots")
        matched += 1
    return matched


def compare(sample, a, b, cutoff):
    candidate = sample[a][cutoff]
    baseline = sample[b][cutoff]
    assert candidate.keys() == baseline.keys()
    output = {}
    for stat in ("cash", "net_of_note", "home_sold", "red_sold", "owner_orders",
                 "travel_bells", "home_return_visits", "counter_sessions"):
        delta = [candidate[d][stat] - baseline[d][stat] for d in candidate]
        output[stat] = [median(delta), sum(i > 0 for i in delta), sum(i < 0 for i in delta)]
    return output


def describe(group, cutoff):
    values = list(group.values())
    measured = {}
    for stat in MEDIANS:
        sample = [v[stat] for v in values if stat not in EVENTS or v[stat] != 255]
        if sample:
            measured[stat] = median(sample)
    known_faults = [r for r in values if r["first_fault"] != 255]
    if known_faults:
        measured["store_at_failure"] = median(r["store_at_failure"] for r in known_faults)
        measured["cargo_at_failure"] = median(r["cargo_at_failure"] for r in known_faults)
    returns = [r["first_return"] - r["first_departure"] for r in values if r["first_return"] != 255]
    if returns:
        measured["bells_until_first_return_from_departure"] = median(returns)
    counts = {stat: sum(r[stat] != 255 for r in values) for stat in EVENTS}
    counts.update(
        cutoff_shippers=sum(r["last_ship"] == cutoff for r in values),
        deaths=sum(r["officer_deaths"] for r in values),
        shaw_deaths=sum(r["shaw_dead"] for r in values),
        service_deeds=sum(r["service_orders"] > 0 for r in values),
        positive_maker_net=sum(r["maker_net"] > 0 for r in values),
        nominal_margin_deeds=sum(r["qualified_margin_checks"] > 0 for r in values),
        real_batches=sum(r["hand_batches"] + r["staff_batches"] > 0 for r in values),
        ward_package_affordable=sum(r["cash"] >= r["shop_package_quote"] for r in values),
        ward_package_after_note=sum(r["net_of_note"] >= r["shop_package_quote"] for r in values),
        three_leases=sum(r["town_probe_leases"] == 3 for r in values),
        leases_and_four_plots=sum(r["town_probe_leases"] == 3 and r["town_probe_plots"] >= 4 for r in values),
    )
    for blocker in ("warrant_short_house", "warrant_short_till", "warrant_equipment",
                    "warrant_stalled_before_trigger", "warrant_death", "alert_short_cash"):
        counts[blocker] = sum(r[blocker] > 0 for r in values)
    return {"median": measured, "deeds": counts}


def summarize(rows, payload):
    all_reference = [r for r in rows if r["group"] != "sample"]
    all_sample = [r for r in rows if r["group"] == "sample"] or all_reference
    sample = {}
    for r in all_sample:
        cohort = sample.setdefault(r["plan"], {}).setdefault(r["cutoff"], {})
        assert r["deed"] not in cohort
        cohort[r["deed"]] = r
    pairs = list(REMOTE_PAIRS)
    for rules in ("two", "two_long", "two_market", "two_mixed", "two_all"):
        pairs.extend((f"{rules}_{choice}", f"{rules}_{base}") for choice, base in (
            ("raw", "hold"), ("raw", "wages"), ("hand", "raw"), ("staff", "raw"), ("staff", "hand"),
        ))
    pairs += [
        ("two_long_hold", "two_hold"), ("two_market_raw", "two_raw"),
        ("two_mixed_raw", "two_long_raw"), ("two_mixed_hand", "two_market_hand"),
        ("two_all_hold", "two_all_manual_hold"), ("two_all_hold", "two_hold"),
        ("two_all_manual_hold", "two_hold"), ("two_stocked", "two_staff"),
        ("two_mixed_stocked", "two_mixed_staff"), ("two_all_stocked", "two_all_staff"),
    ]
    stand = {
        "observations": len(rows),
        "full_csv_sha256": hashlib.sha256(payload).hexdigest(),
        "published_r8_checkpoint_matches": previous_control(rows),
        "reference_deeds": list(dict.fromkeys(r["deed"] for r in all_reference)),
        "sample_deeds": len({r["deed"] for r in all_sample if r["group"] == "sample"}),
        "statistics": {plan: {cutoff: describe(group, cutoff) for cutoff, group in cuts.items()}
                       for plan, cuts in sample.items()},
        "paired_delta_format": ["median", "strictly_above", "strictly_below"],
        "paired": {f"{a} vs {b}": {cutoff: compare(sample, a, b, cutoff)
                   for cutoff in (12, 24, 42, 48, 72)} for a, b in pairs},
    }
    return stand, all_reference


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", type=int, default=256)
    parser.add_argument("--deed", help="one hexadecimal deed")
    parser.add_argument("--csv", type=Path, help="write the complete per-case CSV")
    parser.add_argument("--write", action="store_true", help="refresh published default evidence")
    args = parser.parse_args()
    if not 0 <= args.sample <= 65528:
        parser.error("--sample must be between 0 and 65,528")
    if args.write and (args.sample != 256 or args.deed):
        parser.error("--write requires the default sample")
    with TemporaryDirectory(prefix="ono-workload-") as temporary:
        build(temporary)
        path = Path(temporary) / "rows.csv"
        command = [str(Path(temporary) / "workload"), str(args.sample)]
        if args.deed:
            command.append(args.deed)
        with path.open("wb") as stream:
            subprocess.run(command, stdout=stream, check=True)
        rows = load_rows(path)
        payload = path.read_bytes()
        if args.csv:
            args.csv.write_bytes(payload)
    report, reference = summarize(rows, payload)
    output = json.dumps(report, indent=1, separators=(",", ":"), sort_keys=True) + "\n"
    excerpt = StringIO()
    writer = csv.DictWriter(excerpt, KEYS, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    writer.writerows(r for r in reference if r["cutoff"] == 48 or r["deed"] == "51A7")
    if args.write:
        (HERE / "results.json").write_text(output)
        (HERE / "references.csv").write_text(excerpt.getvalue())
    elif args.sample == 256 and not args.deed:
        assert output == (HERE / "results.json").read_text(), "native results differ from publication"
        assert excerpt.getvalue() == (HERE / "references.csv").read_text(), "reference rows differ"
    print(f"{len(rows):,} scenarios, {report['published_r8_checkpoint_matches']} published R8 checkpoints matched")
    if args.deed or args.sample != 256:
        print(output)


if __name__ == "__main__":
    main()
