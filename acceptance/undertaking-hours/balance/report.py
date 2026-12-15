#!/usr/bin/env python3
"""Summarize the balance study and calculate comparisons on matched deeds."""
import argparse
import csv
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

MILESTONES = (
    "city_at", "red_visit_at", "red_at", "red_ore_at", "vote_at", "case_at",
    "case_closed_at", "awake_at", "notice_at", "response_at", "home_restart_at",
)
COUNTS = (
    "cash", "cash_at_city", "cash_at_red", "pending_cash", "pending_max",
    "pending_goods", "receipts", "expenses", "work_pay", "work", "travel_shifts",
    "wait_shifts", "interventions", "intervention_quarters", "extracted", "ore_gross",
    "margin", "home_ore", "red_ore", "pit_cash", "pit_reserve_min", "under_reserve",
    "wages", "idle_pay", "arrears_turns", "fuel_spend", "fuel_bought", "fuel_mined",
    "fuel_hand", "fuel_reserve", "fuel_orders", "auto_deliveries", "auto_price_holds",
    "auto_floor_holds", "cold_turns", "cold_below_floor", "incident_stops",
    "pit_incident_cost", "dark", "wilds", "politics", "crime", "hidden_fault",
    "notice_absence", "home_dark_for", "cases", "case_steps", "votes", "productive_pits",
    "plan_spend", "plan_reserve", "plan_risk", "plan_tech", "lease_spend",
    "service_spend", "crew_spend", "tech_spend", "vote_spend", "case_spend",
    "wares_spend", "debt_spend", "debt_end", "debt_breaches", "automatic_spend",
    "sale_receipts", "sale_units", "crafted", "raw_inventory", "refined_inventory",
    "raw_shelf", "refined_shelf", "market_stockout", "fuel_no_face",
    "union_standing", "glass_standing", "bank_standing", "chapel_standing",
    "officer_loss", "attempt_rescue", "rescued", "rescue_work", "rescue_spend",
    "city_field_ticks", "red_field_ticks",
)
PAIR_FIELDS = (
    "city_at", "red_at", "red_ore_at", "vote_at", "case_closed_at", "cash",
    "pending_cash", "extracted", "ore_gross", "home_ore", "margin", "cold_turns",
    "notice_absence", "home_dark_for", "wages", "idle_pay", "fuel_orders", "fuel_spend",
    "work", "work_pay", "interventions", "intervention_quarters", "productive_pits",
    "incident_stops", "arrears_turns", "pit_reserve_min", "vote_spend", "debt_spend",
)


def read(source):
    opener = gzip.open if source.suffix == ".gz" else open
    with opener(source, "rt", encoding="utf-8", newline="") as stream:
        rows = []
        for raw in csv.DictReader(stream):
            row = {key: int(value) if value.isdigit() else value for key, value in raw.items()}
            row["margin"] = row["ore_gross"] - sum(row[k] for k in (
                "wages", "fuel_spend", "pit_incident_cost", "mine_repair_spend", "founding_paid",
            ))
            rows.append(row)
        return rows


def describe(values):
    values = sorted(values)
    if not values:
        return {"observed": 0}
    return {
        "observed": len(values),
        "positive": sum(value > 0 for value in values),
        "min": values[0],
        "p10": values[(len(values) - 1) // 10],
        "median": median(values),
        "p90": values[(len(values) - 1) * 9 // 10],
        "max": values[-1],
    }


def grouped(rows):
    provision = defaultdict(list)
    for row in rows:
        key = row["cohort"], row["policy"], row["credit"], row["reserve"], row["fuel_policy"]
        provision[key].append(row)
    return provision


def describe_group(rows):
    result = {"runs": len(rows), "charts": dict(sorted(Counter(r["chart"] for r in rows).items()))}
    for name in (*MILESTONES, *COUNTS):
        values = [r[name] for r in rows if r[name] != 9999]
        result[name] = describe(values)
    result["home_and_red_working"] = sum(r["productive_pits"]==2 for r in rows)
    result["all_pits_stopped"] = sum(r["productive_pits"]==0 for r in rows)
    result["provisioned_loan_paid"] = sum(r["borrowed"] and not r["debt_end"] for r in rows)
    return result


def matched(base, other):
    reference = {r["seed"]: r for r in base}
    different = {r["seed"]: r for r in other}
    assert reference.keys() == different.keys()
    deltas = {}
    for name in PAIR_FIELDS:
        values = [row[name] - reference[seed][name] for seed, row in different.items()
                  if row[name] != 9999 and reference[seed][name] != 9999]
        deltas[name] = describe(values) | {
            "lower": sum(value < 0 for value in values),
            "equal": sum(value == 0 for value in values),
            "higher": sum(value > 0 for value in values),
        }
    return deltas


def display_key(key):
    cohort, policy, credit, reserve, fuel = key
    return f"{cohort}/{policy}/{'bank' if credit else 'ordinary'}/reserve-{reserve}/{fuel}"


def results(rows):
    groups = grouped(rows)
    pair_results = {}
    for key, target in groups.items():
        cohort, policy, credit, reserve, fuel = key
        if credit:
            ref_key = cohort, policy, 0, reserve, fuel
            if ref_key in groups:
                pair_results[f"{display_key(key)} less {display_key(ref_key)}"] = matched(groups[ref_key], target)
        if policy in ("ignore", "city"):
            ref_key = cohort, "mine", credit, reserve, fuel
            if ref_key in groups:
                pair_results[f"{display_key(key)} less {display_key(ref_key)}"] = matched(groups[ref_key], target)
        if fuel != "small":
            ref_key = cohort, policy, credit, reserve, "small"
            if ref_key in groups:
                pair_results[f"{display_key(key)} less {display_key(ref_key)}"] = matched(groups[ref_key], target)
        if reserve != 12:
            ref_key = cohort, policy, credit, 12, fuel
            if ref_key in groups:
                pair_results[f"{display_key(key)} less {display_key(ref_key)}"] = matched(groups[ref_key], target)
    chart_medians = {}
    for key, data in groups.items():
        if key[0] != "heldout":
            continue
        by_chart = defaultdict(list)
        for row in data:
            by_chart[row["chart"]].append(row)
        chart_medians[display_key(key)] = {
            chart: {k: describe(r[k] for r in chart_rows if r[k] != 9999)
                    for k in ("city_at", "red_at", "red_ore_at", "vote_at", "case_closed_at", "cash",
                              "extracted", "cold_turns", "productive_pits")}
            for chart, chart_rows in sorted(by_chart.items())
        }
    return {
        "runs": len(rows),
        "deeds": len({row["seed"] for row in rows}),
        "groups": {display_key(k): describe_group(data) for k, data in groups.items()},
        "paired": pair_results,
        "heldout_charts": chart_medians,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = json.dumps(results(read(args.results)), separators=(",", ":")) + "\n"
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report, end="")


if __name__ == "__main__":
    main()
