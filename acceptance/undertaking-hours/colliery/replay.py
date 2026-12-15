#!/usr/bin/env python3
"""Exercise standing coal bids, cold reload and joint wage restoration on the cartridge."""

import argparse
import json
import os
from pathlib import Path
import sys

MINE = Path(__file__).resolve().parents[3] / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

from playtest import E, ROM, Run, SIZE, TABLE, digest, intro

HOME, RED = E["HOME_PIT"], E["RED_PIT"]


def hours_address(run):
    return run.s["_realm"] + TABLE["Realm"]["hours"][0]


def sample(run, pit=HOME):
    hours = hours_address(run)
    crew = hours + TABLE["Hours"]["crew"][0] + SIZE["HoursCrew"] * pit
    records = hours + TABLE["Hours"]["spare"][0]
    bank = E["PIT_BANK"] + pit if pit != run.r("active") else None
    sim = run.s["_dormant"] if bank is not None else run.sim

    def meter(offset):
        if bank is None:
            return run.state(offset)
        return int.from_bytes(bytes(run.m[bank, sim + offset:sim + offset + 2]), "little")

    tail = bytes(run.m[2, records:records + 8])
    return dict(**{field: run.read("HoursCrew", crew, field)
                   for field in ("rule", "bunker", "wages", "usage", "assigned", "hands")},
                **{field: meter(offset) for field, offset in
                   (("pit_cash", intro.CASH), ("paid_wages", intro.WAGES), ("fuel_paid", intro.FUEL),
                    ("sales", intro.SOLD), ("gross", intro.SALES_GROSS), ("tick", intro.CLOCK))},
                fills=tail[pit], price_paid=tail[pit + 3], auto_spent=int.from_bytes(tail[6:], "little"),
                shift=run.r("turn"), quarter=run.read("Hours", hours, "quarter"), cash=run.r("cash"),
                receipts=run.r("receipts"), expenses=run.r("expenses"), active=run.r("active"), bank=bank,
                fault=run.lease(pit, "fault"))


def opening(run):
    run.launch()
    run.nav("WORKS")
    run.act("WITHDRAW")
    run.back("MINE")


def register(run, pit=HOME):
    run.nav("CREWS", pit)
    run.nav("SUPPLY", pit)
    run.tab(1)
    assert "Standing bid" in run.lines()[0]


def bid(run, ceiling, pit=HOME):
    run.act("PLEDGE", ceiling * 4 + pit)


def clock(record):
    return record["shift"] * 4 + record["quarter"]


def purchase(before, after, pit):
    cost = 4 * after["price_paid"]
    assert before["bunker"] <= 2 and 0 < after["price_paid"] <= before["rule"]
    assert after["fills"] == before["fills"] + 1 and after["auto_spent"] == before["auto_spent"] + cost
    assert after["expenses"] == before["expenses"] + cost
    assert after["cash"] == before["cash"] + after["receipts"] - before["receipts"] - cost
    assert after["cash"] >= 12 and after["shift"] == before["shift"] + 1
    assert after["bunker"] + after["usage"] == before["bunker"] + before["usage"] + 4
    assert after["tick"] == before["tick"] and after["fuel_paid"] == before["fuel_paid"]
    assert after["wages"] == 2 and after["paid_wages"] == before["paid_wages"] + 2
    assert after["sales"] > before["sales"]
    assert after["active"] == before["active"]
    assert after["bank"] == (None if after["active"] == pit else E["PIT_BANK"] + pit)


def until_delivery(run, pit=HOME, from_register=True):
    shifts = []
    for _ in range(12):
        before = sample(run, pit)
        if from_register:
            run.shifts(1)
        else:
            run.act("WAIT", 1)
        after = sample(run, pit)
        shifts.append(after)
        if after["fills"] > before["fills"]:
            purchase(before, after, pit)
            return dict(before=before, after=after, shifts=shifts)
        assert after["auto_spent"] == before["auto_spent"]
    raise AssertionError("standing bid never filled")


def current(folder, rom):
    run = Run(folder / "current", rom=rom)
    try:
        opening(run)
        register(run)
        opening_bid = sample(run)
        review = E["OP_REVIEW"] + E["ACT_PLEDGE"]
        run.pick(review, 4, "CONFIRM")
        run.capture("unsigned-bid")
        run.back("SUPPLY")
        assert sample(run) == opening_bid
        bid(run, 1)
        cheap = sample(run)
        assert cheap["rule"] == 1 and clock(cheap) == clock(opening_bid) + 1
        assert cheap["cash"] == opening_bid["cash"]
        assert "Too high" in " ".join(run.lines())
        bid(run, 2)
        revised = sample(run)
        assert revised["rule"] == 2 and clock(revised) == clock(cheap) + 1
        bid(run, 0)
        withdrawn = sample(run)
        assert withdrawn == dict(revised, rule=0)
        run.capture("withdrawn-bid")
        bid(run, 4)
        standing = sample(run)
        assert standing["rule"] == 4 and clock(standing) == clock(withdrawn) + 1
        first = until_delivery(run)
        run.capture("first-order-filled")
        run.save("saved-standing-bid")
        expected = sample(run)
    finally:
        trace, battery = run.stop()

    loaded = Run(folder / "reload", ram=battery, rom=rom)
    try:
        loaded.resume(expected["shift"])
        loaded.here()
        register(loaded)
        assert sample(loaded) == expected
        loaded.capture("restored-standing-bid")
        second = until_delivery(loaded)
        before_revoke = sample(loaded)
        bid(loaded, 0)
        assert sample(loaded) == dict(before_revoke, rule=0)
        loaded.shifts(2)
        after_revoke = sample(loaded)
        assert after_revoke["fills"] == before_revoke["fills"]
        assert after_revoke["auto_spent"] == before_revoke["auto_spent"] and not after_revoke["bunker"]
    finally:
        reload_trace, _ = loaded.stop()
    return dict(first=first, second=second, last=after_revoke,
                orders=[opening_bid, cheap, revised, withdrawn, standing],
                trace=trace, reload_trace=reload_trace)


def archived(folder, rom):
    run = Run(folder / "archived", rom=rom)
    try:
        opening(run)
        register(run)
        bid(run, 4)
        run.shifts(earn=70)
        run.travel(RED)
        run.commission(RED)
        assert run.r("active") == RED and sample(run)["bank"] == E["PIT_BANK"]
        delivery = until_delivery(run, from_register=False)
        untouched = sample(run, RED)
        assert untouched["rule"] == untouched["fills"] == 0
        assert untouched["active"] == RED and untouched["bank"] is None
        run.capture("active-red-after-home-delivery")
    finally:
        trace, _ = run.stop()
    return dict(delivery=delivery, red=untouched, trace=trace)


def restore_service(folder, rom):
    run = Run(folder / "relief", rom=rom)
    try:
        opening(run)
        run.nav("CREWS", HOME)
        run.tab(1)
        run.act("CREW", 26)
        run.tab(0)
        for _ in range(6):
            run.act("CREW", 48)
        for _ in range(5):
            if run.lease(HOME, "fault"):
                break
            run.shifts(1)
        strike = sample(run)
        assert strike["fault"] == E["STRIKE"] and strike["pit_cash"] == 0
        debt = run.m[run.s["_wages_owed"]]
        assert debt == 4 and strike["hands"] == 7
        run.tab(1)
        run.act("CREW", 2)
        run.back("MINE")
        run.nav("UPKEEP", HOME)
        before = sample(run)
        run.pick(E["OP_REVIEW"] + E["ACT_RELIEVE"], HOME, "CONFIRM")
        run.capture("joint-restoration-quote")
        run.back("UPKEEP")
        run.act("RELIEVE", HOME, error="SHORT_CASH")
        assert sample(run) == before and run.m[run.s["_wages_owed"]] == debt
        run.shifts(earn=40)
        funded = sample(run)
        run.act("RELIEVE", HOME)
        restored = sample(run)
        assert restored["cash"] == funded["cash"] - debt - 24
        assert restored["expenses"] == funded["expenses"] + debt + 24
        assert restored["pit_cash"] == 24 and not restored["fault"]
        assert restored["paid_wages"] == funded["paid_wages"] + debt
        assert restored["sales"] == funded["sales"] and restored["gross"] == funded["gross"]
        assert not run.m[run.s["_wages_owed"]] and clock(restored) == clock(funded) + 1
        run.shifts(1)
        working = sample(run)
        assert working["sales"] > restored["sales"] and not working["fault"]
        assert working["paid_wages"] == restored["paid_wages"] + 8
        run.capture("service-in-use")
    finally:
        trace, _ = run.stop()
    return dict(debt=debt, strike=strike, refused=before, funded=funded, restored=restored,
                working=working, trace=trace)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = dict(edition="Hours", seed="51A7", rom_sha256=digest(args.rom))
    for scenario in (current, archived, restore_service):
        result[scenario.__name__] = scenario(args.out, args.rom)
        print(scenario.__name__, "passed", flush=True)
    (args.out / "native.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
