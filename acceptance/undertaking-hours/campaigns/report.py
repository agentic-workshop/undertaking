#!/usr/bin/env python3
"""Summarize same-deed professions, deadlines and surviving choices."""
import argparse
import csv
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

ENDING = {0: "unfinished", 1: "Warden", 2: "Usurper", 3: "Ascendant", 4: "Empty Chair"}
MILESTONES = (
    "city_at", "red_at", "red_ore_at", "vote_at", "case_at", "case_closed_at",
    "focus_at", "first_ship_at", "award_at", "awake_at", "vote_goal_at", "election_at",
    "pact_at", "prep_at", "summit_at", "end_age", "decision_at",
)
COLUMNS = (
    "wake_turn", "crisis_elapsed", "wake_cash", "wake_votes", "wake_productive", "wake_goods",
    "election_cash", "election_clock", "election_productive", "bond", "decision_clock",
    "decision_cash", "decision_tonic", "summit_clock", "clock", "start_resolve", "resolve",
    "wardings", "extra_shifts", "deferred_shifts", "remedy_trips", "relief_blocked",
    "cash", "liquid_after_debts", "pending_cash", "pending_goods", "receipts", "expenses",
    "work", "work_pay", "wage_share", "interventions", "intervention_quarters",
    "debt_end", "debt_spend", "debt_breaches", "pit_debt", "founding_balance",
    "pits", "productive_pits", "pit_shifts_productive", "lost_service", "ruined", "pit_cash",
    "wages", "idle_pay", "extracted", "crafted", "mine_margin", "cases", "votes", "wards",
    "arrears_turns", "cold_turns", "under_reserve", "pit_reserve_min", "incident_stops",
    "officer_loss", "pit_incident_cost", "mine_repair_spend", "hidden_fault",
    "rail_outlay", "land_outlay", "shipments", "ship_receipts", "ship_outlay", "reserve_tonic",
    "stock_spend", "waits_supply", "blocked_supply", "sale_receipts", "sale_units",
    "fuel_spend", "fuel_orders", "auto_deliveries", "service_spend", "tech_spend",
    "case_spend", "crew_spend", "plan_spend", "vote_spend", "lease_spend", "wares_spend",
    "raw_inventory", "refined_inventory", "offers_goods", "offers_favours", "offers_empty",
)
PAIRS = (
    "red_at", "focus_at", "awake_at", "election_at", "summit_at", "end_age",
    "clock", "decision_clock", "cash", "liquid_after_debts", "mine_margin",
    "work", "work_pay", "wage_share", "interventions", "productive_pits", "pit_shifts_productive",
    "incident_stops", "cold_turns", "arrears_turns", "rail_outlay", "ship_receipts", "extra_shifts",
)


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8", newline="") as stream:
        for raw in csv.DictReader(stream):
            p = {k: int(v) if v.lstrip("-").isdigit() else v for k, v in raw.items()}
            p["wage_share"] = round(100 * p["work_pay"] / p["receipts"], 1) if p["receipts"] else 0
            p["liquid_after_debts"] = p["cash"] - sum(p[k] for k in
                ("founding_balance", "pit_debt", "debt_end"))
            p["crisis_elapsed"] = p["end_age"] // 4 - p["wake_turn"] if p["wake_turn"] else 9999
            if p["wake_turn"]:
                assert p["crisis_elapsed"] + p["clock"] == 28 + p["extra_shifts"]
            p["win"] = p["desired_ending"] == p["ending"]
            yield p


def describe(numbers):
    values = sorted(number for number in numbers if number != 9999)
    if not values:
        return {"count": 0}
    return {
        "count": len(values), "nonzero": sum(n != 0 for n in values), "min": values[0],
        "p10": values[(len(values) - 1) // 10], "median": median(values),
        "p90": values[(len(values) - 1) * 9 // 10], "max": values[-1],
    }


def natural(p):
    return p["awake_at"] != 9999 and p["awake_at"] < p["election_at"]


def group(rows):
    return {
        "deeds": len(rows), "wins": sum(p["win"] for p in rows),
        "natural_wakening": sum(natural(p) for p in rows),
        "ending": dict(Counter(ENDING[p["ending"]] for p in rows)),
        "decision": dict(Counter(p["stop"] for p in rows)),
        "productive": dict(Counter(p["productive_pits"] for p in rows)),
        "negative_liquid_after_debts": sum(p["liquid_after_debts"] < 0 for p in rows),
        "charts": dict(Counter(p["chart"] for p in rows)),
        "metrics": {column: describe(p[column] for p in rows) for column in (*MILESTONES, *COLUMNS)},
    }


def same_deed(ref, other):
    a = {p["seed"]: p for p in ref}
    b = {p["seed"]: p for p in other}
    assert a.keys() == b.keys()
    changes = [(a[key], right) for key, right in b.items()]
    if other[0]["style"] in ("press-on", "walk-away"):
        for prior, later in changes:
            for key in ("focus_at", "wake_turn", "election_at", "election_cash",
                        "election_clock", "election_pits", "election_productive"):
                assert prior[key] == later[key]
            if later["style"] == "walk-away":
                assert later["stop"] == "ignored-crisis" and later["ending"] == 4
    return {
        "deeds": len(changes),
        "both_win": sum(x["win"] and y["win"] for x, y in changes),
        "only_first_wins": sum(x["win"] and not y["win"] for x, y in changes),
        "only_second_wins": sum(y["win"] and not x["win"] for x, y in changes),
        "deltas": {k: describe(y[k] - x[k] for x, y in changes
                               if x[k] != 9999 and y[k] != 9999) for k in PAIRS},
    }


def build(paths):
    groups = defaultdict(list)
    seen = set()
    for path in paths:
        for row in read(path):
            identity = row["seed"], row["profession"], row["style"]
            assert identity not in seen and row["sane"]
            seen.add(identity)
            groups[(row["cohort"], row["profession"], row["style"])].append(row)

    paired = {}
    for key, data in groups.items():
        cohort, role, style = key
        if style != "prepared":
            baseline = cohort, role, "prepared"
            if baseline in groups:
                paired[f"{'/'.join(key)} against prepared"] = same_deed(groups[baseline], data)
        if style=="prepared" and role!="miner":
            baseline = cohort, "miner", style
            if baseline in groups:
                paired[f"{'/'.join(key)} against miner"] = same_deed(groups[baseline], data)

    by_chart = defaultdict(list)
    for (cohort, role, style), rows in groups.items():
        for row in rows:
            if cohort=="heldout":
                by_chart[(row["chart"], role, style)].append(row)
    unbeaten = defaultdict(set)
    for (cohort, role, style), rows in groups.items():
        if style in ("prepared", "timed-freight"):
            for row in rows:
                if row["win"]:
                    unbeaten[cohort].add(row["seed"])
    return {
        "runs": len(seen),
        "solvable_deeds": {cohort: len(seeds) for cohort, seeds in sorted(unbeaten.items())},
        "groups": {"/".join(key): group(rows) for key, rows in groups.items()},
        "pairs": paired,
        "heldout_charts": {f"{chart}/{profile}/{style}": group(rows)
                           for (chart, profile, style), rows in sorted(by_chart.items())},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path, nargs="+")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = json.dumps(build(args.results), separators=(",", ":")) + "\n"
    if args.output:
        args.output.write_text(result, encoding="utf-8")
    else:
        print(result, end="")


if __name__ == "__main__":
    main()
