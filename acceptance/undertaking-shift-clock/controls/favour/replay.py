#!/usr/bin/env python3
"""Read the political and trade papers on the native Hours cartridge."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
JOURNEYS = ROOT / "acceptance/undertaking-hours/journeys"
sys.path.insert(0, str(JOURNEYS / "market"))
from play_market import E, EXPRESS, GLASS, Merchant
from playtest import SIZE, TABLE

LESSONS = ROOT / "acceptance/undertaking-first-shift/lessons"
WIDOW = 18
UNION = E["HF_UNION"]
CITY = E["CITY"]


class Clerk(Merchant):
    def review_order(self, action, arg):
        self.pick(E["OP_REVIEW"] + E[f"ACT_{action}"], arg, "CONFIRM")

    def field_fixture(self, record, name, value, index=0, offset=0):
        """Seed the named scenario in RAM. All actions afterwards use the pad."""
        pos, width = TABLE[record][name]
        address = self.s["_realm"] + offset + pos + index * width
        for byte in range(width):
            self.m[2, address + byte] = value >> (8 * byte) & 255

    def fixture(self, name, value, index=0):
        self.field_fixture("Realm", name, value, index)

    def hour_fixture(self, name, value, index=0):
        self.field_fixture("Hours", name, value, index, TABLE["Realm"]["hours"][0])

    def holding_fixture(self, ward, name, value):
        self.field_fixture("Holding", name, value,
                           offset=TABLE["Realm"]["site"][0] + (E["DISTRICT"] + ward) * SIZE["Holding"])


def widow(game, old, new, step):
    game.resume(13)
    game.travel(CITY)
    game.cabinet("CASES")
    game.tab(3)
    game.nav("CASE", WIDOW)
    game.review_order("CASE", WIDOW + (2 << 5))
    game.pick("OP_ACCEPT", target="NEWS")
    game.nav("CASE", WIDOW)
    assert game.hh("standing", UNION) == 58, game.dump()
    assert (game.r("turn"), game.hh("quarter"), game.r("cash")) == (15, 0, 66), game.dump()
    if old != 58:
        game.hour_fixture("standing", old, UNION)
    opening = game.realm_bytes()
    arg = WIDOW + (step << 5)
    effect = "  Ally gained" if old < 65 <= new else "  Ally lost" if new < 65 <= old else ""
    game.review_order("CASE", arg)
    game.expect_lines(f"Pit Union  {old} to {new}{effect}")
    assert game.lines()[12].startswith("Pit Union"), game.dump()
    game.capture("verdict-quote")
    game.back("CASE")
    assert game.realm_bytes() == opening
    game.review_order("CASE", arg)
    game.pick("OP_ACCEPT", target="NEWS")
    game.expect_lines(f"Pit Union  {new}{effect}", "Return to the file", "Read the witness appeal")
    assert (game.hh("standing", UNION), game.hh("quarter"), game.r("cash")) == (new, 1, 61 if step == 3 else 63)
    game.capture("verdict-receipt")
    game.nav("APPEAL")
    game.back("CASE")
    game.expect_lines("Bread on the Tally", "Read the witness appeal")
    game.record("verdict and both receipt routes")


def market(game, express):
    game.resume(20)
    before = game.market_state()
    opening = game.realm_bytes()
    game.office()
    game.review_order("PORT", EXPRESS)
    game.expect_lines("Local bid for 2  $28 in 1/4", "Paid to House +$35",
                      "Spends shared family stamp.", "Freight demand +$2")
    assert not any("Last Glass" in line for line in game.lines())
    game.capture("express-offer")
    game.back("PORT")
    assert game.realm_bytes() == opening
    if express:
        game.review_order("PORT", EXPRESS)
        game.pick("OP_ACCEPT", target="NEWS")
        game.expect_lines("Family stamp spent.", "Sent 2 Glass")
        expected = (21, 0, 68, 1, 2, 2, True)
        game.capture("express-receipt")
    else:
        game.counter()
        game.lot("SELL", 2)
        game.expect_lines("House earns    $28")
        game.sign_lot(2)
        expected = (20, 1, 60, 1, 4, 0, False)
        game.capture("local-receipt")
    keys = ("shift", "quarter", "cash", "glass", "shelf", "demand", "seal_spent")
    after = game.market_state()
    assert tuple(after[key] for key in keys) == expected, (before, after)
    game.observe("Glass shipped" if express else "Glass sold locally")


def provisions(game):
    game.resume(20)
    game.fixture("inventory", 1, GLASS)
    game.hour_fixture("standing", 58)
    game.hour_fixture("standing", 66, 2)
    game.cabinet("FACTIONS")
    game.nav("FACTION", 0)
    opening = game.realm_bytes()
    game.review_order("FAVOUR", 0)
    game.expect_lines("Last Glass for Warden", "Standing   58 to 70  Ally gained")
    assert any("66 to 62  Ally lost" in line for line in game.lines()), game.dump()
    game.capture("last-glass")
    game.back("FACTION")
    assert game.realm_bytes() == opening
    game.review_order("FAVOUR", 0)
    game.pick("OP_ACCEPT", target="NEWS")
    game.expect_lines("Standing now   70  Ally gained", "Gave 1 Glass")
    assert any("62  Ally lost" in line for line in game.lines()), game.dump()
    assert game.r("inventory", GLASS) == 0
    game.capture("audience-receipt")
    game.counter()
    game.lot("BUY", 1)
    game.sign_lot(1)
    assert game.r("inventory", GLASS) == 1
    game.back("GOOD")

    # An endowed Engine Hall consumes Glass at an unattended batch. The
    # expedition estimate should disclose the obligation even before waking.
    for field, value in (("owned", 1), ("autonomous", 1), ("officer", 1)):
        game.holding_fixture(2, field, value)
    game.fixture("research", 1)
    game.cabinet("PATHS")
    game.expect_lines("[i] Glass Need 1  Held 1 !", "! Orders may use stock en route.")
    game.capture("warden-stock")
    game.record("Glass replaced, then reserved against a standing batch")

    # A linked spa's signed train order draws Tonic. The forecast is visible
    # before waking and remains independent of which power is hidden.
    spa = 11
    game.fixture("inventory", 2, E["TONIC"])
    line = spa * (spa - 1) // 2 + CITY
    game.fixture("rail", game.r("rail", line // 8) | (1 << (line % 8)), line // 8)
    city_group = game.r("rail_data", CITY // 2) >> 4
    game.fixture("rail_data", game.r("rail_data", spa // 2) & 15 | (city_group << 4), spa // 2)
    game.fixture("rail_data", game.r("rail_data", 10) + 1, 10)
    order = 1 << (spa - E["PLACES"])
    game.fixture("contracts", game.r("contracts") | order)
    game.fixture("freight", game.r("freight") | order)
    game.tab(1)
    game.expect_lines("[i] Tonic Need 2  Held 2 !", "! Orders may use stock en route.")
    game.capture("crown-stock")
    game.tab(2)
    undisclosed = game.lines()
    game.fixture("sleeper", (game.r("sleeper") + 1) % E["SPIRITS"])
    game.tab(1)
    game.tab(2)
    assert game.lines() == undisclosed, game.dump()


def last_shipment(game):
    game.resume(20)
    game.fixture("inventory", 2, GLASS)
    game.office()
    opening = game.realm_bytes()
    game.review_order("PORT", EXPRESS)
    game.expect_lines("Load 2 Glass   Held 2", "Last Glass for Warden", "Local bid for 2  $28 in 1/4")
    game.capture("last-shipment")
    game.back("PORT")
    assert game.realm_bytes() == opening


def guard(game, allied):
    game.resume(32)
    # Reconstruct the two published Shift 31 register outcomes from the
    # continuation journal, before the final election.
    game.fixture("turn", 31)
    game.fixture("votes", 3 if allied else 2, 0)
    game.fixture("votes", 3, 2)
    game.holding_fixture(2, "fault", E["RUIN"])
    game.hour_fixture("standing", 65 if allied else 55, UNION)
    game.cabinet("COUNCIL")
    game.nav("VOTES")
    game.expect_lines("[i] Support 3/5  Raid",
                      "[i] Support 3/5  Vote held" if allied else "[i] Support 2/5  Open needs 3")
    game.capture("live-votes")
    game.tab(1)
    assert any(f"Guard {4 if allied else 3}  Union +{int(allied)}" in line
               for line in game.lines()), game.dump()
    game.capture("live-guard")
    game.nav("FACTION", 0)
    game.nav("FACTION", UNION)
    game.expect_lines("Their support protects all wards.")
    game.record("Read Pit Union terms from the Council guard")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    scenarios = [
        (f"widow-{new}", "the-widows-claim", widow, (old, new, step))
        for old, new, step in [(50, 57, 3), (58, 65, 3), (66, 73, 3), (66, 63, 4)]
    ] + [
        ("local", "glass-for-white-stair", market, (False,)),
        ("express", "glass-for-white-stair", market, (True,)),
        ("last-express", "glass-for-white-stair", last_shipment, ()),
        ("gift", "glass-for-white-stair", provisions, ()),
        ("union-guard", "continuation/checkpoints/51A7-shift-32-three-votes", guard, (True,)),
        ("open-guard", "continuation/checkpoints/51A7-shift-32-three-votes", guard, (False,)),
    ]
    for name, save, run, params in scenarios:
        journal = LESSONS / (save + ".sav" if "/" in save else f"checkpoints/{save}.sav")
        game = Clerk(args.output / name, journal.read_bytes(), args.rom)
        try:
            run(game, *params)
            captures = {label: data for label, data in game.captures.items() if label not in ("ticket", "restored")}
            (game.out / "observed.json").write_text(json.dumps({
                "rom_sha256": sha256(args.rom.read_bytes()).hexdigest(),
                "journal_sha256": sha256(journal.read_bytes()).hexdigest(),
                "observations": game.pending, "captures": captures,
            }, indent=2) + "\n")
            print(f"PASS {name} ({len(game.buttons)} presses)")
        finally:
            game.p.stop(save=False)


if __name__ == "__main__":
    main()
