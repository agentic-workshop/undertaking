#!/usr/bin/env python3
"""Exercise decision previews from released v7 journals through the native pad."""

from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
LESSONS = ROOT / "acceptance/undertaking-first-shift/lessons"
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)
sys.path[:0] = [str(ROOT / "mine" / name) for name in ("campaign", "tools/replay")]
from playtest import E, ROM, Run, TABLE, journal_records

WARD = 0
CANVASS = E["OP_REVIEW"] + E["ACT_CANVASS"]
MAKE = E["OP_REVIEW"] + E["ACT_MAKE"]
ADVANCE = E["OP_ACTION"] + E["ACT_ADVANCE"]


def fields(run, *names):
    return tuple(run.r(name) for name in names)


def quarter(run):
    base = run.s["_realm"] + TABLE["Realm"]["hours"][0]
    return run.read("Hours", base, "quarter")


def snapshot(run):
    return fields(run, "turn", "cash", "agitation", "crisis", "clock", "expenses",
                  "receipts"), tuple(run.r("votes", w) for w in range(4)), quarter(run)


def text(run, *terms):
    lines = [line.replace("\ufffd", "") for line in run.lines()]
    for term in terms:
        assert any(term in line for line in lines), (term, run.dump())


def canvass(run):
    run.resume(49)
    run.district(WARD)
    run.highlight(CANVASS, WARD)
    selected = (run.u("cursor"), run.u("ref"), run.u("depth"))
    original = snapshot(run)
    assert original[0][:5] == (49, 125, 94, 0, 0) and original[1][WARD] == 2
    run.key("a", "CONFIRM")
    assert snapshot(run) == original
    text(run, "House pays  $14", "$111 left", "Support  2/5 to 3/5",
         "The bell can change support.", "Tremors  94", "Threshold 95",
         "Sleeper may wake at the bell.", "1 shift", "B Cancel")
    run.capture("canvass-quote")
    run.key("b", "WARD")
    assert (run.u("cursor"), run.u("ref"), run.u("depth")) == selected
    cancelled = snapshot(run)
    assert cancelled == original
    run.key("a", "CONFIRM")
    run.pick("OP_ACCEPT", target="WOKE")
    after = snapshot(run)
    assert after[0][:5] == (50, 120, 95, 1, 28) and after[1][WARD] == 3
    assert after[-1] == original[-1] and run.r("act_cost") == 14
    run.capture("canvass-wake")
    return dict(before=original, after_cancel=cancelled, after_sign=after)


def begin_trial(run):
    run.highlight(E["OP_ACTION"] + E["ACT_RITE"], E["SEALED"])
    run.buttons.append((run.p.frame_count, "a"))
    run.p.button("a", delay=4)
    run.advance(60)
    if not run.settled():
        text(run, "Keep your resolve")
        run.key("a", "CLASH")
    else:
        run.check("CLASH")


def trial(run):
    run.resume(32)
    begin_trial(run)
    results = []
    for trial_index in range(3):
        before = fields(run, "turn", "clock", "strength", "round")
        assert before[-1] == trial_index
        run.highlight(ADVANCE, 0)
        loss = int(re.search(r"Lose (\d+)", run.lines()[13])[1])
        after_resolve = before[2] - loss
        assert after_resolve > 0
        text(run, "Trial " + str(trial_index + 1) + "/3", "A Commit",
             f"Resolve to {after_resolve}", "No shift" if trial_index == 2 else "1 shift")
        if trial_index == 0:
            assert loss == 0 and "-0" not in run.lines()[13]
            run.highlight(ADVANCE, 2)
            assert fields(run, "turn", "clock", "strength", "round") == before
            assert "A Commit" in run.lines()[17]
            run.capture("trial-1-defy")
            run.highlight(ADVANCE, 0)
        run.capture(f"trial-{trial_index+1}-tribute")
        run.key("a", "END" if trial_index == 2 else "CLASH")
        ticks = trial_index < 2
        assert fields(run, "turn", "clock", "strength", "round") == (
            before[0] + ticks, before[1] - ticks, after_resolve, trial_index + 1
        )
        results.append(dict(trial=trial_index + 1, loss=loss, resolve=after_resolve,
                            time=ticks, clock=run.r("clock")))
    assert run.r("ending") == E["SEALED"]
    return results


def deadline(run):
    run.resume(32)
    run.desk()
    run.nav("SHIFT")
    while run.r("clock") > 1:
        run.act("WAIT", 3 if run.r("clock") >= 4 else 1)
    run.here()
    begin_trial(run)
    text(run, "1 left", "A Commit   Deadline expires")
    run.capture("trial-at-deadline")
    run.key("a", "END")
    assert run.r("strength") > 0 and run.r("clock") == 0 and run.r("ending") == E["DEVOURED"]
    return dict(clock=run.r("clock"), resolve=run.r("strength"), ending="DEVOURED")


def patrol(run):
    run.resume(16)
    site = E["RED_PIT"]
    run.nav("WORKS", site)
    run.act("DEPOSIT", site)
    run.here()
    for _ in range(16):
        run.act("WAIT", 1)
    assert run.r("turn") == 32 and not run.lease(site, "patrol")
    run.here()
    run.nav("UPKEEP", site)
    run.tab(1)
    run.nav("RISK", site)
    text(run, "Quiet 52 in 64")
    run.capture("patrol-forecast")
    run.tab(1)
    run.pick(E["OP_REVIEW"] + E["ACT_GUARD"], site, "CONFIRM")
    assert re.search(r"Quiet\s+52 to 62 in 64", run.lines()[11]), run.dump()
    run.capture("patrol-quote")
    run.back("RISK")
    assert not run.lease(site, "patrol") and run.r("turn") == 32
    run.nav("POST", site)
    run.pick(E["OP_REVIEW"] + E["ACT_ASSIGN"], site << 4, "CONFIRM")
    assert re.search(r"Quiet\s+52 to 34 in 64", run.lines()[13]), run.dump()
    text(run, "Repair authority   0")
    run.capture("recall-quote")
    run.back("POST")
    assert run.lease(site, "officer") and run.r("turn") == 32
    return dict(quiet=52, patrol_quote=62, recall_quote=34)


def remote(run):
    run.resume(16)
    site = E["RED_PIT"]
    run.travel(E["CITY"])
    run.desk()
    run.nav("SHEET", E["SHEET_SITE"] + site)
    run.tab(2)
    run.nav("RISK", site)
    text(run, "Remote patrol use can vary.")
    assert run.lease(site, "patrol") == 2
    assert not any("Patrols left" in line or "Quiet " in line for line in run.lines())
    run.capture("remote-forecast")
    return dict(where="Saint Orra", site="Red Abbey", shift=run.r("turn"), uncertainty_shown=True)


def mill(run):
    run.resume(20)
    run.district(4)
    salt, glass = E["SALT"], E["GLASS"]
    run.nav("GOOD", salt)
    run.pick(E["OP_ACTION"] + E["ACT_BUY_GOOD"], salt, "GOOD")
    run.key("right", "GOOD")
    run.key("a", "GOOD")
    assert run.r("inventory", salt) == 2
    run.key("b", "GOOD")
    held = run.r("inventory", glass)
    run.district(WARD)
    run.nav("MILL", WARD)
    run.highlight(MAKE, WARD)
    selected = run.u("cursor")
    run.key("a", "CONFIRM")
    run.pick("OP_ACCEPT", target="MILL")
    assert run.u("cursor") == selected and run.r("inventory", glass) == held+1
    text(run, "Made 1 Glass", "Make another batch", "Yield 1", "$4")
    run.capture("mill-make-another")
    run.key("a", "CONFIRM")
    run.pick("OP_ACCEPT", target="MILL")
    assert run.r("inventory", glass) == held+2 and not run.r("inventory", salt)
    return dict(held=held, final=held+2, shift=run.r("turn"), quarter=quarter(run))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("routes", nargs="*",
                        choices=("canvass", "trial", "deadline", "patrol", "remote", "mill"))
    args = parser.parse_args()
    fixtures = {
        "canvass": ("checkpoints/one-more-vote.sav", canvass),
        "trial": ("verdicts/checkpoints/coin-mount-orra-shift-32.sav", trial),
        "deadline": ("verdicts/checkpoints/coin-mount-orra-shift-32.sav", deadline),
        "patrol": ("checkpoints/two-quiet-watches.sav", patrol),
        "remote": ("checkpoints/two-quiet-watches.sav", remote),
        "mill": ("checkpoints/glass-for-white-stair.sav", mill),
    }
    results = dict(rom_sha256=sha256(args.rom.read_bytes()).hexdigest(), routes={})
    for name in args.routes or fixtures:
        source, journey = fixtures[name]
        ram = (LESSONS / source).read_bytes()
        run = Run(args.output / name, ram, rom=args.rom)
        try:
            result = journey(run)
        except BaseException:
            run.p.stop(save=False)
            raise
        trace, battery = run.stop()
        assert journal_records(ram) == journal_records(battery)
        results["routes"][name] = dict(result=result, trace=trace)
        print(f"PASS {name}")
    (args.output / "verify.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
