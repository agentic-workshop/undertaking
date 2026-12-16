"""Open the Nine Bells books after the first six-ore sale, using the pad."""

from playtest import Run, intro


class OpeningControls(Run):
    def __init__(self, witness):
        # Use the main witness's console and event log. The opening driver
        # handles House rooms before the campaign reader accepts input.
        self.__dict__ = witness.__dict__


def seed_nine_bells(game):
    opening = OpeningControls(game)
    opening.launch(note=1, seed=0x51A7)
    assert game.r("seed") == 0x51A7 and game.house(intro.LOAN) == 1
    assert not game.state(intro.SOLD) and game.page == "MINE", game.dump()

    game.pick("OP_ENTER", 0, target="field")
    game.wait(lambda: game.state(intro.SOLD) >= 6, 4200)
    assert game.state(intro.SOLD) == 6 and game.state(intro.CASH) == 61, game.dump()
    # Use the same timer reading as the earlier recorded opening. The
    # number of LCD frames needed to get here may differ by renderer.
    game.wait(lambda: game.r("field_timer") == 43 and game.settled_mine(), 1200)
    game.key("b", "MINE")
    assert game.r("active") == game.r("where") == 0
    assert game.state(intro.SOLD) == 6 and game.state(intro.CASH) == 61, game.dump()
