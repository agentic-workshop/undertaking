#!/usr/bin/env python3
"""Run normal Hours cartridge orders from a matched cold-pit fixture."""

import argparse
from io import BytesIO
import json
import os
from pathlib import Path
import sys

MINE = Path(__file__).resolve().parents[3] / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

from deep_test import Deep, Lens
from native import BYTE_FIELDS, MACHINE_FIELDS, WORD_FIELDS, ore_stock
from playtest import E, ROM, Run, SIZE, TABLE, digest, intro

PIT = E["HOME_PIT"]
ORE, COAL = (7, 8), (8, 12)
BUY_COAL, HEW_COAL = 0, 8


class OperationRun(Deep):
    def __init__(self, out, rom):
        Run.__init__(self, out, rom=rom)
        self.lens = Lens(self)
        self.lens.rom = rom
        self.orders = []
        self.mine_views = {}


def hours_address(run):
    return run.s["_realm"] + TABLE["Realm"]["hours"][0]


def crew_address(run):
    return hours_address(run) + TABLE["Hours"]["crew"][0] + SIZE["HoursCrew"] * PIT


def sample(run):
    snapshot = run.lens.snapshot()
    world = run.lens.topology()
    crew = crew_address(run)
    cargo = dict(ore=0, coal=0)
    cargo["ore"] = snapshot.mine["crane_load"] + snapshot.mine["truck_load"]
    for site, good in ((ORE, "ore"), (COAL, "coal")):
        cargo[good] += snapshot.machine(*site)["ore"]
    for vehicle in [*snapshot.carts, snapshot.lift]:
        cargo["ore" if vehicle["tier"] else "coal"] += vehicle["load"]
    return dict(stock={good: ore_stock(world, *site) for site, good in ((ORE, "ore"), (COAL, "coal"))},
                cargo=cargo, shift=run.r("turn"), tick=snapshot.mine["tick"],
                extracted=snapshot.mine["extracted"], sold=snapshot.mine["sold"],
                revenue=snapshot.mine["revenue"], cash=snapshot.mine["cash"],
                wages=snapshot.mine["wages_paid"], fuel_paid=snapshot.mine["fuel_paid"],
                note_paid=run.word(run.h + intro.PAID), house=run.r("cash"), expenses=run.r("expenses"),
                receipts=run.r("receipts"), pending=run.lease(PIT, "remitted") + run.lease(PIT, "bag"),
                bunker=run.read("HoursCrew", crew, "bunker"), burned=run.read("HoursCrew", crew, "usage"),
                fault=run.lease(PIT, "fault"))


def prepare(run):
    run.launch()
    run.nav("WORKS")
    run.act("WITHDRAW")
    run.shifts(earn=70)
    run.act("DEPOSIT")
    run.act("DEPOSIT")
    run.enter()
    run.sink(12)
    run.drift(12, 9, 8, [9], 9, [(8, "DRILL")])
    run.key("b", "MINE")
    prepared = sample(run)
    assert prepared["stock"]["coal"] > 0
    assert f'Ore at drills {prepared["stock"]["ore"]}' in " ".join(run.lines())
    run.capture("ore-without-coal")
    run.nav("CREWS", PIT)
    run.act("CREW", 48)
    run.tab(1)
    run.act("CREW", 3)
    run.back("MINE")
    assert run.read("HoursCrew", crew_address(run), "assigned") == 12

    # Set up identical cold branches. Use ordinary orders for the workings,
    # every crew posting, both fuel orders and all subsequent production.
    run.m[2, crew_address(run) + TABLE["HoursCrew"]["bunker"][0]] = 0
    run.m[2, hours_address(run) + TABLE["Hours"]["quarter"][0]] = 0
    machines = run.sim + 2 * len(WORD_FIELDS) + len(BYTE_FIELDS)
    assert run.m[machines + MACHINE_FIELDS.index("kind")] == 3
    run.m[machines + MACHINE_FIELDS.index("timer")] = 0
    cold = sample(run)
    assert not cold["bunker"] and not cold["fault"]
    run.nav("CREWS", PIT)
    run.nav("SUPPLY", PIT)
    assert "Bunker empty. Boilers cold." in run.lines()
    run.capture("cold-register")
    state = BytesIO()
    run.p.save_state(state)
    return dict(prepared=prepared, cold=cold, construction=run.orders), state.getvalue()


def conserved(before, after, bought):
    a, b = before, after
    assert a["stock"]["ore"] + a["cargo"]["ore"] + a["sold"] == (
        b["stock"]["ore"] + b["cargo"]["ore"] + b["sold"])
    assert b["extracted"] - a["extracted"] == a["stock"]["ore"] - b["stock"]["ore"]
    assert a["stock"]["coal"] + a["cargo"]["coal"] + a["bunker"] + a["burned"] + bought == (
        b["stock"]["coal"] + b["cargo"]["coal"] + b["bunker"] + b["burned"])
    assert b["revenue"] - a["revenue"] == 5 * (b["sold"] - a["sold"])
    assert a["revenue"] + sum(b[f] - a[f] for f in (
        "cash", "wages", "fuel_paid", "note_paid", "receipts", "pending")) == b["revenue"]


def clear_cold_freight(run, cold):
    assert not cold["bunker"] and cold["cargo"]["coal"] > 0
    run.nav("CREWS", PIT)
    run.nav("SUPPLY", PIT)
    assert "Bunker empty. Boilers cold." in run.lines()
    run.capture("coal-still-in-freight")
    run.act("FUEL", BUY_COAL)
    ordered = sample(run)
    conserved(cold, ordered, 4)
    assert ordered["bunker"] == 4 and ordered["tick"] == cold["tick"]
    run.back("CREWS")
    run.back("MINE")
    run.enter()
    run.tick(cold["tick"] + 120)
    run.key("b", "MINE")
    delivered = sample(run)
    conserved(cold, delivered, 4)
    hauled = delivered["bunker"] + delivered["burned"] - ordered["bunker"] - ordered["burned"]
    assert hauled > 0 and delivered["sold"] > cold["sold"]
    return dict(ordered=ordered, delivered=delivered, coal_haulage=hauled)


def recovery(run, state, source, command):
    run.p.load_state(BytesIO(state))
    run.check("SUPPLY")
    before = sample(run)
    bought = 4 if source == BUY_COAL else 0
    run.pick(E["OP_REVIEW"] + E["ACT_FUEL"], source, "CONFIRM")
    quote = run.lines()
    run.capture("signed-quote")
    run.back("SUPPLY")
    assert sample(run) == before
    run.act("FUEL", source)
    after_order = sample(run)
    price = run.read("HoursCrew", crew_address(run), "price") if bought else 0
    assert after_order["house"] + bought * price == before["house"]
    assert after_order["expenses"] == before["expenses"] + bought * price
    assert after_order["bunker"] == 4 and after_order["burned"] == before["burned"]
    assert after_order["stock"]["coal"] == before["stock"]["coal"] - (4 - bought)
    assert after_order["cash"] == before["cash"]
    assert after_order["shift"] == before["shift"]
    if command:
        run.back("CREWS")
        run.back("MINE")
        run.enter()
        run.tick(before["tick"] + 150)
        run.capture("fuel-in-command")
        run.key("b", "MINE")
    else:
        run.shifts(1)
        run.capture("fuel-after-away-shift")
    after = sample(run)
    assert after["burned"] > before["burned"]
    assert after["stock"]["ore"] < before["stock"]["ore"]
    assert after["sold"] > before["sold"] and after["wages"] > before["wages"]
    assert after["fuel_paid"] == before["fuel_paid"]
    assert (after["tick"] > before["tick"]) == command
    conserved(before, after, bought)
    result = dict(quote=quote, price=price, before=before, after_order=after_order, after=after)
    if command:
        result["freight_restart"] = clear_cold_freight(run, after)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = dict(edition="Hours", seed="51A7", rom_sha256=digest(args.rom))
    run = OperationRun(args.out / "setup", args.rom)
    try:
        result["setup"], state = prepare(run)
    finally:
        result["setup"]["trace"], _ = run.stop()
    for clock in ("command", "away"):
        for source in ("bought", "hewn"):
            label = f"{clock}-{source}"
            run = OperationRun(args.out / label, args.rom)
            try:
                witness = recovery(run, state, BUY_COAL if source == "bought" else HEW_COAL,
                                   clock == "command")
            finally:
                trace, _ = run.stop()
            result[label] = dict(witness, trace=trace)
            print(label, "passed", flush=True)
    (args.out / "native.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
