#!/usr/bin/env python3
"""Verify the final receipt and the independent summit routes on the Hours ROM."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "settlement"))
from replay import (
    BUY, E, ROM, SAVES, UNION, approach_last_shift, audience_review, bank_delta,
    entries, issue_note, last_lot, lot_review, lot_sign, observe, prepare, replay, words,
)
from playtest import journal_records


def locked(run, dismiss):
    settled = observe(run)
    assert not run.u("choices") and not run.u("depth"), run.dump()
    for button in ("start", "select", "up", "down", "left", "right"):
        run.key(button, "NEWS")
        assert observe(run) == settled
    run.key(dismiss, "END")
    assert not run.u("depth") and not run.u("mark")
    run.key("start", "END")
    run.key("select", "END")
    run.key("b", "END")
    assert observe(run) == settled
    run.nav("SCORE")
    run.back("END")
    assert observe(run) == settled
    return settled


def audience(run, dismiss):
    approach_last_shift(run)
    audience_review(run)
    before = observe(run)
    assert "The last shift will end." in words(run)
    run.capture("quarter-unsigned")
    run.back("FACTION")
    assert observe(run) == before
    run.pick(E["OP_REVIEW"] + E["ACT_FAVOUR"], UNION, "CONFIRM")
    run.pick("OP_ACCEPT", target="NEWS")
    receipt = words(run)
    for phrase in ("THE LAST SIGNATURE", "Paid $8", "Standing gained 14",
                   "Before order $444", "At signature $436", "At last bell $440"):
        assert phrase in receipt, run.dump()
    run.capture("quarter-signed")
    final = locked(run, dismiss)
    assert final["turn"] == 70 and not final["quarter"] and final["ending"] == E["DEVOURED"]
    assert final["expenses"] == before["expenses"] + 8 and final["receipts"] == before["receipts"] + 4
    assert entries(run, E["EV_DARK"], run.r("sleeper")) == [(70, 0)]
    return dict(before=before, final=final, receipt=receipt, dismiss=dismiss)


def whole_shift(run):
    approach_last_shift(run)
    run.district(8)
    before = observe(run)
    review = E["OP_REVIEW"] + E["ACT_TRADE"]
    run.pick(review, 0, "CONFIRM")
    assert "Last shift!" in words(run)
    run.capture("whole-unsigned")
    run.back("CLUB")
    assert observe(run) == before
    run.pick(review, 0, "CONFIRM")
    run.pick("OP_ACCEPT", target="NEWS")
    receipt = words(run)
    for phrase in ("Bonded goods sold", "Received $34", "Before order $444",
                   "At signature $478", "At last bell $482"):
        assert phrase in receipt, run.dump()
    run.capture("whole-signed")
    final = locked(run, "b")
    assert final["turn"] == 70 and final["quarter"] == 3 and final["ending"] == E["DEVOURED"]
    assert final["cash"] == before["cash"] + 34 + 4
    bank_delta(before, final)
    return dict(before=before, final=final, receipt=receipt)


def ran_out(run):
    approach_last_shift(run)
    before = observe(run)
    run.desk()
    run.nav("SHIFT")
    run.pick(E["OP_ACTION"] + E["ACT_WAIT"], 1, "END")
    after = observe(run)
    assert after["turn"] == before["turn"] + 1 and after["quarter"] == before["quarter"]
    assert after["ending"] == E["DEVOURED"]
    return dict(before=before, final=after)


def summit(run, outcome):
    run.resume(42)
    path = E["SEALED"] if outcome == E["DEVOURED"] else outcome
    if path == E["USURPED"]:
        run.district(4)
        tonic = E["TONIC"]
        run.nav("GOOD", tonic)
        lot_sign(run, lot_review(run, BUY, tonic, 2), 2, BUY, tonic)
        run.back("GOOD")
    run.district(5)
    run.pick(E["OP_REVIEW"] + E["ACT_STAND"], 0, "CONFIRM")
    run.pick("OP_ACCEPT", target="WOKE")
    if path == E["USURPED"]:
        run.travel(E["CHAPEL"])
        run.nav("OATH")
        run.act("PACT", (run.r("sleeper") + 1) % 3)
    run.travel(E["PEAK"])
    run.act("RITE", path)
    assert run.page == "CLASH"
    choice = 2 if outcome == E["DEVOURED"] else 0
    for _ in range(3):
        run.pick(E["OP_ACTION"] + E["ACT_ADVANCE"], choice)
        assert run.page in ("CLASH", "END"), run.dump()
        if run.page == "END":
            break
    assert run.page == "END" and run.r("ending") == outcome, run.dump()
    run.capture("ending")
    return dict(ending=outcome, turn=run.r("turn"), route=run.r("route"))


def note(run):
    prepare(run)
    result = issue_note(run)
    assert "Collect in 3 shifts." in result["receipt"], result
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    args = parser.parse_args()
    runs = {
        "quarter-a": ("election", lambda run: audience(run, "a")),
        "quarter-b": ("election", lambda run: audience(run, "b")),
        "whole": ("election", whole_shift),
        "wait": ("election", ran_out),
        "market": ("election", last_lot),
        "note": ("lamps", note),
    }
    for ending in ("sealed", "usurped", "ascended", "devoured"):
        outcome = E[ending.upper()]
        runs["summit-" + ending] = ("election", lambda run, value=outcome: summit(run, value))
    results = {}
    for name, (slug, journey) in runs.items():
        result = replay(args.output / name, args.rom, slug, journey)
        assert result["trace"]["journal_records"] == journal_records((SAVES / f"{slug}.sav").read_bytes())
        results[name] = result
        print(f"PASS {name}", flush=True)
    assert results["quarter-a"]["results"]["final"] == results["quarter-b"]["results"]["final"]
    (args.output / "trace.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
