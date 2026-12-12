#!/usr/bin/env python3
"""An industrial House earns the mayor's favour, then stands for office.

Run with python campaign/industrial_test.py after building the battery game.
All three sessions use the cartridge controls. The second and third boot
from the same battery image to compare an appointment with a recall.
"""
import hashlib
import json
from pathlib import Path

from playtest import BUILD, E, ROM, Run, digest

SEED = 0x0040
STEWARD = 2
WORKS = E["DISTRICT"]
REGENT = E["CITY_COUNCIL"]
CINDER, SALT, ICHOR, GLASS, TONIC, COIL, SEAL = range(7)


def inventory(t):
    return [t.r("inventory", i) for i in range(E["GOODS"])]


def report(t, site, name):
    t.desk()
    t.nav("TITLES")
    t.nav("REPORT", site)
    t.capture(name)


def post(t, office):
    t.desk()
    t.nav("OFFICERS")
    t.nav("OFFICER", STEWARD)
    t.nav("WATCH", STEWARD)
    t.act("ASSIGN", office * 8 + STEWARD + 1)
    assert t.lease(WORKS, "officer") == (STEWARD + 1 if office == WORKS else 0)
    assert t.r("regent") == (STEWARD + 1 if office == REGENT else 0)


def supply(t):
    t.launch(seed=SEED)
    assert t.r("mineral") == CINDER and t.r("deal") + GLASS == SEAL
    assert not any(inventory(t))
    t.nav("WORKS")
    t.act("WITHDRAW")
    t.act("LOCAL_BUILD")
    t.shifts(3)
    t.back("MINE")
    t.nav("REPORT", 0)
    t.capture("pit-freight")
    held = inventory(t)[CINDER]
    t.travel(E["CITY"])
    t.capture("first-arrival")
    assert held and t.lease(0, "due") and t.lease(0, "cargo", "letter")
    arriving = t.lease(0, "cargo", "letter")
    t.shifts(t.lease(0, "due"))
    assert inventory(t)[CINDER] == held + arriving
    assert t.lease(0, "cargo", "known") == arriving
    report(t, 0, "freight-by-post")
    # The public quay bankrolls the two College terms and the first lease.
    t.shifts(earn=215)
    t.district(6)
    t.act("STUDY")
    t.act("STUDY")
    assert t.r("research") == 2
    t.nav("RECIPES")
    t.capture("four-arts")
    t.district(4)
    t.capture("exchange")
    assert inventory(t)[CINDER] >= 4 and not any(inventory(t)[1:])
    purchases = []
    for good, amount in [(SALT, 4), (ICHOR, 2)]:
        t.nav("GOOD", good)
        if good == SALT:
            t.capture("salt-quote")
        price, stock, cash = t.r("price", good), t.r("supply", good), t.r("cash")
        for _ in range(amount):
            t.act("BUY_GOOD", good)
        assert t.r("cash") == cash - price * amount
        assert inventory(t)[good] == amount and t.r("supply", good) == stock - amount
        purchases.append(dict(good=good, units=amount, price=price))
        if good == SALT:
            t.capture("salt-purchased")
        t.back("MARKET")
    t.shifts(earn=130)
    return dict(cinder_on_departure=held, cinder_by_post=arriving,
                extracted=t.r("extracted"), purchases=purchases)


def run_glass(t, name):
    t.district(0)
    t.nav("MILL", 0)
    t.capture(name + "-before")
    before = inventory(t)
    made, spent = t.r("crafted"), t.lease(WORKS, "spent")
    t.shifts(1)
    after = inventory(t)
    # By this point the original pit has stopped. Check the entire ledger.
    assert after == [before[CINDER] - 1, before[SALT] - 1, before[ICHOR], before[GLASS] + 1, 0, 0, 0], t.dump()
    assert t.r("crafted") == made + 1 and t.lease(WORKS, "spent") == spent + 1
    for field in ["units", "cargo", "cost"]:
        assert t.lease(WORKS, field, "known") == 1
    assert t.lease(WORKS, "tick", "known") == t.r("turn")
    t.capture(name + "-after")
    report(t, WORKS, name + "-accounts")
    return dict(turn=t.r("turn"), before=before, after=after, cost=1)


def advance(t):
    # Lend while the works stand empty so maturity is visible in House
    # receipts on a shift with no rents, freight, wages or other income.
    t.district(0)
    t.nav("NOTEBOOK", 0)
    t.capture("advance")
    before = t.r("cash")
    for ward in range(2):
        t.act("LEND", ward)
        t.nav("LOANS")
        if not ward:
            t.nav("NOTEBOOK", 1)
    t.capture("two-notes")
    assert t.r("cash") == before - 52
    claims = [t.r("claim", i) for i in range(2)]
    assert claims == [34 + t.r("dynasty", i) for i in range(2)]
    t.shifts(3)
    assert all(t.r("maturity", i) == 1 for i in range(2))
    assert not t.r("leverage")
    cash = t.r("cash")
    t.shifts(1)
    assert t.r("cash") == cash + sum(claims) and t.r("leverage") == 2
    assert not any(t.r("claim", i) or t.r("maturity", i) for i in range(2))
    t.capture("collected")
    return dict(principal=52, repaid=claims, turn=t.r("turn"))


def empty_mill(t):
    t.district(0)
    t.capture("lease-offer")
    t.commission(WORKS)
    t.nav("MILL", 0)
    t.act("AUTOMATE", 0, error="NO_OFFICER")
    assert not t.lease(WORKS, "autonomous")
    t.recruit(STEWARD, WORKS)
    assert t.agent(STEWARD, "grade") == 4 and t.agent(STEWARD, "trade") == 2
    t.capture("glass-steward")
    t.district(0)
    t.nav("MILL", 0)
    t.act("AUTOMATE")
    first = run_glass(t, "first-batch")
    # One appointment only. Moving the steward to Council leaves the paid
    # instruction in place but there is no one to operate the machinery.
    post(t, REGENT)
    t.district(0)
    t.capture("vacant")
    delay = t.lease(WORKS, "timer")
    assert delay > 1
    spent = t.lease(WORKS, "spent")
    t.shifts(1)
    assert t.lease(WORKS, "autonomous") and not t.lease(WORKS, "fault")
    assert inventory(t) == first["after"] and t.lease(WORKS, "spent") == spent
    report(t, WORKS, "idle")
    t.shifts(delay - 1)
    assert t.lease(WORKS, "fault") == E["RUIN"]
    notes = advance(t)
    # Schedule the mine inspection near the next council challenge while
    # leaving enough time to re-open and secure support before the train.
    t.shifts((1 - t.r("turn") - t.r("month")) % 6)
    post(t, WORKS)
    t.district(0)
    t.nav("MILL", 0)
    t.capture("service-halted")
    # An appointed steward cannot work through a closure.
    t.shifts(1)
    assert inventory(t) == first["after"] and t.r("crafted") == 1
    assert t.lease(WORKS, "spent") == spent and t.lease(WORKS, "autonomous")
    t.nav("UPKEEP", WORKS)
    t.capture("repair-bill")
    t.act("REPAIR", WORKS)
    cost = t.lease(WORKS, "spent") - spent
    assert cost and not t.lease(WORKS, "fault")
    second = run_glass(t, "reopened")
    return dict(first=first, shifts_to_raid=delay, repair_cost=cost, resumed=second), notes


def commission(t):
    # Guest workshops consume the two standing-order Glass shipments.
    chain = []
    for product, left, right, label in [(TONIC, SALT, ICHOR, "tonic"),
                                        (COIL, GLASS, CINDER, "coil"),
                                        (SEAL, COIL, TONIC, "seal")]:
        ward = product - GLASS
        t.district(ward)
        t.nav("MILL", ward)
        t.capture(label)
        expected = inventory(t)
        cash = t.r("cash")
        for _ in range(2):
            t.act("MAKE", ward)
            expected[left] -= 1
            expected[right] -= 1
            expected[product] += 1
            assert inventory(t) == expected
        assert t.r("cash") == cash - 8
        chain.append(dict(product=product, after=expected, fee=8))
    assert t.r("crafted") == 8 and inventory(t)[SEAL] == 2
    t.district(4)
    t.nav("DEMAND")
    t.capture("mayor")
    turn, ask = t.r("turn"), t.r("price", SEAL)
    cash, receipts = t.r("cash"), t.r("receipts")
    t.pick(E["OP_ACTION"] + E["ACT_CONTRACT"], 0, "NEWS")
    t.events.append([t.p.frame_count, "CONTRACT", 0, t.r("turn"), t.r("cash")])
    t.capture("commission-paid")
    assert t.r("turn") == turn + 1 and t.r("leverage") == 3
    assert t.r("act_value") == ask + 12 and inventory(t)[SEAL] == 1
    income = ask + 12 + t.lease(WORKS, "gross", "known")
    assert t.r("receipts") == receipts + income and t.r("cash") == cash + income
    assert t.r("deal") + GLASS != SEAL and t.r("city_stage") == 2
    t.back("DEMAND")
    return dict(workshops=chain, seal_ask=ask, paid=ask + 12)


def endorse(t, ward):
    if not t.r("votes", ward):
        t.act("CANVASS", ward)
    balance = t.r("leverage")
    assert t.r("votes", ward) == 1
    t.act("MERCY", ward)
    assert t.r("votes", ward) == 3 and t.r("leverage") == balance - 1
    assert t.lease(WORKS + ward, "sway", "known") == 3


def career(t):
    goods = supply(t)
    mill, loans = empty_mill(t)
    trade = commission(t)
    t.district(0)
    endorse(t, 0)
    post(t, REGENT)
    t.district(5)
    t.capture("regent")
    t.nav("VOTES")
    t.capture("one-seat")
    t.save()
    return dict(goods=goods, mill=mill, loans=loans, trade=trade, turn=t.r("turn"),
                rng=t.r("rng"), votes=t.r("votes"))


def inspection(t, start, keep):
    t.resume(start["turn"])
    assert t.r("rng") == start["rng"] and t.r("votes") == start["votes"] == 3
    assert t.r("regent") == STEWARD + 1 and t.r("leverage") == 2
    assert t.lease(WORKS, "autonomous") and not t.lease(WORKS, "officer")
    assert not t.lease(WORKS, "patrol") and t.r("heat") == 0
    if not keep:
        t.desk()
        t.nav("OFFICERS")
        t.nav("OFFICER", STEWARD)
        t.act("ASSIGN", REGENT * 8)
        assert not t.r("regent")
    t.district(5)
    t.capture("appointment")
    # Only one ward has support, so both trials face the same challenger.
    challenge = start["turn"] + 6 - ((start["turn"] + t.r("month")) % 6)
    t.travel(E["RED_PIT"], "second-claim")
    assert start["turn"] < challenge <= t.r("turn"), t.dump()
    expected = 3 if keep else 2
    assert t.r("votes") == expected and not t.lease(WORKS, "fault")
    t.commission(E["RED_PIT"])
    t.travel(E["CITY"])
    t.capture("grown-city")
    assert t.r("turn") < challenge + 6
    assert t.lease(WORKS, "sway", "known") == t.r("votes") == expected
    t.district(5)
    t.capture("seats")
    t.nav("VOTES")
    t.capture("votes")
    t.nav("LETTERS")
    t.capture("night-post")
    assert any(("Guard held" if keep else "Vote lost") in row for row in t.lines()), t.dump()
    return dict(turn=t.r("turn"), challenge=challenge, votes=t.r("votes"),
                rng=t.r("rng"), regent=t.r("regent"), cash=t.r("cash"))


def elect(t):
    t.shifts(earn=115)
    for ward in (1, 2):
        t.district(ward)
        t.commission(WORKS + ward)
        endorse(t, ward)
    assert t.r("leverage") == 0 and inventory(t)[SEAL] == 1
    t.district(5)
    t.capture("council")
    t.nav("VOTES")
    t.capture("majority")
    t.back("COUNCIL")
    bond = 18 * sum(bool(t.lease(i, "fault", "known")) for i in range(2))
    cash = t.r("cash")
    t.pick(E["OP_REVIEW"] + E["ACT_STAND"], 0, "CONFIRM")
    t.capture("surety")
    t.pick("OP_ACCEPT", target="WOKE")
    t.events.append([t.p.frame_count, "STAND", 0, t.r("turn"), t.r("cash")])
    assert t.r("victory") and t.r("crisis") and t.r("cash") == cash - bond
    t.capture("provost")
    t.pick("OP_HERE")
    t.district(5)
    t.capture("in-office")
    return dict(turn=t.r("turn"), bond=bond, cash=t.r("cash"), clock=t.r("clock"))


def qualify(folder: Path):
    t = Run(folder)
    try:
        start = career(t)
    finally:
        main, battery = t.stop()
    trials = {}
    for keep, name in [(False, "recall"), (True, "regency")]:
        t = Run(folder / name, ram=battery)
        try:
            outcome = inspection(t, start, keep)
            if keep:
                office = elect(t)
        finally:
            trace, _ = t.stop()
        trials[name] = dict(result=outcome, trace=trace)
    for key in ["turn", "challenge", "rng"]:
        assert trials["recall"]["result"][key] == trials["regency"]["result"][key]
    return dict(rom_sha256=digest(ROM), seed=f"{SEED:04X}", career=start,
                battery_sha256=hashlib.sha256(battery).hexdigest(), main=main,
                trials=trials, election=office)


if __name__ == "__main__":
    out = BUILD / "industrial"
    result = qualify(out)
    (out / "industrial.json").write_text(json.dumps(result, indent=2) + "\n")
    print("PASS", result["election"]["turn"], "shifts to office on", result["rom_sha256"][:12])
