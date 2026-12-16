"""Commission one local job on the same Build 001 lesson seed as away Yield."""

from pathlib import Path
from sys import path

path.insert(0, str(Path(__file__).resolve().with_name("simulation-replay.zip")))

from probe import Game
from steward import plans, quote


game = Game("in-person-nine-bells", "a-spare-hand")
try:
    start = game.snapshot("initial", True)
    plans(game)
    quote(game, "LOCAL_BUILD", 0, "local-gallery")
    finish = game.snapshot("after", True)
    assert start["where"] == finish["where"] == 0
    assert start["shift"] == finish["shift"] == 2
    assert finish["house_cash"] == start["house_cash"] - 2
    assert finish["plan"]["spent"] == 2 and finish["plan"]["mode"] == 0
    assert start["topology"]["terrain"][8][11] == 1
    assert finish["topology"]["terrain"][8][11] == 0
    assert len(start["machines"]) == len(finish["machines"]) == 3
finally:
    game.archive_results()
    game.p.stop(save=False)
