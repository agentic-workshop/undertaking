#!/usr/bin/env python3
"""Exercise the pause menu's New deed route with cartridge buttons only."""
import json
import sys
from argparse import ArgumentParser
from importlib.metadata import version
from pathlib import Path

CAMPAIGN = Path(__file__).resolve().parents[3] / "mine" / "campaign"
sys.path.insert(0, str(CAMPAIGN))
from tutorial_test import Guided, LESSONS, ROM, digest, intro

SEED = 0x51A7


def check_lessons(t, enabled, expected):
    """Check the visible notes as well as the stored one-shot flags."""
    flags = [int(enabled)] + [0] * (len(t.flags()) - 1)
    for name in expected:
        bit = LESSONS.index(name) - 1
        flags[1 + bit // 8] |= 1 << (bit % 8)
    assert t.seen == expected, (t.seen, expected)
    assert t.flags() == flags, (t.flags(), flags)
    return flags


def restart(t, mode):
    guided = mode.startswith("guided")
    t.key("a", "ORIGIN")
    assert not t.u("intro")
    if mode != "unguided":
        t.key("b", "ORIGIN")
        assert t.u("intro")
    if mode == "stopped":
        t.silence_at = "DRILL"
    t.pick_seed(SEED)
    t.tap("down", intro.DEED)
    t.tap("a", duration=115)
    seen = [] if mode == "unguided" else ["DEED", "DRILL"]
    before = check_lessons(t, guided, seen)
    t.tap("start", duration=48)
    t.tap("down", duration=48)
    t.capture("pause-new-deed")
    t.tap("a", duration=48)
    if mode != "guided-reroll":
        t.tap("select", duration=48)
    t.tap("a", duration=48)
    t.capture("confirm")
    if mode == "guided-same":
        # Cancel the first proposal without losing the previous setup.
        t.tap("b", duration=48)
        t.tap("a", duration=48)
    assert t.flags() == before

    # Only reset the observer's list. The ROM must reset its own bits.
    t.seen.clear()
    t.silence_at = ""
    t.key("a", "deed")
    seed = t.r("seed")
    assert t.state(intro.SEED) == seed and (seed == SEED) == (mode != "guided-reroll")
    assert not t.r("ready") and not t.house(intro.LOAN)
    after = check_lessons(t, guided, ["DEED"] if guided else [])
    t.capture("new-deed")
    if mode == "guided-reroll":
        t.tap("down", intro.DEED)
        t.tap("a", duration=115)
        check_lessons(t, True, ["DEED", "DRILL"])
        t.tap("b", intro.DEED)
    t.tap("a", intro.TOWN)
    expected = ["DEED", "RIDER"] if guided else []
    if mode == "guided-reroll":
        expected.insert(1, "DRILL")
    check_lessons(t, guided, expected)
    t.capture("station-quarter")
    return dict(seed_before=f"{SEED:04X}", seed_after=f"{seed:04X}",
                flags_before=before, flags_after=after)


def sign_journal(t):
    """Follow the rider on the restarted deed and save a real working pit."""
    t.news()
    t.tap("a", intro.TOWN)
    t.tap("up", intro.TOWN)
    t.tap("a", intro.BANK)
    t.tap("a", intro.OFFER)
    t.tap("a", intro.SIGNED)
    t.tap("a", duration=122)
    t.tap("a", duration=25)
    t.tap("a", duration=25)
    t.tap("a", duration=127)
    assert t.r("ready") and t.m[t.sim + intro.LIFT_HP] == 20
    t.key("b", "INTRO")
    t.pick("OP_HERE", target="MINE")
    t.save()
    return check_lessons(t, True, ["DEED", "RIDER", "CREDIT", "NOTE", "FIT", "FREIGHT", "HOUSE"])


def qualify(folder: Path, rom=ROM):
    report = dict(rom_sha256=digest(rom), symbols_sha256=digest(rom.with_suffix(".noi")),
                  source_sha256=digest(Path(__file__)), pyboy=version("pyboy"), cases={})
    cases = report["cases"]
    for mode in ("unguided", "stopped", "guided-reroll", "guided-same"):
        t = Guided(folder / mode, rom=rom)
        case = cases[mode] = restart(t, mode)
        if mode == "guided-same":
            saved = sign_journal(t)
        case.update(notes=t.readings, flags=t.flags())
        case["replay"], ram = t.stop()
        if mode == "guided-same":
            assert case["replay"]["journal_records"]
            battery = ram
        else:
            assert not case["replay"]["journal_records"]

    # A fresh boot must still offer both new-deed choices and load the
    # original signed record, including the restarted deed's read notes.
    t = Guided(folder / "resume", ram=battery, rom=rom)
    t.key("a", "RESUME")
    t.capture("ticket")
    for choice in (1, 0):
        t.pick("OP_LEAVE", choice, "ORIGIN")
        assert t.u("intro") == choice
        t.back("RESUME")
    t.pick("OP_LOAD", target="MINE")
    assert t.r("ready") and t.r("seed") == SEED and t.r("turn") == 0
    assert t.flags() == saved and not t.seen
    t.capture("restored")
    flags = t.flags()
    replay, _ = t.stop()
    assert replay["journal_records"] == cases["guided-same"]["replay"]["journal_records"]
    cases["resume"] = dict(replay=replay, flags=flags, notes=t.readings)
    return report


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="report and screenshots directory")
    parser.add_argument("--rom", type=Path, default=ROM, help="battery ROM with matching .noi")
    args = parser.parse_args()
    output = args.out
    result = qualify(output, args.rom)
    path = output / "restart.json"
    path.write_text(json.dumps(result, indent=2) + "\n")
    sums = [f"{digest(path)}  {path.name}\n"]
    for name, case in result["cases"].items():
        for frame, capture in case["replay"]["captures"].items():
            sums.append(f"{capture['sha256']}  {name}/{frame}.png\n")
    (output / "SHA256SUMS").write_text("".join(sums))
    print(f"PASS {result['rom_sha256'][:12]}: four pause restarts and journal resume, {path}")


if __name__ == "__main__":
    main()
