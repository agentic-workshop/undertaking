"""ONO-101. Play the first drum failure from four fresh title screens.

Only ordinary pad presses and elapsed cartridge frames change the game.
Use the same deed so time, travel and a paid upgrade are easy to compare.
"""
import json
from pathlib import Path

from playtest import BUILD, ROM, Run, digest, intro


# SimState byte counters immediately after the 16-bit seed.
DEBT = intro.SEED + 2
POWER, DEMAND, POWERED = DEBT + 1, DEBT + 2, DEBT + 3
CREW = DEBT + 11
SEED = 0x51A7
BREAK_TICK = 32
SNAPPED, INFORMED, WORKING = 2, 3, 4
REPAIR, GROWTH, CLUB, TITHE = range(1, 5)
ADVANCE = {REPAIR: 64, GROWTH: 80, CLUB: 88, TITHE: 80}
DUE = {REPAIR: 76, GROWTH: 88, CLUB: 128, TITHE: 3}


def accounts(t):
    return dict(tick=t.state(intro.CLOCK), cash=t.state(intro.CASH),
                coal=t.state(intro.FUEL), wages=t.state(intro.WAGES),
                orders=t.state(intro.ORDERS), debt=t.m[t.sim + DEBT],
                crew=t.m[t.sim + CREW], power=t.m[t.sim + POWER],
                demand=t.m[t.sim + DEMAND], powered=t.m[t.sim + POWERED],
                extracted=t.state(intro.EXTRACTED), sold=t.state(intro.SOLD),
                hp=t.m[t.sim + intro.LIFT_HP], drum=t.house(intro.DRUM),
                loan=t.house(intro.LOAN), due=t.house(intro.DUE))


def standstill(t, name, frames):
    """A cart trapped below a broken lift used to exhaust operating credit."""
    before = accounts(t)
    for elapsed in range(0, frames, 480):
        t.advance(min(480, frames - elapsed))
        assert accounts(t) == before, (name, elapsed, before, accounts(t))
    t.capture(name)
    return dict(frames=frames, **before)


def stay(t):
    t.tap("down", intro.DEED)
    t.capture("stay")
    t.tap("a", duration=64)

    # Spend every dollar above the reserve on Haulage.
    for button in ("select", "up", "up", "a", "a", "a", "b", "b"):
        t.tap(button, duration=21)
    assert t.state(intro.ORDERS) == 18 and t.state(intro.CASH) == 24
    t.tap("start", duration=34)
    assert t.m[t.ui + 4] == 2
    paused = standstill(t, "pause", 600)
    t.tap("b", duration=24)
    return dict(pause=paused)


def commute(t):
    # Repeated station returns used to defer the mishap indefinitely.
    trips = []
    for n in range(3):
        if n:
            t.tap("b", intro.BOOK)
        t.tap("a", intro.TOWN)
        start = t.state(intro.CLOCK)
        t.wait(lambda: t.state(intro.CLOCK) > start, 60)
        t.tap("a", intro.STATION)
        t.capture(f"station-{n + 1}")
        t.tap("a", duration=68)
        home = t.state(intro.CLOCK)
        assert start < home < BREAK_TICK and t.m[t.sim + intro.LIFT_HP] == 20
        trips.append([start, home])
    t.tap("select", duration=24)
    t.tap("a", duration=95)
    assert t.m[t.s["_mine_zoom_request"]] == 3
    t.tap("left", duration=24)
    return dict(trips=trips)


def opening(t, note):
    t.key("a", "ORIGIN")
    t.pick_seed(SEED)
    t.capture("inez")
    evidence = {}
    local = note in (REPAIR, CLUB)
    if note == REPAIR:
        evidence = stay(t)
    elif note == CLUB:
        evidence = commute(t)
    else:
        if note == TITHE:
            # B from Inez enters the field too. Depart just before failure.
            t.tap("b", duration=64)
            t.wait(lambda: t.state(intro.CLOCK) >= 26, 600)
            t.tap("b", intro.DEED)
        t.tap("a", intro.TOWN)
        t.capture("arrival")

    t.wait(lambda: t.state(intro.CLOCK) >= BREAK_TICK - 1 or
           t.house(intro.CONDITION) >= SNAPPED, 800)
    t.advance(3)
    assert t.house(intro.PAGE) == (intro.FIELD if local else intro.TOWN)
    before = evidence["before"] = accounts(t)
    assert before["tick"] == BREAK_TICK - 1 and before["hp"] == 20 and not before["sold"], before
    assert 0 < before["extracted"] < 6
    t.capture("before-break")
    if local:
        t.wait(lambda: t.house(intro.PAGE) == intro.EARLY and t.m[t.v + intro.READY], 100)
        t.advance(4)
        assert t.m[t.ui:t.ui + 2] == [10, 4]
    else:
        t.wait(lambda: t.house(intro.CONDITION) == SNAPPED, 60)
        assert t.house(intro.LAST_LIFT) == 20 and not t.m[t.sim + intro.LIFT_HP]
        t.advance(5)
        t.capture("still-unreported")
        if note == TITHE:
            t.wait(lambda: t.state(intro.CLOCK) > BREAK_TICK, 60)
            t.tap("a", intro.STATION)
            t.tap("a", intro.EARLY)
        else:
            t.news()

    broke, learned = t.word(t.h + intro.BROKE), t.word(t.h + intro.LEARNED)
    assert broke == BREAK_TICK and t.house(intro.CONDITION) == INFORMED
    lag = t.house(intro.LAG)
    if local:
        assert learned == broke
    elif note == TITHE:
        assert 0 < learned - broke < lag
    else:
        assert learned - broke == lag
    t.capture("incident")
    after = accounts(t)
    assert all(after[key] == 0 for key in ("crew", "power", "demand", "powered")), after
    assert not after["hp"] and not after["sold"] and not after["loan"]
    assert after["cash"] == before["cash"] and not t.r("ready")
    assert after["drum"] == 42 + max(0, after["cash"] - 22) // 2
    assert after["drum"] + 12 > after["cash"]
    evidence.update(broke=broke, learned=learned, rider_ticks=lag, after=after)

    if note == REPAIR:
        t.tap("down", intro.EARLY)
        t.tap("a", duration=68)
        # Same wait as the former lock with $0 cash and $48 of debt.
        evidence["unfunded"] = standstill(t, "unfunded", 29760)
        t.tap("a", duration=25)
        t.tap("a")
        assert t.m[t.ui + 5] == 1 and t.m[t.ui + 7] and accounts(t) == after
        t.capture("credit-refused")
        t.tap("b")
        t.tap("b", intro.BOOK)
        t.capture("still-short")
    t.tap("a", intro.TOWN)
    return evidence


def reopen(t, note):
    if note != TITHE:
        t.tap("up", intro.TOWN)
    if note in (CLUB, TITHE):
        t.tap("left" if t.house(intro.WARD) & 1 else "right", intro.TOWN)
    t.tap("a", (intro.BANK, intro.BANK, intro.CLUB, intro.WELL)[note - 1])
    if note == GROWTH:
        t.tap("down", intro.BANK)
    t.tap("a", intro.OFFER)
    assert t.house(intro.OFFER_ID) == note
    t.capture("offer")
    old = accounts(t)
    t.tap("a", intro.SIGNED)
    signed = accounts(t)
    assert signed["loan"] == note and signed["due"] == DUE[note]
    assert signed["cash"] == old["cash"] + ADVANCE[note] - old["drum"]
    assert signed["orders"] == old["orders"] + old["drum"] and not signed["drum"]
    t.capture("signed")
    t.tap("a", duration=105)
    assert t.m[t.ui:t.ui + 2] == [10, 4] and not t.r("ready")
    delayed = standstill(t, "awaiting-fitting", 3360 if note == REPAIR else 240)
    assert delayed["cash"] == signed["cash"] and not delayed["hp"]
    t.tap("a", duration=30)
    t.tap("a", duration=25)
    assert t.m[t.ui + 5] == 8
    t.capture("fitting")
    t.tap("a", duration=36)
    fixed = accounts(t)
    assert t.house(intro.CONDITION) == WORKING and t.r("ready") and fixed["hp"] == 20
    # Working time resumes after the fitting. The boiler may immediately
    # consume the next sack of coal before the field finishes redrawing.
    running_cost = fixed["coal"] - signed["coal"] + fixed["wages"] - signed["wages"]
    assert fixed["orders"] == signed["orders"] + 12
    assert fixed["cash"] == signed["cash"] - 12 - running_cost and not fixed["debt"]
    assert fixed["due"] == DUE[note] and not fixed["sold"]
    t.key("b", "INTRO")
    t.pick("OP_HERE", target="MINE")
    t.act("WAIT", 1)
    assert t.r("turn") == t.house(intro.SALES) == 1
    assert 0 < t.house(intro.DUE) < DUE[note] and t.word(t.h + intro.BROKE) == BREAK_TICK
    t.nav("WORKS")
    t.nav("NOTE")
    t.capture("first-payment")
    return dict(signed=signed, delayed=delayed, fixed=fixed, due_after_sale=t.house(intro.DUE))


def qualify(folder: Path):
    result = dict(rom_sha256=digest(ROM), seed=f"{SEED:04X}", deadline=BREAK_TICK)
    for name, note in (("stay", REPAIR), ("ride", GROWTH), ("commute", CLUB), ("beat-rider", TITHE)):
        t = Run(folder / name)
        try:
            event = opening(t, note)
            event.update(reopen(t, note))
        finally:
            replay, _ = t.stop()
        result[name] = dict(event, replay=replay)
    return result


if __name__ == "__main__":
    out = BUILD / "playtest" / "mishap"
    proof = qualify(out)
    (out / "mishap.json").write_text(json.dumps(proof, indent=2) + "\n")
    print("PASS first drum failure and four delayed repairs")
