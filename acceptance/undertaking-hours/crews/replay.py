#!/usr/bin/env python3
"""Check actual crew costs and ore production with the native cartridge controls."""

import argparse
import json
import os
from pathlib import Path
import sys

MINE = Path(__file__).resolve().parents[3] / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

from native import LAYOUT_SIZE, MAX_MACHINES, WORLD_WIDTH
from playtest import E, ROM, Run, SIZE, TABLE, digest, intro

HOME, RED = E["HOME_PIT"], E["RED_PIT"]
HIRE, DISCHARGE, RELIEVE, POST = 48, 49, 26, 2
SIM_SIZE = LAYOUT_SIZE + 2 + MAX_MACHINES  # Salvage and drill basis follow the entities.


def crew(run, pit, field):
    address = run.s["_realm"] + TABLE["Realm"]["hours"][0]
    address += TABLE["Hours"]["crew"][0] + SIZE["HoursCrew"] * pit
    return run.read("HoursCrew", address, field)


def sample(run, pit):
    offsets = dict(cash=intro.CASH, extracted=intro.EXTRACTED, sold=intro.SOLD,
                   fuel_paid=intro.FUEL, wages=intro.WAGES, tick=intro.CLOCK)
    if pit == run.r("active"):
        state = {key: run.state(offset) for key, offset in offsets.items()}
        terrain = run.s["_world_terrain_cells"]
        bank = 0
    else:
        bank = E["PIT_BANK"] + pit
        sim = run.s["_dormant"]
        state = {key: int.from_bytes(bytes(run.m[bank, sim + offset:sim + offset + 2]), "little")
                 for key, offset in offsets.items()}
        assert run.s["_mine_sim"] + SIM_SIZE == run.s["_fuel_owed"]
        terrain = sim + SIM_SIZE
    ore = terrain + 9 * WORLD_WIDTH + 7
    return dict(**state, bank=bank,
                stock=run.m[bank, ore] if bank else run.m[ore],
                shift=run.r("turn"), hands=crew(run, pit, "hands"),
                posts=crew(run, pit, "assigned"), bunker=crew(run, pit, "bunker"),
                units=run.lease(pit, "units"), fault=run.lease(pit, "fault"))


def opening(run):
    run.launch()
    run.nav("WORKS")
    run.act("WITHDRAW")
    run.back("MINE")


def field_payroll(run):
    opening(run)
    run.nav("CREWS", HOME)
    start = sample(run, HOME)
    cash = run.r("cash")
    op = E["OP_REVIEW"] + E["ACT_CREW"]
    run.pick(op, HIRE, "CONFIRM")
    run.capture("hire-quote")
    run.back("CREWS")
    assert sample(run, HOME) == start and run.r("cash") == cash
    run.act("CREW", HIRE)
    assert run.r("cash") == cash - 3 and crew(run, HOME, "hands") == 2
    assert "Field payroll $8" in " ".join(run.lines())
    run.tab(1)
    run.act("CREW", RELIEVE)
    assert crew(run, HOME, "assigned") == 0
    run.capture("vacant-starter")
    vacant = sample(run, HOME)
    run.shifts(1)
    after_wait = sample(run, HOME)
    assert after_wait["shift"] == vacant["shift"] + 1
    assert after_wait["wages"] == vacant["wages"] + 3
    for key in ("stock", "extracted", "sold", "bunker", "fault", "units", "tick"):
        assert after_wait[key] == vacant[key], (key, vacant, after_wait)
    assert after_wait["cash"] == vacant["cash"] - 3
    run.act("CREW", POST)
    assert crew(run, HOME, "assigned") == 4
    run.back("MINE")
    run.pick("OP_ENTER", target="field")
    staffed = sample(run, HOME)
    assert run.m[run.s["_hours_field_pay"]] == 8
    due = run.m[run.s["_payroll_timer"]]
    run.wait(lambda: run.state(intro.WAGES) > staffed["wages"], 6000)
    paid = sample(run, HOME)
    assert paid["tick"] == staffed["tick"] + due
    assert paid["wages"] == staffed["wages"] + 8 and paid["stock"] < staffed["stock"]
    assert paid["extracted"] > staffed["extracted"]
    run.capture("command-payroll")

    run.key("b", "MINE")
    run.nav("CREWS", HOME)
    run.act("CREW", DISCHARGE)
    assert crew(run, HOME, "hands") == 1 and crew(run, HOME, "assigned") == 4
    assert run.m[run.s["_hours_field_pay"]] == 4
    run.capture("idle-hand-discharged")
    return dict(commission=start, idle_before=vacant, idle_after=after_wait,
                field_before=staffed, field_after=paid, after_discharge=sample(run, HOME))


def banked_payroll(run):
    opening(run)
    run.shifts(earn=70)
    run.nav("CREWS", HOME)
    run.tab(1)
    run.act("CREW", RELIEVE)
    run.travel(RED)
    run.commission(RED)
    assert run.r("active") == RED
    away, foreground = sample(run, HOME), sample(run, RED)
    assert away["bank"] == E["PIT_BANK"] and away["posts"] == 0 and foreground["posts"] == 4
    run.act("WAIT", 1)
    idle, working = sample(run, HOME), sample(run, RED)
    assert idle["wages"] == away["wages"] + 2 and working["wages"] == foreground["wages"] + 2
    assert idle["cash"] == away["cash"] - 2
    assert idle["stock"] == away["stock"] and idle["extracted"] == away["extracted"]
    assert idle["bunker"] == away["bunker"] and idle["fault"] == away["fault"] == 0
    assert working["stock"] < foreground["stock"] and working["extracted"] > foreground["extracted"]
    assert working["bunker"] < foreground["bunker"]
    assert idle["tick"] == away["tick"] and working["tick"] == foreground["tick"]
    run.nav("CREWS", RED)
    run.capture("new-lease-roster")
    run.travel(HOME)
    run.pick("OP_ENTER", target="field")
    recalled = sample(run, HOME)
    assert run.r("active") == HOME and recalled["bank"] == 0 and recalled["posts"] == 0
    run.wait(lambda: run.state(intro.CLOCK) >= recalled["tick"] + 20, 2400)
    still_vacant = sample(run, HOME)
    assert still_vacant["stock"] == recalled["stock"] and still_vacant["extracted"] == recalled["extracted"]
    return dict(banked=(away, idle), foreground=(foreground, working),
                recalled=(recalled, still_vacant))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = dict(edition="Hours", seed="51A7", rom_sha256=digest(args.rom))
    for scenario in (field_payroll, banked_payroll):
        run = Run(args.out / scenario.__name__, rom=args.rom)
        try:
            result[scenario.__name__] = scenario(run)
        finally:
            trace, _ = run.stop()
        result[scenario.__name__]["trace"] = trace
        print(scenario.__name__, "passed", flush=True)
    (args.out / "native.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
