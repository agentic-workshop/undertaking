#!/usr/bin/env python3
"""Play the First Shift accounts through named menus and signed lesson saves."""

import argparse
import json
import os
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[3]
LESSONS = ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints"
os.environ["UNDERTAKING_HOURS"] = "1"
sys.path[:0] = [str(ROOT / "mine/campaign"), str(ROOT / "mine/tools/replay")]
import deep_test
from deep_test import Deep, Lens
from native import CONFIRM_REPAIR, CONTEXT, FIELD
from playtest import E, SIZE, TABLE, Run, digest, intro


HOME, ABBEY, CITY = (E[name] for name in ("HOME_PIT", "RED_PIT", "CITY"))
BREAD_ON_THE_TALLY = 18
HIRE_HAND = 48


class AccountsRun(Deep):
    def __init__(self, output, rom, save=None):
        ram = (LESSONS / f"{save}.sav").read_bytes() if save else None
        Run.__init__(self, output, ram=ram, rom=rom)
        self.lens = Lens(self)
        self.orders = []

    def press(self, button):
        self.buttons.append((self.p.frame_count, button))
        self.p.button(button, delay=4)
        self.advance(6)

    def wait(self, predicate, limit=80):
        for _ in range(limit):
            if self.u("quiet"):
                self.advance(6)
                self.press("a")
                Run.wait(self, lambda: not self.u("quiet"), 60)
            if predicate():
                return
            self.advance(1)
        raise AssertionError(self.dump())

    def opening(self, button, page):
        self.press(button)
        self.wait(lambda: self.house(intro.PAGE) == page and self.m[self.v + intro.READY], 1600)
        # A guided curtain can open just after the underlying scene is ready.
        self.advance(24)
        self.wait(lambda: self.house(intro.PAGE) == page and self.m[self.v + intro.READY], 1600)

    def review(self, action, arg):
        self.pick(E["OP_REVIEW"] + E[f"ACT_{action}"], arg, "CONFIRM")

    def sign(self, page):
        self.pick("OP_ACCEPT", target=page)


def check(run, observations, label, expected):
    run.check()
    lines = [" ".join(line.replace("\ufffd", "").split()) for line in run.lines() if line]
    for phrase in expected:
        assert any(phrase in line for line in lines), (label, phrase, run.dump())
    run.capture(label)
    observations[label] = dict(lines=lines, **run.captures[label])


def crew(run, pit, field):
    start = run.s["_realm"] + TABLE["Realm"]["hours"][0] + TABLE["Hours"]["crew"][0]
    return run.read("HoursCrew", start + pit * SIZE["HoursCrew"], field)


def first_sale(run, observations):
    run.key("a", "ORIGIN")
    run.key("select", "ORIGIN")
    if not run.u("intro"):
        run.key("b", "ORIGIN")
    run.key("a", "deed")
    run.opening("a", intro.TOWN)
    run.wait(lambda: run.house(intro.PAGE) == intro.REPORT and run.m[run.v + intro.READY], 1700)
    run.opening("a", intro.TOWN)
    run.opening("up", intro.TOWN)
    run.opening("a", intro.BANK)
    run.opening("a", intro.OFFER)
    run.opening("a", intro.SIGNED)
    assert run.house(intro.LOAN) == 1
    run.press("a")
    run.wait(run.settled_mine, 500)
    assert run.m[run.ui:run.ui + 2] == [10, 4]
    assert run.pad("a") == CONTEXT
    run.focus("REPAIR")
    assert run.pad("a") == CONFIRM_REPAIR
    assert run.pad("a") == FIELD
    run.wait(lambda: run.state(intro.CASH) == 61 and run.state(intro.SOLD) == 6, 2100)
    run.key("b", "INTRO")
    run.pick("OP_HERE", target="MINE")
    run.nav("WORKS", HOME)
    run.review("WITHDRAW", HOME)
    check(run, observations, "first-draw-quote", [
        "Move to House $37", "Left in pit $24", "Pit till now $61", "Ore sold 6 for $30",
        "Wages paid $4 Note paid $7", "Sales after note $23", "above $28",
    ])
    run.sign("WORKS")
    before = run.r("turn"), run.r("cash")
    run.review("WITHDRAW", HOME)
    check(run, observations, "reserve-blocks-draw", ["No surplus to draw", "Draw keeps $24 in the pit"])
    assert run.find("OP_ACCEPT") is None
    run.key("a", "WORKS")
    assert before == (run.r("turn"), run.r("cash"))

    run.desk()
    run.tab(1)
    run.nav("CANDIDATES")
    run.nav("CANDIDATE", 0)
    run.review("RECRUIT", 0)
    run.sign("NEWS")
    run.nav("OFFICER", 0)
    run.nav("WATCH", 0)
    run.review("ASSIGN", (HOME << 4) | 1)
    run.sign("NEWS")
    run.here()
    run.nav("CREWS", HOME)
    run.review("CREW", (HOME << 6) | HIRE_HAND)
    run.sign("NEWS")
    check(run, observations, "first-bell-payroll", [
        "House $27", "Away payroll $3", "Hiring fee $3", "Bell sold 2 ore for $10",
        "Bell costs $5 incl. wages $3", "Filed pit till $28",
    ])


def trade(run, observations):
    run.resume(4)
    run.travel(CITY)
    run.desk()
    run.tab(4)
    run.nav("CASES")
    run.tab(3)
    run.nav("CASE", BREAD_ON_THE_TALLY)
    run.act("CASE", BREAD_ON_THE_TALLY)
    run.district(4)
    run.nav("GOOD", E["ICHOR"])
    run.pick(E["OP_ACTION"] + E["ACT_SELL_GOOD"], E["ICHOR"], "GOOD")
    run.key("a", "GOOD")
    check(run, observations, "ichor-receipt", ["SOLD Ichor", "House earns $7", "Cash $29 > $36", "House now $36"])
    run.back("GOOD")

    run.district(6)
    run.nav("SCIENCE")
    run.nav("TECHNIQUE", E["HX_HAULAGE"])
    run.act("RESEARCH", E["HX_HAULAGE"])
    run.district(4)
    run.nav("GOOD", E["CINDER"])
    run.pick(E["OP_ACTION"] + E["ACT_BUY_GOOD"], E["CINDER"], "GOOD")
    run.key("a", "GOOD")
    check(run, observations, "first-bell-trade", [
        "BOUGHT Cinder", "House pays $13", "Cash $18 > $5", "House now $17", "Bell change +$12",
    ])


def open_bunker(run, pit):
    run.here()
    run.nav("CREWS", pit)
    run.nav("SUPPLY", pit)


def bid(run, observations):
    run.resume(7)
    open_bunker(run, HOME)
    run.act("FUEL", HOME)
    run.here()
    run.nav("WORKS", HOME)
    run.act("DEPOSIT", HOME)
    run.enter()
    run.buy("FAST CART", 11, 8)
    run.key("b", "MINE")

    open_bunker(run, HOME)
    run.tab(1)
    run.review("PLEDGE", HOME | (3 << 2))
    check(run, observations, "unfunded-bid-quote", [
        "Nine Bells", "Up to $3 per sack", "Lot + $12 kept $24", "House $7 Short $17",
        "Buy 4 at 2 sacks or less", "Closes this shift.",
    ])
    run.sign("NEWS")
    check(run, observations, "bid-signed", [
        "House $33", "Nine Bells", "Up to $3 per sack", "Coal in bunker 7", "Orders filled 0",
    ])


def remote_bunker(run, observations):
    run.resume(9)
    open_bunker(run, HOME)
    run.act("FUEL", HOME)
    run.desk()
    run.nav("SHIFT")
    run.act("WORK")
    run.act("WORK")
    run.travel(ABBEY)
    run.act("BUY", ABBEY)
    run.desk()
    run.nav("SHIFT")
    run.act("WORK")
    assert run.r("where") == ABBEY and run.r("cash") == 53, run.dump()
    assert [crew(run, pit, "bunker") for pit in (HOME, ABBEY)] == [1, 14]

    run.desk()
    run.nav("TITLES")
    run.nav("REPORT", HOME)
    run.nav("SUPPLY", HOME)
    run.review("FUEL", HOME)
    run.sign("NEWS")
    check(run, observations, "remote-refill", [
        "Nine Bells", "Coal delivered 4", "Paid by the House $4", "Bunker now 5",
    ])
    run.back("SUPPLY")
    check(run, observations, "remote-bunker", ["Nine Bells", "Coal reserve 5/48"])
    run.tab(1)
    check(run, observations, "remote-bid", ["Nine Bells", "Buy 4 at 2 sacks or less", "Lot + $12 kept"])
    run.back("REPORT")
    check(run, observations, "remote-statement", ["Filed shift", "Ore under drills", "Coal bunker 5/48"])
    assert run.u("ref") == HOME and run.r("where") == ABBEY
    assert [crew(run, pit, "bunker") for pit in (HOME, ABBEY)] == [5, 14]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    deep_test.ROM = args.rom
    observations = {}
    for route, save in [(first_sale, None), (trade, "four-ore-sold"),
                        (bid, "back-from-town"), (remote_bunker, "a-second-mine")]:
        run = AccountsRun(args.out / route.__name__, args.rom, save)
        try:
            route(run, observations)
            print(f"PASS {route.__name__}", flush=True)
        finally:
            run.stop()
    report = dict(rom_sha256=digest(args.rom), symbols_sha256=digest(args.rom.with_suffix(".noi")),
                  observations=observations)
    (args.out / "observed.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"PASS {len(observations)} native account screens")


if __name__ == "__main__":
    main()
