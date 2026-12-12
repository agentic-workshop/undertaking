"""ONO-061. Pad-only campaign checks for the linked cartridge.

The campaign harness supplies playtest on sys.path. Symbol reads identify
states and the correct map addresses. Every change comes from the pad or
elapsed cartridge frames. Each route starts at a fresh title screen.
"""
import hashlib
from pathlib import Path

from playtest import BUILD, E, ROM, Run, intro


def private_repair(t):
    """Earn the full fitting price before riding and beat the messenger."""
    t.key("a", "ORIGIN")
    t.pick_seed(0x51A7)
    t.tap("down", intro.DEED)
    t.tap("a", duration=84)
    t.wait(lambda: t.state(intro.CASH) >= 67, 6500)
    t.tap("b", intro.DEED)
    t.tap("a", intro.TOWN)
    t.wait(lambda: t.house(intro.CONDITION) == 2, 100)
    t.tap("a", intro.STATION)
    t.tap("a", intro.EARLY)
    t.capture("beat-the-rider")
    t.tap("down", intro.EARLY)
    t.tap("a", duration=68)
    before = t.state(intro.ORDERS)
    t.tap("a", duration=25)
    t.tap("a")
    t.capture("own-funds")
    t.tap("a", duration=33)
    paid = t.state(intro.ORDERS) - before
    assert paid == 64 and t.r("ready") and t.m[t.sim + intro.LIFT_HP] == 20
    assert not t.house(intro.LOAN) and not t.house(intro.DUE)
    t.key("b", "INTRO")
    t.pick("OP_HERE", target="MINE")
    t.nav("WORKS")
    t.nav("NOTE")
    t.capture("no-creditor")
    assert any("pit till" in line.lower() for line in t.lines()), t.dump()
    return {"fitting_paid": paid, "loan": t.house(intro.LOAN)}


def nested_trip(t):
    """Interleave work with a survey receipt, then inspect a different map."""
    t.launch()
    places = {t.r("posts", i) for i in range(E["PLACES"])}
    start, target = [i for i in range(E["HEXES"]) if i not in places][:2]
    t.travel(E["NONE"], hex_id=start)
    survey = E["OP_ACTION"] + E["ACT_SURVEY"]
    t.pick(survey, 0, "NEWS")
    t.capture("survey-receipt")
    assert t.r("found", start >> 3) & (1 << (start & 7))
    t.key("select", "DESK")
    t.nav("SHIFT")
    t.act("WORK")
    t.back("DESK")
    t.back("WILD")
    assert t.find(survey, 0) is None, t.dump()
    t.capture("after-work")

    t.nav("WORLD")
    t.point(target)
    t.key("a", "RIDE")
    trip = t.lines()
    t.capture("trip-before")
    t.key("select", "DESK")
    t.nav("WORLD")
    assert t.r("focus") == t.r("home") == start
    t.back("DESK")
    t.back("RIDE")
    t.capture("trip-after")
    assert t.u("ref") == target and t.lines() == trip, (trip, t.dump())
    t.act("TRAVEL", target)
    t.check("WILD")
    assert t.r("home") == target and t.find(survey, 0) is not None
    t.pick(survey, 0, "NEWS")
    t.key("start", "GUIDE")
    t.back("WILD")
    return {"survey_hexes": [start, target], "trip_preserved": True}


def slow_post(t):
    """A distant officer is lost before the household receives the news."""
    t.launch(seed=0xFFFF)
    t.nav("WORKS")
    t.act("WITHDRAW")
    t.recruit(0, 0)
    t.here()
    t.nav("REPORT", 0)
    t.capture("local-steward")
    assert t.lease(0, "officer", "known") == 1 and "Inez Shaw" in " ".join(t.lines())
    t.travel(E["CITY"])
    t.desk()
    t.nav("SHIFT")
    for _ in range(18):
        t.act("WAIT", 1)
        if t.agent(0, "dead"):
            break
    lost = t.r("turn")
    assert t.agent(0, "dead") == E["UNREPORTED"] and t.lease(0, "due"), t.dump()
    assert t.lease(0, "officer", "known") == 1
    t.nav("LETTERS")
    assert "Killed" not in " ".join(t.lines())
    t.capture("post-before")
    t.desk()
    t.nav("OFFICERS")
    assert "memoriam" not in " ".join(t.lines()).lower()
    t.capture("roster-before")
    t.back("DESK")
    t.nav("SHIFT")
    for _ in range(10):
        t.act("WAIT", 1)
        if t.agent(0, "dead") == E["DEAD"]:
            break
    arrived = t.r("turn")
    assert arrived > lost and t.agent(0, "dead") == E["DEAD"]
    t.nav("LETTERS")
    notice = " ".join(t.lines())
    assert "Killed" in notice and "Inez Shaw" in notice, t.dump()
    t.capture("post-after")
    t.desk()
    t.nav("OFFICERS")
    t.capture("roster-after")
    assert "memoriam" in " ".join(t.lines()).lower() and not t.lease(0, "officer")
    return {"loss_shift": lost, "delivery_shift": arrived, "lag": arrived - lost}


def pit_record(t):
    # The east gallery uses row 8, with lamp and rail at x11 and drill at x12.
    first = t.s["_world_terrain_cells"] + 8 * 20 + 11
    rail, drill = t.m[first:first + 2]
    assert rail & 0x38 == 0x28 and drill & 0xC7 == 0x81, (rail, drill)
    return {"seed": t.state(intro.SEED), "orders": t.state(intro.ORDERS),
            "east_gallery": [rail, drill]}


def develop(t):
    t.nav("WORKS")
    t.act("WITHDRAW")
    t.back("MINE")
    pits = []
    for i in range(E["PITS"]):
        if i:
            t.travel(i)
            t.commission(i)
        t.shifts(earn=23)
        t.nav("WORKS")
        funds = t.r("cash")
        t.act("LOCAL_BUILD", i)
        assert t.r("cash") == funds - 23 and t.r("active") == i
        pits.append(pit_record(t))
        t.back("MINE")
        if i == 1:
            t.key("b", "field")
            t.tap("start", duration=38)
            t.tap("down")
            t.capture("pause-second-pit")
            t.key("a", "GUIDE")
            assert t.r("seed") == 0 and t.state(intro.SEED) != t.r("seed")
            assert "0000" in " ".join(t.lines()), t.dump()
            t.capture("journal-second-pit")
            t.back("MINE")
            assert t.r("active") == i and pit_record(t) == pits[i]
    for site in (E["RELAY"], E["DEPOT_YARD"]):
        t.travel(site)
        t.commission(site)
    t.travel(E["CITY"])
    for ward in range(E["WARDS"]):
        t.district(ward)
        t.commission(ward + E["DISTRICT"])
    t.desk()
    t.nav("TITLES")
    assert all(t.lease(i, "owned") for i in range(E["TITLES"]))
    t.capture("all-nine")
    return pits


def standing_order(t):
    glassworks = E["DISTRICT"]
    t.recruit(0, glassworks)
    t.obtain(E["CINDER"])
    t.obtain(E["SALT"])
    t.shifts(earn=36)
    t.district(0)
    if t.lease(glassworks, "timer") <= 1:
        t.shifts(1)
    t.fix(glassworks)
    t.nav("MILL", 0)
    t.act("AUTOMATE", 0)
    assert t.lease(glassworks, "officer", "known") == 1
    before = t.r("inventory", E["GLASS"])
    costs = t.lease(glassworks, "spent")
    t.capture("standing-order")
    t.shifts(1)
    t.capture("local-glass")
    assert t.r("inventory", E["GLASS"]) == before + 1 and t.r("crafted") == 1, t.dump()
    t.act("AUTOMATE", 0)
    t.back("WARD")
    t.nav("UPKEEP", glassworks)
    t.nav("REPORT", glassworks)
    t.capture("local-cost")
    assert t.lease(glassworks, "stock", "known") == t.lease(glassworks, "spent") == costs + 1
    assert not t.lease(glassworks, "due")


def await_field_event(t, page):
    t.key("b", "field")
    t.wait(t.settled, 4500)
    t.advance(4)
    t.check(page)
    assert not t.r("looking")


def expansion(t):
    """Buy every title and trigger awakening from the field before election."""
    t.launch(seed=0)
    pits = develop(t)
    standing_order(t)
    for ward in range(E["WARDS"]):
        t.district(ward)
        t.nav("NOTEBOOK", ward)
        t.shifts(earn=26)
        t.act("LEND", ward)
    t.shifts(4)
    assert t.r("leverage") == 4
    t.recruit(1, E["CITY_COUNCIL"])
    t.desk()
    t.nav("SHIFT")
    # Build up tremors before obtaining a second vote.
    for _ in range(40):
        if t.r("agitation") >= 86:
            break
        t.act("WORK")
    for ward in range(E["WARDS"]):
        t.district(ward)
        t.fix(ward + E["DISTRICT"])
        t.act("MERCY", ward)
        assert t.lease(ward + E["DISTRICT"], "sway", "known") == t.r("votes", ward)
    t.travel(0)
    assert pit_record(t) == pits[0]
    for _ in range(8):
        if t.r("agitation") >= 93:
            break
        t.act("WAIT", 1)
    assert 93 <= t.r("agitation") < 95 and not t.r("crisis")
    await_field_event(t, "WOKE")
    assert t.r("crisis") and t.r("clock") == 28 and not t.r("victory")
    wake = t.r("turn")
    t.capture("field-awakening")
    t.pick("OP_HERE", target="MINE")
    for i in range(1, E["PITS"]):
        t.travel(i)
        assert pit_record(t) == pits[i]
    t.shifts(t.r("clock") - 1)
    t.capture("last-shift")
    assert t.r("clock") == 1
    await_field_event(t, "END")
    assert t.r("ending") == E["DEVOURED"] and t.r("turn") == wake + 28
    t.capture("field-timeout")
    return {"pits_reopened": pits, "titles": E["TITLES"], "glass_made": t.r("crafted"),
            "wake_shift": wake, "timeout_shift": t.r("turn")}


def qualify(folder: Path):
    evidence = {"rom_sha256": hashlib.sha256(ROM.read_bytes()).hexdigest(), "routes": {}}
    for route in (private_repair, nested_trip, slow_post, expansion):
        t = Run(folder / route.__name__)
        try:
            observations = route(t)
        finally:
            record, _ = t.stop()
        record["observations"] = observations
        evidence["routes"][route.__name__] = record
    return evidence


if __name__ == "__main__":
    import json
    print(json.dumps(qualify(BUILD / "regression"), indent=2))
