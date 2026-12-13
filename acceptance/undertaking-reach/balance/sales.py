#!/usr/bin/env python3
"""Pad-only workload probe for the two raw sidings on deed 51A7."""
import json
import sys
from argparse import ArgumentParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "mine/campaign"))
from playtest import E, ROM, Run, digest

FPS = 4194304 / 70224  # Game Boy LCD refresh


def develop(t):
    t.launch(note=2, seed=0x51a7)
    t.nav("WORKS")
    t.act("WITHDRAW")
    t.shifts(earn=23)
    t.act("LOCAL_BUILD")
    t.travel(E["RED_PIT"])
    t.commission(E["RED_PIT"])
    t.travel(E["CITY"])
    t.district(7)
    t.act("CREDIT", 1)
    for n in (9, 8):  # White Stair, Coal Hospice
        t.desk()
        t.nav("LINES")
        t.pick("OP_PLAN", E["CITY"], "WORLD")
        t.point(t.station(n))
        t.key("a", "LINK")
        t.act("CONNECT", n*(n-1)//2 + E["CITY"])
        t.travel(E["NONE"], hex_id=t.station(n))
        t.act("EXPLORE", t.r("home"))
        if t.find("PG_SERVICE", n) is not None:
            t.nav("SERVICE", n)
        t.act("CHARTER", n)
        t.travel(E["CITY"])
    assert t.r("turn") <= 64
    t.shifts(64 - t.r("turn"))
    t.save()


def books(t):
    t.desk()
    t.nav("BOOK")
    rows = [" ".join(s.split()) for s in t.lines()]
    assert rows[1] == f'Shift 64 House ${t.r("cash")}'
    assert rows[4] == f'Receipts ${t.r("receipts")}'
    assert rows[5] == f'Outlay ${t.r("expenses")}'
    t.capture("ledger")


def state(t):
    totals = {k: t.r(k) for k in ("cash", "receipts", "expenses", "turn", "rng")}
    assert totals["receipts"] == totals["cash"] + totals["expenses"]
    for k in ("inventory", "supply", "price"):
        totals[k] = [t.r(k, i) for i in range(E["GOODS"])]
    return totals


def check(t, before, i, count, buy=False):
    """Reconcile stock, offer, cash and general ledger at a settled frame."""
    t.check("GOOD")
    assert t.u("ref") == i and t.u("cursor") == int(not buy)
    ask = before["price"][i]
    bid = ask - 2 - int(t.r("heat") >= 6)
    expected = {**before, "inventory": before["inventory"][:], "supply": before["supply"][:]}
    sold = -count if buy else count
    expected["inventory"][i] -= sold
    expected["supply"][i] += sold
    expected["cash"] += sold * (ask if buy else bid)
    expected["expenses" if buy else "receipts"] += count * (ask if buy else bid)
    assert state(t) == expected, t.dump()
    rows = [" ".join(s.split()) for s in t.lines()]
    assert rows[6] == f'Shift 64 House ${expected["cash"]}'
    assert rows[8] == f'For sale {expected["supply"][i]} Held {expected["inventory"][i]}'
    assert rows[10:12] == [f"Buy one ${ask}", f"Sell one ${bid}"]


def tap(t, period, down=4):
    # Fixed timing. Do not wait for the game to acknowledge a press.
    press = (t.p.frame_count, "a")
    t.buttons.append(press if down == 4 else (*press, down))
    t.p.button("a", delay=down)
    t.advance(period)


def offer(t, i, buy=False):
    t.nav("GOOD", i)
    if not buy:
        t.key("down", "GOOD")
    before = state(t)
    check(t, before, i, 0, buy)
    return before


def surplus(t, period):
    start, presses = t.p.frame_count, len(t.buttons)
    sales = []
    for i, reserve in enumerate((5, 4, 1)):
        before = offer(t, i)
        t.advance(24)  # read this offer
        t.capture(f"quote-{i}")
        n = before["inventory"][i] - reserve
        for sold in range(1, n + 1):
            tap(t, period)
            check(t, before, i, sold)
        sales.append(n)
        t.back("MARKET")
    elapsed = t.p.frame_count - start
    controls = len(t.buttons) - presses
    t.capture("after-sales")
    books(t)
    return dict(period=period, sold=sales, frames=elapsed, seconds=round(elapsed/FPS, 2),
                controls=controls, sale_frames=sum(sales)*period)


def burst(t, period, down, attempts):
    before = offer(t, 0)
    for _ in range(attempts):
        tap(t, period, down)
    t.advance(36)  # give any buffered sale time to complete
    sold = before["inventory"][0] - t.r("inventory", 0)
    assert 0 <= sold <= attempts
    check(t, before, 0, sold)
    return dict(period=period, down=down, attempted=attempts, sold=sold)


def overshoot(t, buy):
    i = 0 if buy else 2
    before = offer(t, i, buy)
    limit = before["supply" if buy else "inventory"][i]
    for _ in range(limit):
        tap(t, 30)
    check(t, before, i, limit, buy)
    t.capture("empty")
    empty, steps = state(t), []
    for extra in range(1, 7):
        tap(t, 30)
        t.check()
        t.capture(f"extra-{extra}")
        steps.append(dict(extra=extra, page=t.page, ref=t.u("ref"), cursor=t.u("cursor"),
                          turn=t.r("turn"), cash=t.r("cash"), inventory=state(t)["inventory"]))
    changed = empty != state(t)
    if changed:
        print("Warning: repeated A changed game state after running out.")
    return dict(empty=empty, steps=steps, changed=changed)


def run(out, rom):
    t = Run(out / "deed", rom=rom)
    develop(t)
    opening = state(t)
    books(t)
    report, ram = t.stop()
    (out / "deed.sav").write_bytes(ram)
    results = dict(rom=digest(rom), seed="51A7", fps=FPS, opening=opening, tests={})
    traces = {"deed": report}
    trials = [(f"surplus-{p}", surplus, (p,)) for p in (30, 20, 15, 10)]
    trials += [(f"burst-{p}-{d}", burst, (p, d, 20)) for p, d in
               ((10, 4), (10, 9), (6, 3), (5, 2), (4, 2))]
    trials += [("hold", burst, (150, 120, 1)), ("overshoot", overshoot, (False,)),
               ("overbuy", overshoot, (True,))]
    for name, probe, args in trials:
        t = Run(out / name, ram=ram, rom=rom)
        t.resume(64)
        t.district(4)
        assert state(t) == opening
        data = probe(t, *args)
        print(name, data if probe != overshoot else data["steps"], flush=True)
        results["tests"][name] = dict(**data, final=state(t))
        traces[name], _ = t.stop()
    (out / "sales.json").write_text(json.dumps(results, indent=2) + "\n")
    (out / "pad.json").write_text(json.dumps(traces, indent=2) + "\n")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run(args.out, args.rom)
