#!/usr/bin/env python3
"""Check both Vesna Baths settlements using controller input on the linked ROM."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
import re
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
ACCEPTANCE = REPO / "acceptance"
sys.path.insert(0, str(ACCEPTANCE / "undertaking-shift-clock/playtest/first-shift"))
from driver import E, Game, TABLE
from playtest import ATLAS

BATHS = ATLAS.index((7, 6))
STARTER = ACCEPTANCE / "undertaking-first-shift/lessons/checkpoints/a-spare-hand.sav"
CASES = {
    "public": ("File", (41, 5, 0, 1, True, False)),
    "private": ("Buy her eye wash", (27, 3, 1, 0, True, True)),
    "control": ("Run the works", (32, 3, 0, 0, False, False)),
}


def state(game):
    return (
        game.r("turn"),
        game.read("Hours", game.hours_base, "quarter"),
        game.r("cash"),
        game.r("inventory", E["ICHOR"]),
        game.r("inventory", E["TONIC"]),
        game.r("insight"),
        bool(game.r("found", BATHS >> 3) & (1 << (BATHS & 7))),
        bool(game.r("bargain", BATHS >> 3) & (1 << (BATHS & 7))),
    )


def unchanged(game):
    fields = ("act_cost", "act_value", "act_good", "agitation", "clock", "debt",
              "heat", "leverage", "notices")
    return (*state(game), *(game.r(field) for field in fields))


def assert_terms(game, branch):
    rows = " ".join(game.lines()).casefold()
    terms = (r"fee to house +\$9", r"samples +2 +[^a-z]*ichor +1 note") if branch == "public" else (
        r"\$5 for 1 +[^a-z]*tonic", r"no bonus for the full inquiry"
    )
    for term in (*terms, r"1 shift", r"\bsign\b"):
        assert re.search(term, rows), (term, game.dump())


def assert_delivery(game):
    pit = E["HOME_PIT"]
    fields = {"tick": 3, "cargo": 1, "gross": 10, "cost": 5}
    actual = {field: game.lease(pit, field, "known") for field in fields}
    assert actual == fields, (actual, game.dump())


def publish(game, branch, prefix, require_quote, held):
    events = defaultdict(list)
    captures = {"site": prefix["frames"].get("vesna/public-site", 939)}
    if branch == "public":
        captures["map-selected"] = prefix["frames"]["vesna/public-map-selected"]
    for frame, button in prefix["pad"]:
        if frame < captures["site"]:
            events[frame].append(button)
    marks = {frame: name for name, frame in captures.items()}
    for frame in sorted(events.keys() | marks.keys()):
        game.advance(frame - game.p.frame_count)
        if frame in marks:
            game.mark(marks[frame])
        for button in events[frame]:
            game.press(button)

    baseline = state(game)
    assert game.page == "WILD" and game.r("home") == BATHS, game.dump()
    assert baseline == (3, 0, 27, 2, 0, 0, False, False), (baseline, game.dump())
    before_quote = unchanged(game)
    offer, ending = CASES[branch]
    if branch == "control":
        game.choose(offer, "SHIFT")
        game.choose("Run one shift", "SHIFT")
        game.mark("control")
        assert state(game) == (4, 0, *ending), game.dump()
        assert_delivery(game)
        return {"cancellable": False, "before": baseline, "after": state(game)}

    held_input = None
    if held:
        game.choose(offer, press=False)
        held_input = {"frame": game.p.frame_count, "button": "a", "hold_frames": 90}
        game.p.button("a", delay=90)
        game.advance(96)
        game.check("CONFIRM")
    else:
        game.choose(offer)

    cancellable = game.page == "CONFIRM"
    if require_quote:
        assert cancellable, game.dump()
    if cancellable:
        assert_terms(game, branch)
        assert unchanged(game) == before_quote, game.dump()
        game.mark("cancelled-quote")
        game.key("b", "WILD")
        assert unchanged(game) == before_quote, game.dump()
        game.mark("cancelled")
        game.choose(offer, "CONFIRM")
        assert unchanged(game) == before_quote, game.dump()
        game.mark("quote")
        game.choose("Sign", "NEWS")
    game.check("NEWS")
    assert state(game) == (4, 0, *ending), game.dump()
    assert_delivery(game)
    game.mark("receipt")
    for stop in ("Bellows", "Orchard"):
        assert any(stop in line for line in game.lines()), game.dump()
    game.choose("Continue", "WILD")
    assert not any(line.startswith(offer) for line in game.labels()), game.dump()
    game.choose("Regional map", "WORLD")
    assert any(("Filed" if branch == "public" else "Private") in line
               for line in game.lines()), game.dump()
    return {"cancellable": cancellable, "before": baseline, "after": state(game),
            "held_input": held_input}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--controller", type=Path, default=HERE / "controller.json")
    parser.add_argument("--legacy", action="store_true", help="Allow a pre-review cartridge")
    parser.add_argument("--held", action="store_true", help="Hold the first A for 90 frames")

    args = parser.parse_args()

    controller = json.loads(args.controller.read_text())
    initial = STARTER.read_bytes()
    report = {
        "rom_sha256": sha256(args.rom.read_bytes()).hexdigest(),
        "symbols_sha256": sha256(args.rom.with_suffix(".noi").read_bytes()).hexdigest(),
        "starter_sha256": sha256(initial).hexdigest(),
        "branches": {},
    }
    for branch in CASES:
        starter_route = "private" if branch == "control" else branch
        prefix = controller["routes"][f"vesna-{starter_route}"]
        game = Game(args.out / branch, args.rom, initial)
        try:
            result = publish(game, branch, prefix, not args.legacy, args.held)
            trace, battery = game.stop()
        except BaseException:
            game.p.screen.image.save(game.out / "failure.png")
            game.p.stop(save=False)
            raise
        assert initial == battery, "This excursion signs no journal."
        report["branches"][branch] = {
            **result,
            "pad": trace["pad"],
            "hold_frames": trace["hold_frames"],
            "captures": game.checkpoints,
        }
        print(f"PASS {branch}: {result}")
    (args.out / "trace.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
