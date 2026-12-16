#!/usr/bin/env python3
"""Check the meaning of a choice across visits, detours, links and Back."""
from argparse import ArgumentParser
from contextlib import contextmanager
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "acceptance/undertaking-edition/context/places"))
from replay import MapRun, TOWN_MENU, E, EARLY, open_journal
from playtest import TABLE

WORDS = ("Glassworks", "Physic Row", "Engine Hall", "Seal Court")
PRICES = (32, 37, 39, 48)
WARDS = (29, 107, 36, 113)
ACTION = E["OP_REVIEW"]
PLAN = ACTION + E["ACT_PLAN"]


def digest(data):
    return sha256(data).hexdigest()


def clean(value):
    return " ".join(value.replace("[i]", "").replace("\ufffd", "").split())


def buttons(g):
    return tuple((op, ref, clean(g.lines()[g.u("row", i)])) for i, (op, ref) in enumerate(g.options()))


def place(g):
    """A title can stay the same while its control, tab, page or subject changes."""
    return (g.page, *(g.u(field) for field in ("ref", "tab", "leaf", "cursor")), buttons(g))


def state(g):
    return g.economy(), g.read("Hours", g.s["_realm"] + TABLE["Realm"]["hours"][0], "quarter")


def select(g, name, ref, label=None):
    op = E[name] if isinstance(name, str) else name
    choices = buttons(g)
    found = [i for i, (c, a, _) in enumerate(choices) if (op, ref) == (c, a)]
    assert len(found) == 1, (name, ref, choices, g.dump())
    index = found[0]
    assert label is None or label == choices[index][2], (label, choices, g.dump())
    # No search across tabs. The player should already see the appropriate choice here.
    g.highlight(op, ref)
    assert g.u("cursor") == index and buttons(g) == choices, g.dump()
    return place(g)


def same(g, before):
    assert place(g) == before, (before, place(g), g.dump())


def ward(g, n):
    """A distant lease opens its door, not a generic Saint Orra journey."""
    opening = state(g)
    g.desk()
    g.nav("TITLES")
    g.tab(1)
    assert tuple(g.address(i) for i in range(4)) == WARDS
    assert tuple(ref for op, ref, _ in buttons(g) if op == E["PG_CLAUSE"]) == WARDS, g.dump()
    price = f"${PRICES[n]}"
    start = select(g, "PG_CLAUSE", WARDS[n], f"{WORDS[n]} Lease {price}")
    g.capture("selected-lease")
    g.key("a", TOWN_MENU)
    assert g.u("ref") == WARDS[n] and g.find("PG_WARD") is None, g.dump()
    outside = select(g, "OP_TOWN", 0, "Review journey to Orra")
    g.key("a", "RIDE")
    journey = place(g)
    assert any("No fare" in line for line in g.lines()), g.dump()
    g.tab(1)
    assert g.find("OP_ACCEPT") is None
    g.tab(0)
    same(g, journey)
    g.back(TOWN_MENU)
    same(g, outside)
    g.back("TITLES")
    same(g, start)
    assert state(g) == opening, g.dump()
    g.key("a", TOWN_MENU)
    g.pick("OP_TOWN", 0, "RIDE")
    assert buttons(g)[g.u("cursor")][2] == "Set out", g.dump()
    g.key("a", "TOWN")
    assert (g.u("city"), g.r("turn"), g.r("where"), g.u("depth")) == (WARDS[n], 5, E["CITY"], 0), g.dump()
    assert g.r("cash") == 31, g.dump()
    g.capture("correct-door")
    g.key("a", TOWN_MENU)
    local = select(g, "PG_WARD", n, "Visit workshop")
    g.key("a", "WARD")
    assert g.u("ref") == n, g.dump()
    assert any(label == f"Take the lease {price}" for _, _, label in buttons(g)), g.dump()
    g.capture("same-price")
    g.back(TOWN_MENU)
    same(g, local)
    g.back("TOWN")
    assert g.u("city") == WARDS[n]
    return dict(lease=WORDS[n], price=PRICES[n], door=WARDS[n], arrival=5,
                unsigned_return=True, same_price=True, physical_visit=True)


def house(g):
    opening = state(g)
    g.desk()
    g.nav("CABINET")
    g.nav("SHEET", E["SHEET_HOUSE"])
    g.tab(2)
    risks = [ref for op, ref, _ in buttons(g) if op == E["PG_RISK"]]
    assert risks == [0], (risks, g.dump())
    g.pick("OP_READ", 0, "SHEET")
    rows = [clean(line) for line in g.lines() if line]
    expected = {"Darkness Rare": "Nine Bells 2 in 64", "Wilds Rare": "Nine Bells 4 in 64",
                "Politics Unheard of": "No holding at risk", "Crime Rare": "Nine Bells 4 in 64"}
    for risk, local in expected.items():
        assert risk in rows and rows[rows.index(risk) + 1] == local, (risk, rows)
    g.capture("four-causes")
    g.back("SHEET")
    caller = select(g, "PG_RISK", 0, "Nine Bells risks")
    g.capture("one-choice")
    g.key("a", "RISK")
    assert g.u("ref") == 0
    g.back("SHEET")
    same(g, caller)
    assert opening == state(g)
    return dict(causes=expected, destinations=risks, same_caller=True)


def officer(g):
    opening = state(g)
    g.desk()
    g.tab(1)
    g.nav("OFFICERS", 0)
    g.nav("OFFICER", 0)
    parent = select(g, "PG_SHEET", 0)
    g.key("a", "SHEET")
    g.tab(3)
    assert g.find("PG_OFFICER", 0) is None and g.u("ref") == 0, g.dump()
    g.capture("officer-actions")
    orders = place(g)
    g.desk()
    g.back("SHEET")
    same(g, orders)
    g.back("OFFICER")
    same(g, parent)
    g.capture("same-officer")
    assert opening == state(g)
    return dict(appointment=0, core_return=True, caller_restored=True, parent_link=False)


def orders(g):
    opening = state(g)
    g.desk()
    g.tab(2)
    g.nav("PLANS", 0)
    first = select(g, "PG_ORDERS", 0, "Read work order")
    g.key("a", "ORDERS")
    assert g.find("PG_PLANS", 0) is None, g.dump()
    g.back("PLANS")
    same(g, first)
    g.tab(1)
    bid = select(g, "PG_SUPPLY", 128)
    g.key("a", "SUPPLY")
    assert (g.u("ref"), g.u("tab")) == (0, 1), g.dump()
    g.capture("coal-bid-tab")
    g.back("PLANS")
    same(g, bid)
    g.back("DESK")
    g.tab(0)
    g.nav("TITLES")
    g.nav("REPORT", 0)
    g.tab(1)
    select(g, "PG_RISK", 0, "Forecast and patrols")
    g.nav("ORDERS", 0)
    second = select(g, "PG_PLANS", 0, "Plans and budget")
    g.key("a", "PLANS")
    assert g.find("PG_ORDERS", 0) is None, g.dump()
    g.capture("plans-from-orders")
    g.back("ORDERS")
    same(g, second)
    assert opening == state(g)
    return dict(both_entry_points=True, same_mine=True, bid_tab=True, unchanged=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Enable assertions to run the route checks")
    rom, out = args.rom.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    report = dict(rom_sha256=digest(rom.read_bytes()), symbols_sha256=digest(rom.with_suffix(".noi").read_bytes()),
                  pyboy=version("pyboy"), passed=False, runs={}, failures=[])

    @contextmanager
    def session(name):
        run = report["runs"][name] = dict(journal=str(EARLY.relative_to(ROOT)), journal_sha256=digest(EARLY.read_bytes()))
        g = MapRun(out/name, EARLY.read_bytes(), trace=False, rom=rom)
        try:
            open_journal(g)
            yield g, run
            print("PASS", name, flush=True)
        except (AssertionError, ValueError) as err:
            g.p.screen.image.save(out/name/"failure.png")
            report["failures"].append(dict(route=name, error=str(err), screen=g.dump()))
            print("FAIL", name, err, flush=True)
        finally:
            run.update(inputs=g.buttons, captures=g.captures)
            g.p.stop(save=False)

    for i in range(4):
        with session(f"lease-{i}") as (game, evidence):
            evidence["outcome"] = ward(game, i)
    for name, check in (("house-risk", house), ("officer", officer), ("order-books", orders)):
        with session(name) as (game, evidence):
            evidence["outcome"] = check(game)
    report.update(passed=not report["failures"])
    (out/"report.json").write_text(json.dumps(report, indent=2)+"\n")
    return int(not report["passed"])


if __name__ == "__main__":
    raise SystemExit(main())
