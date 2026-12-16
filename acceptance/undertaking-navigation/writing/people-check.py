#!/usr/bin/env python3
"""Check appointment and patrol routes with the native controller."""
import argparse
import importlib.util
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CHECKPOINT = ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints/a-spare-hand.sav"


def driver(mine):
    os.environ["UNDERTAKING_HOURS"] = "1"
    spec = importlib.util.spec_from_file_location("undertaking_controller", mine / "campaign/playtest.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def balance(game):
    address = game.s["_realm"] + game.layout["Realm"]["hours"][0]
    return dict(
        cash=game.r("cash"),
        shift=game.r("turn"),
        quarters=game.read("Hours", address, "quarter"),
        steward=game.lease(0, "officer"),
        patrol_checks=game.lease(0, "patrol"),
    )


def contains(game, words):
    assert any(words in line for line in game.lines()), (words, game.dump())


def selected(game):
    return game.options()[game.u("cursor")]


def review(game, action, arg):
    opcode = game.enums["OP_REVIEW"] + game.enums["ACT_" + action]
    game.pick(opcode, arg, "CONFIRM")
    assert game.u("code") == game.enums["ACT_" + action]
    return opcode, arg


def open_service(game):
    game.highlight("PG_UPKEEP", 0)
    for _ in range(2):
        game.buttons.append((game.p.frame_count, "a"))
        game.p.button("a", delay=5)
        game.p.tick(105, True, False)
        if game.settled():
            break
    game.check("UPKEEP")


def staffing(game, practical_topic):
    game.resume(2)
    start = balance(game)
    assert start == dict(cash=27, shift=2, quarters=0, steward=1, patrol_checks=0)

    open_service(game)
    game.nav("POST", 0)
    contains(game, "Current steward Inez Shaw")
    contains(game, "Already serving here")
    assign = game.enums["OP_REVIEW"] + game.enums["ACT_ASSIGN"]
    assert (assign, 1) not in game.options()
    assert balance(game) == start
    game.capture("incumbent")

    game.nav("OFFICERS", 0)
    game.nav("OFFICER", 0)
    game.nav("HOURS_DISPATCH", 0)
    game.nav("MANUAL", 125)  # HI_SKILL_BASE plus HS_LAMP_ROUND
    contains(game, "Lamp Round")
    game.back("HOURS_DISPATCH")
    assert selected(game) == (game.enums["PG_MANUAL"], 125)
    game.back("OFFICER")
    game.back("OFFICERS")
    game.back("POST")

    game.nav("CANDIDATES", 0)
    game.nav("CANDIDATE", 13)
    contains(game, "Ansel Beck")
    contains(game, "Practical")
    game.nav("MANUAL", practical_topic)
    assert game.u("ref") == practical_topic
    game.back("CANDIDATE")
    assert selected(game) == (game.enums["PG_MANUAL"], practical_topic)
    assert balance(game) == start

    hire = review(game, "RECRUIT", 13)
    contains(game, "Used  0/4")
    game.back("CANDIDATE")
    assert selected(game) == hire
    assert balance(game) == start
    review(game, "RECRUIT", 13)
    game.pick("OP_ACCEPT", target="NEWS")
    retained = balance(game)
    assert retained == dict(start, cash=13, quarters=1)

    game.nav("WATCH", 1)
    contains(game, "Ansel Beck")
    contains(game, "Available for a post")
    contains(game, "No lease")
    game.capture("posts-after-hire")
    game.back("NEWS")
    assert selected(game) == (game.enums["PG_WATCH"], 1)
    game.nav("WATCH", 1)

    appoint = review(game, "ASSIGN", 2)
    contains(game, "Current Inez Shaw")
    contains(game, "Appoint Ansel Beck")
    contains(game, "Used  1/4")
    game.capture("appoint-quote")
    game.back("WATCH")
    assert selected(game) == appoint
    assert balance(game) == retained
    game.back("NEWS")
    contains(game, "Ansel Beck")
    game.nav("WATCH", 1)
    review(game, "ASSIGN", 2)
    game.pick("OP_ACCEPT", target="NEWS")
    posted = balance(game)
    assert posted == dict(retained, quarters=2, steward=2)

    return dict(start=start, after_hire=retained, after_appointment=posted,
                candidate_trait_topic=practical_topic, controller=game.buttons,
                captures=game.captures)


def protection(game):
    game.resume(2)
    start = balance(game)
    open_service(game)
    game.tab(1)
    guard = game.enums["OP_REVIEW"] + game.enums["ACT_GUARD"]
    assert game.options().count((guard, 0)) == 1
    contains(game, "Hire patrol $12")
    contains(game, "Patrol checks left 0")
    game.nav("MANUAL", 31)  # HI_PATROL
    contains(game, "Patrol")
    game.back("UPKEEP")
    assert selected(game) == (game.enums["PG_MANUAL"], 31)
    assert balance(game) == start

    action = review(game, "GUARD", 0)
    contains(game, "Patrol for two checks")
    contains(game, "$12")
    contains(game, "Used  0/4")
    game.capture("patrol-quote")
    game.back("UPKEEP")
    assert selected(game) == action
    assert balance(game) == start
    game.capture("patrol-cancelled")
    review(game, "GUARD", 0)
    game.pick("OP_ACCEPT", target="NEWS")
    paid = balance(game)
    assert paid == dict(start, cash=15, quarters=1, patrol_checks=2)

    return dict(start=start, after_purchase=paid, controller=game.buttons, captures=game.captures)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mine", type=Path, default=ROOT / "mine")
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--practical-topic", type=int, required=True)
    args = parser.parse_args()
    module = driver(args.mine.resolve())
    report = {"rom_sha256": module.digest(args.rom)}
    for label, experiment in (("staffing", lambda game: staffing(game, args.practical_topic)),
                              ("protection", protection)):
        game = module.Run(args.out / label, CHECKPOINT.read_bytes(), rom=args.rom.resolve())
        game.enums = module.E
        game.layout = module.TABLE
        try:
            report[label] = experiment(game)
        finally:
            game.p.stop(save=False)
    (args.out / "people-check.json").write_text(json.dumps(report, indent=2) + "\n")
    print(args.out / "people-check.json")


if __name__ == "__main__":
    main()
