#!/usr/bin/env python3
"""Read and buy House patents through the cartridge pad."""
import argparse
import json
import os
import sys
from pathlib import Path

MINE = Path(__file__).resolve().parents[3] / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

from playtest import E, ROM, SIZE, TABLE, Run, digest


def house(run, name, index=0):
    base = run.s["_realm"] + TABLE["Realm"]["hours"][0]
    return run.read("Hours", base, name, index)


def research(run):
    return [house(run, "science", tech) for tech in range(E["HX_TOTAL"])]


def ledger(run):
    base = run.s["_realm"]
    return bytes(run.m[2, base + i] for i in range(SIZE["Realm"]))


def position(run):
    return tuple(run.u(key) for key in ("page", "ref", "tab", "leaf", "cursor"))


def branches(run):
    assert run.u("tabs") == 6
    opening = ledger(run)
    visited = []
    for branch in range(6):
        run.tab(branch)
        choices = [ref for op, ref in run.options() if op == E["PG_TECHNIQUE"]]
        assert choices == list(range(4 * branch, 4 * branch + 4))
        for tech in choices:
            run.highlight("PG_TECHNIQUE", tech)
            selection = position(run)
            run.key("a", "TECHNIQUE")
            assert run.u("ref") == tech
            rows = run.lines()
            assert rows[4] == "Held 0" and rows[8] == "Next I"
            assert rows[5] != rows[9] or rows[6] != rows[10]
            assert rows[12].startswith("Price $")
            assert (E["PG_MANUAL"], 100 + tech) in run.options()
            if tech == E["HX_ARMOUR"]:
                assert rows[11] == "Needs Haulage I"
                assert run.find(E["OP_REVIEW"] + E["ACT_RESEARCH"], tech) is None
                run.highlight("PG_TECHNIQUE", E["HX_HAULAGE"])
                gate = position(run)
                run.capture("armour-foundation")
                run.key("a", "TECHNIQUE")
                assert run.u("ref") == E["HX_HAULAGE"]
                run.pick("PG_MANUAL", 100 + E["HX_HAULAGE"], "MANUAL")
                run.back("TECHNIQUE")
                run.back("TECHNIQUE")
                assert position(run) == gate and run.lines() == rows
                assert ledger(run) == opening
            run.back("SCIENCE")
            assert position(run) == selection
            visited.append(rows[1])
    assert ledger(run) == opening
    return visited


def purchase(run):
    tech = E["HX_HAULAGE"]
    run.tab(0)
    run.highlight("PG_TECHNIQUE", tech)
    selected = position(run)
    run.key("a", "TECHNIQUE")
    before = ledger(run)
    run.highlight("PG_MANUAL", 100 + tech)
    topic = position(run)
    run.key("a", "MANUAL")
    run.capture("haulage-notes")
    run.back("TECHNIQUE")
    assert position(run) == topic and ledger(run) == before
    review = E["OP_REVIEW"] + E["ACT_RESEARCH"]
    run.highlight(review, tech)
    unsigned = position(run)
    run.key("a", "CONFIRM")
    run.capture("haulage-quote")
    assert run.lines()[10] == "House pays $18"
    run.back("TECHNIQUE")
    assert position(run) == unsigned and ledger(run) == before

    cost, cash = 18, run.r("cash")
    quarter, turn = house(run, "quarter"), run.r("turn")
    expenses = run.r("expenses")
    assert quarter < 3, "The case intends to sign within a shift"
    run.key("a", "CONFIRM")
    run.pick("OP_ACCEPT", target="NEWS")
    run.capture("haulage-receipt")
    assert run.r("cash") == cash - cost and run.r("expenses") == expenses + cost
    assert run.r("turn") == turn and house(run, "quarter") == quarter + 1
    assert research(run) == [1] + [0] * (E["HX_TOTAL"] - 1)
    run.back("TECHNIQUE")
    assert run.lines()[4] == "Held I" and run.lines()[8] == "Next II"
    assert run.lines()[12].startswith("Price $27")
    run.back("SCIENCE")
    assert position(run) == selected
    run.nav("TECHNIQUE", E["HX_ARMOUR"])
    assert "Terms available" in run.lines()[12]
    return {"price": cost, "cash_before": cash, "cash_after": run.r("cash"),
            "turn": turn, "quarter_before": quarter, "quarter_after": house(run, "quarter")}


def complete_study(run):
    run.back("SCIENCE")
    paid = []
    for tech, prices in ((E["HX_EXTRACTION"], (24, 33, 46)),
                         (E["HX_HAULAGE"], (27, 40, 57, 78))):
        run.nav("TECHNIQUE", tech)
        for cost in prices:
            assert run.lines()[12].startswith(f"Price ${cost} ")
            if run.r("cash") < cost:
                assert "Short of cash" in run.lines()[12]
                assert run.find(E["OP_REVIEW"] + E["ACT_RESEARCH"], tech) is None
                run.shifts(earn=cost)
            before = research(run)
            run.act("RESEARCH", tech)
            before[tech] += 1
            assert research(run) == before
            paid.append({"study": tech, "price": cost, "rank": before[tech]})
        if tech == E["HX_EXTRACTION"]:
            run.back("SCIENCE")
    assert run.lines()[4] == "Held V" and run.lines()[8] == "Patent complete"
    assert run.lines()[13] == "Fast cart 300% of base"
    assert run.find(E["OP_REVIEW"] + E["ACT_RESEARCH"], E["HX_HAULAGE"]) is None
    run.capture("haulage-complete")
    return paid


def replay(folder, rom):
    run = Run(folder, rom=rom)
    try:
        run.launch()
        run.shifts(earn=28)
        run.desk()
        run.nav("SCIENCE", 0)
        visited = branches(run)
        transaction = purchase(run)
        run.save("patent-journal")
        turn = run.r("turn")
    finally:
        report, battery = run.stop()

    restored = Run(folder / "cold-resume", ram=battery, rom=rom)
    try:
        restored.resume(turn)
        assert research(restored) == [1] + [0] * (E["HX_TOTAL"] - 1)
        restored.desk()
        restored.nav("SCIENCE", 0)
        restored.nav("TECHNIQUE", E["HX_HAULAGE"])
        assert restored.lines()[4] == "Held I"
        restored.capture("haulage-retained")
        capped = complete_study(restored)
    finally:
        resumed, _ = restored.stop()
    report.update(rom_sha256=digest(rom), visited=visited, transaction=transaction,
                  resumed=resumed, capped=capped)
    (folder / "patent-replay.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"PASS {len(visited)} CGB studies, cancel and sign, cold resume, and rank V cap")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    args = parser.parse_args()
    replay(args.folder, args.rom)
