#!/usr/bin/env python3
"""Read blocked offers and reopen their funded papers with the native pad."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "favour"))
from replay import Clerk, E, LESSONS


def paper(game, action, arg, caption, remedy, label, parent):
    before = game.realm_bytes()
    game.review_order(action, arg)
    assert game.find("OP_ACCEPT") is None, game.dump()
    assert game.find(remedy) is not None, game.dump()
    game.expect_lines(caption, "Return to the book")
    game.capture(label)
    game.pick("OP_BACK", target=parent)
    assert game.realm_bytes() == before, game.dump()


def mill(game):
    game.resume(20)
    game.holding_fixture(0, "owned", 0)
    game.holding_fixture(0, "fault", 0)
    game.hour_fixture("quarter", 0)
    game.fixture("inventory", 1, E["CINDER"])
    game.fixture("inventory", 0, E["SALT"])
    game.district(0)
    game.nav("MILL", 0)
    paper(game, "MAKE", 0, "Recipe inputs are missing.", "PG_MARKET", "missing-input", "MILL")
    game.fixture("inventory", 1, E["SALT"])
    game.fixture("inventory", 99, E["GLASS"])
    paper(game, "MAKE", 0, "No room for this batch.", "PG_MARKET", "full-shelf", "MILL")
    game.fixture("inventory", 98, E["GLASS"])
    game.fixture("cash", 3)
    paper(game, "MAKE", 0, "House cash is too low.", "PG_SHIFT", "guest-fee-short", "MILL")
    game.fixture("cash", 4)
    game.review_order("MAKE", 0)
    game.pick("OP_ACCEPT", target="MILL")
    assert (game.r("cash"), game.hh("quarter"), game.r("inventory", E["GLASS"])) == (0, 2, 99)
    game.capture("batch-after-recovery")


def audience(game):
    game.resume(20)
    game.hour_fixture("standing", 50)
    game.hour_fixture("audience", 0)
    game.hour_fixture("quarter", 0)
    game.fixture("inventory", 0, E["GLASS"])
    game.cabinet("FACTIONS")
    game.nav("FACTION", 0)
    paper(game, "FAVOUR", 0, "The warehouse lacks the gift.", "PG_BAG", "gift-short", "FACTION")
    game.fixture("inventory", 1, E["GLASS"])
    game.review_order("FAVOUR", 0)
    game.pick("OP_ACCEPT", target="NEWS")
    game.back("FACTION")
    assert (game.hh("quarter"), game.r("inventory", E["GLASS"])) == (1, 0)
    paper(game, "FAVOUR", 0, "Reopens in 3 bells.", "OP_BACK", "audience-wait", "FACTION")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    journal = LESSONS / "checkpoints/glass-for-white-stair.sav"
    for scenario in (mill, audience):
        game = Clerk(args.output / scenario.__name__, journal.read_bytes(), args.rom)
        try:
            scenario(game)
            (game.out / "observed.json").write_text(json.dumps({
                "rom_sha256": sha256(args.rom.read_bytes()).hexdigest(),
                "journal_sha256": sha256(journal.read_bytes()).hexdigest(),
                "captures": game.captures,
            }, indent=2) + "\n")
            print(f"PASS {scenario.__name__}")
        finally:
            game.p.stop(save=False)


if __name__ == "__main__":
    main()
