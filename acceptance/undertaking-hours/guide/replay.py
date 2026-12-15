"""Read the linked Hours cartridge using the pad while its lift is broken."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

PROJECT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT / "mine/campaign"))
from playtest import E, ROM, Run, TABLE, intro


def press(game, button):
    game.buttons.append((game.p.frame_count, button))
    game.p.button(button, delay=4)
    game.advance(48)


def marked(game, label):
    lines = game.lines()
    return next(i for i in range(game.u("choices")) if lines[game.u("row", i)] == label)


def choose(game, label):
    target = marked(game, label)
    while game.u("cursor") != target:
        press(game, "down" if game.u("cursor") < target else "up")
    press(game, "a")


def at(game, title, leaf):
    assert game.u("page") == E["PG_CODEX"] and game.u("ready") and not game.u("invalid")
    assert title in game.lines() and game.u("leaf") == leaf, game.dump()


def first_repair(game):
    game.key("a", "ORIGIN")
    game.pick_seed(0x51a7)
    game.tap("a", intro.TOWN)
    game.news()
    game.tap("a", intro.TOWN)
    game.tap("up", intro.TOWN)
    game.tap("a", intro.BANK)
    game.tap("a", intro.OFFER)
    game.tap("a", intro.SIGNED)
    game.tap("a", duration=68)
    assert game.house(intro.LOAN) == 1
    assert game.m[game.ui:game.ui+2] == [10, 4]
    assert not game.m[game.sim+intro.LIFT_HP]

    frozen = [game.state(field) for field in (intro.CLOCK, intro.CASH, intro.ORDERS)]
    for key in ("start", "down", "down", "a"):
        press(game, key)
    at(game, "Field Codex", 0)
    choose(game, "First shift")
    choose(game, "Broken lift")
    at(game, "Broken lift", 0)
    game.capture("broken-lift")
    press(game, "right")
    at(game, "Broken lift", 0)
    while game.u("cursor")+1 < game.u("choices"):
        press(game, "down")
    press(game, "down")
    at(game, "Broken lift", 1)
    assert "still needs $12 from the pit." in game.lines()
    game.capture("lift-fitting-advice")
    press(game, "up")
    at(game, "Broken lift", 0)
    press(game, "b")
    at(game, "First shift", 0)
    assert game.u("cursor") == marked(game, "Broken lift")
    press(game, "b")
    at(game, "Field Codex", 0)
    assert game.u("cursor") == marked(game, "First shift")
    press(game, "b")
    assert game.u("page") == E["PG_NONE"]
    press(game, "b")
    assert game.m[game.ui:game.ui+2] == [10, 4]
    assert [game.state(field) for field in (intro.CLOCK, intro.CASH, intro.ORDERS)] == frozen
    assert not game.m[game.sim+intro.LIFT_HP]

    game.tap("a", duration=25)
    game.tap("a")
    game.tap("a", duration=32)
    assert game.house(intro.CONDITION) == 4
    assert game.state(intro.ORDERS) == frozen[2]+12
    return {"pause_tick": frozen[0], "pit_cash_at_pause": frozen[1], "fitter_paid": 12}


def journal(game):
    game.key("b", "INTRO")
    game.key("start", "GUIDE")
    game.highlight("OP_CODEX")
    bookmark = [game.u(name) for name in ("page", "ref", "tab", "leaf", "cursor")]
    domain = ("turn", "cash", "debt", "letters", "notices")
    quarter_addr = game.s["_realm"]+TABLE["Realm"]["hours"][0]+TABLE["Hours"]["quarter"][0]

    def accounts():
        goods = [game.r(field, i) for field in ("inventory", "supply", "price")
                 for i in range(E["GOODS"])]
        return [game.r(field) for field in domain]+[game.m[2, quarter_addr]]+goods

    before = accounts()
    game.key("a", "CODEX")
    choose(game, "House of Hours")
    choose(game, "Coal bunker")
    at(game, "Coal bunker", 0)
    assert "Buy a lot using House cash." in game.lines()
    game.capture("coal-bunker-advice")
    for _ in range(3):
        press(game, "b")
    game.check("GUIDE")
    assert [game.u(name) for name in ("page", "ref", "tab", "leaf", "cursor")] == bookmark
    assert accounts() == before

    game.key("right", "GUIDE")
    game.nav("TUTOR")
    game.nav("TUTOR", 6)
    assert game.u("cursor") == marked(game, "Price a lot")
    press(game, "a")
    assert game.u("quiet") and "A lot takes one quarter." in game.lines()
    game.capture("quill-price-a-lot")
    press(game, "b")
    game.check("TUTOR")
    assert game.u("cursor") == marked(game, "Price a lot")
    assert accounts() == before
    return {"guide_bookmark": bookmark, "shift_and_quarters": [before[0],before[len(domain)]],
            "reviewed_lesson": "Price a lot", "stock_prices_unchanged": True}


def main():
    parser = ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    args = parser.parse_args()
    game = Run(args.output, rom=args.rom)
    try:
        repair = first_repair(game)
        review = journal(game)
        report = {"edition": "Hours", "rom_sha256": intro.digest(args.rom),
                  "repair": repair, "journal": review, "pad": game.buttons,
                  "captures": game.captures}
        (args.output / "replay.json").write_text(json.dumps(report, indent=2)+"\n")
    finally:
        game.p.stop(save=False)


if __name__ == "__main__":
    main()
