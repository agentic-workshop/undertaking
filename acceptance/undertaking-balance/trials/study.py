#!/usr/bin/env python3
"""Compile R8 host trials in scratch, then check their recorded results."""
import argparse
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
from statistics import median
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REFERENCE = ("51A7", "EC1C", "FD10", "0045", "66D5", "0000", "FFFF")
SAMPLE = tuple(f"{(i << 8) | ((i * 157 + 19) & 255):04X}" for i in range(256))
PAIRS = (("baseline", "longer"), ("baseline", "officer"), ("longer", "combined"),
         ("officer", "combined"), ("officer", "owner"), ("combined", "owner_longer"),
         ("combined", "combined_no_guard"), ("combined", "combined_early"),
         ("combined_early", "combined_service"),
         ("combined", "combined_floor24"), ("combined", "repair_note"),
         ("field_west", "field_longer"), ("field_owner", "field_owner_longer"))


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Expected one R8 edit site for {old!r}")
    return source.replace(old, new)


def build(folder):
    # All amendments are made to temporary copies. Profile zero uses the
    # native values. World generation changes only the designated seams.
    edits = {
        "src/world_ore.c": (
            ('#include "world_internal.h"', '#include "world_internal.h"\nuint8_t trial_stock(uint8_t n);'),
            ('WORLD_FIRST_LEVEL_Y, TERRAIN_ORE1, 48u);', 'WORLD_FIRST_LEVEL_Y, TERRAIN_ORE1, trial_stock(48u));'),
            ('32u + (draw_byte(&seed) & 15u));', 'trial_stock(32u + (draw_byte(&seed) & 15u)));'),
            ('stock = 32u + (east & 15u);', 'stock = trial_stock(32u + (east & 15u));'),
        ),
        "src/sim.c": (
            ('static void tick_drills(void)', 'uint8_t trial_period(uint8_t rate);\n\nstatic void tick_drills(void)'),
            ('if (++machine->timer < rate) continue;', 'if (++machine->timer < trial_period(rate)) continue;'),
            ('uint8_t sim_build(uint8_t x, uint8_t y, uint8_t kind)',
             'uint8_t trial_native_build(uint8_t x, uint8_t y, uint8_t kind)'),
        ),
        "campaign/shifts.c": (
            ('static void gang(uint8_t id)', 'uint8_t trial_gang(uint8_t units, uint8_t pit);\n\nstatic void gang(uint8_t id)'),
            ('uint8_t n=m->kind==B_DRILL ? 3u : 5u;', 'uint8_t n=trial_gang(m->kind==B_DRILL ? 3u : 5u,id);'),
            ('uint8_t campaign_next(void) MINE_BANKED', 'uint8_t trial_native_next(void) MINE_BANKED'),
        ),
        "campaign/letters.c": (
            ('void campaign_report(uint8_t id,uint8_t forced) MINE_BANKED', 'void trial_native_report(uint8_t id,uint8_t forced) MINE_BANKED'),
            ('void campaign_dispatch(uint8_t id,uint8_t message,uint8_t charge) MINE_BANKED',
             'void trial_native_dispatch(uint8_t id,uint8_t message,uint8_t charge) MINE_BANKED'),
        ),
    }
    for relative, replacements in edits.items():
        path = ROOT / "mine" / relative
        source = path.read_text()
        for old, new in replacements:
            source = replace_once(source, old, new)
        (folder / path.name).write_text(source)
    subprocess.run(
        ["make", "--no-print-directory", "-s", "-C", str(ROOT / "mine"),
         "-f", "Makefile", "-f", "../acceptance/undertaking-balance/trials/trials.mk",
         f"TRIAL_TMP={folder}", "campaign-trials"], check=True,
    )
    return folder / "trials"


def read_trials(data):
    reader = csv.DictReader(io.StringIO(data.decode("ascii")))
    groups = {"sample": {}, "reference": {}}
    for raw in reader:
        plan, group = raw["plan"], raw["group"]
        row = {key: int(value) for key, value in raw.items() if key not in {"plan", "group", "deed"}}
        assert row["sold_at_8"] <= row["sold_at_16"] <= row["sold_at_24"] <= row["sold"]
        assert row["first_ship"] <= row["last_ship"] <= 48
        assert row["east_cost"] in {0, 23}
        assert row["first_fault"] <= row["first_fault_known"] or not row["first_fault_known"]
        assert row["return_shifts"] <= row["travel_shifts"]
        if row["east_cost"]:
            assert row["house_before_order"] == row["house_after_order"] + 23
            assert row["west_at_order"] <= (12 if plan in {"combined_early", "combined_service"} else 6)
            assert row["first_east_use"] >= row["order_shift"] or not row["first_east_use"]
            assert row["house_after_order"] >= (24 if plan == "combined_floor24" else 12)
            assert row["pit_at_order"] >= (24 if plan.startswith("field_") else 28)
        if plan.startswith("field_"):
            assert row["field_ticks"] == 48 * 64 and not row["travel_shifts"]
            assert row["first_ship"] == (row["first_field_sale_tick"] + 63) // 64
            assert row["last_ship"] == (row["last_field_sale_tick"] + 63) // 64
        else:
            assert not row["field_ticks"]
        assert row["sold"] + row["cargo_remaining"] + row["west_remaining"] + (
            row["east_remaining"] if row["east_cost"] else 0
        ) == row["west_initial"] + row["cargo_initial"] + row["east_added"]
        by_deed = groups[group].setdefault(plan, {})
        assert raw["deed"] not in by_deed
        by_deed[raw["deed"]] = row
    assert not set(SAMPLE).intersection(REFERENCE)
    assert len(groups["sample"]) == len(groups["reference"]) == 20
    assert set(groups["sample"]) == set(groups["reference"])
    for group, expected in (("sample", SAMPLE), ("reference", REFERENCE)):
        assert all(tuple(rows) == expected for rows in groups[group].values())
    return groups


def summaries(sample):
    metrics = ("west_initial", "east_initial", "sold_at_8", "sold_at_24", "sold", "net", "gross",
               "house_at_8", "house_at_24", "house_final", "pit_final", "note_due", "post_pending",
               "first_ship", "last_ship", "blocked_shifts", "owner_orders", "return_shifts",
               "field_repair_orders", "field_repair_cost", "owner_service_cost", "first_field_sale_tick", "last_field_sale_tick",
               "east_added", "order_shift", "house_after_order", "officer_fix_cost")
    success_metrics = {"order_shift", "house_after_order", "east_added"}
    counts = ("officer_loss", "patrols_used", "guard_saves", "officer_fixes", "incident_deferrals",
              "house_deferrals", "pit_deferrals", "arrears_deferrals", "other_deferrals", "owner_service_orders")
    for plan, trials in sample.items():
        rows = list(trials.values())
        yield {
            "plan": plan,
            "orders": sum(row["east_cost"] > 0 for row in rows),
            "east_used": sum(row["first_east_use"] > 0 for row in rows),
            "depleted": sum(not row["west_remaining"] and (not row["east_cost"] or not row["east_remaining"])
                            for row in rows),
            "visits": sum(row["return_visits"] > 0 for row in rows),
            "terminal_blocked": sum(row["fault_final"] not in {0, 4} and bool(
                row["west_remaining"] or (row["east_cost"] and row["east_remaining"])
            ) for row in rows),
            "n_with_audit_penalty": sum(row["note_audit"] == 1 for row in rows),
            **{f"total_{field}": sum(row[field] for row in rows) for field in counts},
            **{f"median_{field}": median(row[field] for row in rows if field not in success_metrics or row["east_cost"])
               if field not in success_metrics or any(row["east_cost"] for row in rows) else "" for field in metrics},
        }


def csv_bytes(rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("ascii")


def evidence(data):
    groups = read_trials(data)
    sample = groups["sample"]
    comparisons = {}
    for left, right in PAIRS:
        deltas = {}
        for key in ("sold_at_8", "sold_at_24", "sold", "net", "last_ship", "house_final", "owner_orders", "blocked_shifts"):
            values = [sample[right][deed][key]-sample[left][deed][key] for deed in SAMPLE]
            deltas[key] = dict(min=min(values), median=median(values), max=max(values),
                               greater=sum(n>0 for n in values), less=sum(n<0 for n in values))
        comparisons[f"{right} minus {left}"] = deltas
    provenance = {
        "native_basis": "R8 f70fa07",
        "horizon_shifts": 48,
        "sample_size": len(SAMPLE),
        "reference_deeds": REFERENCE,
        "trial_count": sum(len(plans["baseline"]) * len(plans) for plans in groups.values()),
        "full_csv_sha256": sha256(data).hexdigest(),
        "paired_differences_for_sample": comparisons,
    }
    return {
        "summary.csv": csv_bytes(list(summaries(sample))),
        "reference.csv": csv_bytes([row for row in csv.DictReader(io.StringIO(data.decode("ascii")))
                                    if row["group"] == "reference"]),
        "results.json": (json.dumps(provenance, indent=2) + "\n").encode("ascii"),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--deed", metavar="HEX", help="print every trial for this deed")
    action.add_argument("--fixtures", action="store_true", help="run the budget, authority and rollback fixtures")
    action.add_argument("--record", action="store_true", help="regenerate the committed evidence")
    parser.add_argument("--csv", type=Path, help="also write the full set of per-deed measurements")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="ono-trials-") as directory:
        binary = build(Path(directory))
        if args.fixtures:
            subprocess.run([binary, "fixtures"], check=True)
            return
        if args.deed:
            subprocess.run([binary, args.deed], check=True)
            return
        subprocess.run([binary, "fixtures"], check=True)
        data = subprocess.check_output([binary])
    if args.csv:
        args.csv.write_bytes(data)
    for name, expected in evidence(data).items():
        path = HERE / name
        if args.record:
            path.write_bytes(expected)
        elif not path.exists() or expected != path.read_bytes():
            raise SystemExit(f"{name} differs from this run")
    print("PASS 5,260 paired native trials and four fixture groups")


if __name__ == "__main__":
    main()
