#!/usr/bin/env python3
"""Commission and lift a discounted Orra line through the native controller."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE.parent / "audit/routes"), str(ROOT / "mine/campaign"),
                str(ROOT / "mine/tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

from playtest import ATLAS, E, TABLE
from sweep import Run, press, read_state, restore, settle, snapshot

JOURNAL = ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints/a-house-patent.sav"
CITY = E["CITY"]
RELAY = E["RELAY"]
STATION = "CALL"  # PG_STATION reuses the unused Hours page number.
CELL = 6 * E["TOWN_COLS"] + 6
EDGE = CITY * (CITY - 1) // 2 + RELAY


def tariff_model():
    campaign = ROOT / "mine/campaign"
    compiler = shlex.split(os.environ.get("CC", "cc"))
    dead_strip = "-Wl,-dead_strip" if sys.platform == "darwin" else "-Wl,--gc-sections"
    includes = ["-I" + str(ROOT / "mine" / part) for part in ("src", "house", "campaign")]
    flags = ["-std=c99", "-O2", "-Wall", "-Wextra", "-Werror", "-ffunction-sections",
             "-fdata-sections", dead_strip, "-DMINE_HOUSE", "-DMINE_CAMPAIGN", *includes]
    sources = [HERE / "tariffs.c", *(campaign / f"{name}.c" for name in ("rail", "reach", "frontier", "survey"))]
    variants = {"original": [], "Hours": ["-DMINE_TRIAL", "-DMINE_HOURS", campaign / "hours/research.c"]}
    with TemporaryDirectory() as directory:
        output = {}
        for variant, args in variants.items():
            exe = Path(directory) / variant
            subprocess.run([*compiler, *flags, *sources, *args, "-o", exe], check=True)
            output[variant] = json.loads(subprocess.check_output([exe], text=True))
    return output


def economic(game):
    data = {key: game.r(key) for key in ("cash", "turn", "clock", "receipts", "expenses")}
    base = game.s["_realm"] + TABLE["Realm"]["hours"][0]
    data["quarter"] = game.read("Hours", base, "quarter")
    data["logistics"] = game.read("Hours", base, "science", E["HX_LOGISTICS"])
    data["haulage"] = game.read("Hours", base, "science", E["HX_HAULAGE"])
    data["rail"] = [game.r("rail", i) for i in range(24)]
    data["lines"] = game.r("rail_data", 10)
    data["fares"] = game.r("rail_data", 11)
    return data


def check_text(game, *expected):
    actual = [" ".join(line.replace("\ufffd", "").split()) for line in game.lines()]
    for line in expected:
        assert any(line in item for item in actual), (line, game.dump())


def record(game, name):
    game.advance(2)
    game.check()
    game.capture(name)
    return read_state(game)


def choose(game, op, arg=None, target=None):
    assert game.find(op, arg) is not None, (op, arg, game.dump())
    game.pick(op, arg, target)


def follow_term(game, label):
    for i, (op, ref) in enumerate(game.options()):
        if op == E["PG_MANUAL"] and f"\ufffd{label}" in game.lines()[game.u("row", i)]:
            choose(game, op, ref, "MANUAL")
            return
    raise AssertionError((label, game.dump()))


def station(game):
    game.check("TOWN")
    width = E["TOWN_COLS"]
    cursor = game.u("city")
    for offset, negative, positive in ((CELL % width - cursor % width, "left", "right"),
                                       (CELL // width - cursor // width, "up", "down")):
        for _ in range(abs(offset)):
            press(game, negative if offset < 0 else positive)
    assert game.u("city") == CELL
    game.key("a", STATION)


def regional_move(game, hex_id):
    x, y = ATLAS[game.r("focus")]
    goal_x, goal_y = ATLAS[hex_id]
    for offset, negative, positive in ((goal_x - x, "left", "right"), (goal_y - y, "up", "down")):
        for _ in range(abs(offset)):
            press(game, negative if offset < 0 else positive)
    assert game.r("focus") == hex_id, game.dump()


def open_plot(game, price, lift=False):
    assert game.u("tab") == 0
    choose(game, "OP_PLAN", CITY, "WORLD")
    assert game.r("focus") == game.r("posts", CITY) and game.u("anchor") == CITY
    regional_move(game, game.r("posts", RELAY))
    check_text(game, f"{'Lift +' if lift else 'Build '}${price}")


def quote(game, price, lift=False):
    game.key("a", "LINK")
    assert game.u("ref") == EDGE and game.u("tab") == 0
    check_text(game, f"{'One third back +' if lift else 'New track '}${price} 1 shift",
               f"Orra stops {int(lift)} to {int(not lift)}", f"Fares per shift ${int(lift)} to ${int(not lift)}")


def back_from_plot(game):
    if game.u("anchor") != E["NONE"]:
        game.back("WORLD")
        assert game.u("anchor") == E["NONE"]
    game.back(STATION)
    assert game.u("tab") == 0
    assert game.u("cursor") == game.find("OP_PLAN", CITY)


def native(rom, out, battery):
    game = Run(out, battery, rom=rom)
    screens = {}
    try:
        game.key("start", "RESUME")
        game.key("a", "TOWN")
        opening = economic(game)
        assert opening["cash"] == 39 and opening["turn"] == 16 and opening["logistics"] == 0
        assert not any(opening["rail"]) and opening["fares"] == 0
        station(game)
        screens["railway"] = record(game, "01-railway")
        railway = screens["railway"]
        assert railway["title"] == "Central Station" and railway["first_row"] == 5
        assert railway["tab_labels"] == ["Railway", "Research"]
        assert railway["choices"] == railway["visible"] == 4 and not railway["scroll"]
        assert railway["subtitle"] == "Fares $0 per shift"
        choose(game, "PG_LINES", CITY, "LINES")
        check_text(game, "Orra stops 0 +$0 per shift")
        game.back(STATION)
        choose(game, "PG_PORT", E["NONE"], "PORT")
        game.back(STATION)
        choose(game, "OP_READ", target=STATION)
        assert all(op == E["PG_MANUAL"] for op, _ in game.options())
        check_text(game, "Open lines 0 Orra stops 0", "Orra circuits 0")
        screens["income_rules"] = record(game, "02-fares-and-connections")
        follow_term(game, "Rail routes")
        check_text(game, "Routes")
        game.back(STATION)
        assert all(op == E["PG_MANUAL"] for op, _ in game.options())
        game.back(STATION)

        open_plot(game, 20)
        quote(game, 20)
        screens["undiscounted"] = record(game, "03-original-petition")
        game.tab(1)
        check_text(game, "Cheapest new link $20")
        game.tab(0)
        game.back("WORLD")
        assert game.r("focus") == game.r("posts", RELAY) and game.u("anchor") == CITY
        assert economic(game) == opening
        back_from_plot(game)
        game.back("TOWN")
        assert game.u("city") == CELL
        prior_lens = game.u("overlay")
        game.p.button("a", delay=8)
        game.p.button("b", delay=8)
        settle(game)
        game.check("TOWN")
        assert game.u("overlay") == prior_lens ^ 1

        station(game)
        game.tab(1)
        screens["research"] = record(game, "04-research")
        assert screens["research"]["choices"] == 3 and screens["research"]["first_row"] == 5
        choose(game, "PG_TECHNIQUE", E["HX_HAULAGE"], "TECHNIQUE")
        check_text(game, "Pit cart speed +10%", "Fast cart unlocked")
        screens["haulage"] = record(game, "05-pit-haulage")
        game.back(STATION)
        assert game.u("tab") == 1 and game.u("cursor") == game.find("PG_TECHNIQUE", E["HX_HAULAGE"])
        choose(game, "PG_TECHNIQUE", E["HX_LOGISTICS"], "TECHNIQUE")
        check_text(game, "Port freight receipts +$2", "Direct Orra links -$1")
        screens["logistics"] = record(game, "06-logistics")
        choose(game, E["OP_REVIEW"] + E["ACT_RESEARCH"], E["HX_LOGISTICS"], "CONFIRM")
        check_text(game, "House pays $14", "Direct Orra links -$1")
        assert economic(game) == opening
        choose(game, "OP_ACCEPT", target="NEWS")
        assert game.r("act_cost") == 14 and game.r("act_value") == 1
        studied = economic(game)
        assert studied["logistics"] == 1 and studied["haulage"] == 0
        assert studied["turn"] * 4 + studied["quarter"] == opening["turn"] * 4 + opening["quarter"] + 1
        while game.page != STATION:
            game.back()
        assert game.u("tab") == 1
        choose(game, "OP_READ", target=STATION)
        check_text(game, "Direct links to Saint Orra -$1", "Port freight receipts +$2")
        screens["researched"] = record(game, "07-research-effects")
        game.back(STATION)
        game.tab(0)

        open_plot(game, 19)
        screens["map_discounted"] = record(game, "08-discounted-map")
        quote(game, 19)
        check_text(game, "Stations $10-$1")
        screens["discounted"] = record(game, "09-discounted-petition")
        game.tab(1)
        check_text(game, "Cheapest new link $19")
        game.tab(0)
        game.back("WORLD")
        assert game.r("focus") == game.r("posts", RELAY) and game.u("anchor") == CITY
        check_text(game, "Build $19")
        assert economic(game) == studied
        quote(game, 19)
        branch = snapshot(game)
        game.key("select", "DESK")
        game.tab(2)
        choose(game, "PG_SHIFT", 0, "SHIFT")
        game.act("WAIT", 1)
        idle = economic(game)
        assert not idle["fares"] and not idle["lines"] and idle["turn"] == studied["turn"] + 1
        restore(game, branch)
        game.check("LINK")
        assert economic(game) == studied
        choose(game, E["OP_ACTION"] + E["ACT_CONNECT"], EDGE, "WORLD")
        built = economic(game)
        assert game.r("act_cost") == 19
        assert game.r("focus") == game.r("posts", RELAY) and game.u("anchor") == E["NONE"]
        assert built["turn"] == studied["turn"] + 1 and built["quarter"] == studied["quarter"]
        assert built["rail"][EDGE // 8] == 1 << (EDGE % 8) and built["lines"] == built["fares"] == 1
        assert built["receipts"] == idle["receipts"] + 1
        assert built["expenses"] == idle["expenses"] + 19
        assert built["cash"] == idle["cash"] - 19 + 1
        back_from_plot(game)
        assert read_state(game)["subtitle"] == "Fares $1 per shift"
        screens["built"] = record(game, "10-fares-in-service")

        open_plot(game, 6, lift=True)
        quote(game, 6, lift=True)
        screens["lift"] = record(game, "11-lift-petition")
        assert game.options()[game.u("cursor")] == (E["OP_BACK"], 0)
        check_text(game, "Keep track", "Lift track")
        game.key("a", "WORLD")
        assert economic(game) == built and game.u("anchor") == CITY
        quote(game, 6, lift=True)
        assert game.u("cursor") == 0
        screens["keep"] = record(game, "12-keep-default")
        choose(game, E["OP_ACTION"] + E["ACT_LIFT_LINE"], EDGE, "WORLD")
        lifted = economic(game)
        assert game.r("act_value") == 6 and game.r("act_cost") == 0
        assert lifted["turn"] == built["turn"] + 1 and lifted["quarter"] == built["quarter"]
        assert not any(lifted["rail"]) and lifted["lines"] == lifted["fares"] == 0
        back_from_plot(game)
        assert read_state(game)["subtitle"] == "Fares $0 per shift"
        game.back("TOWN")
        assert game.u("city") == CELL and game.u("overlay") == prior_lens ^ 1

        return dict(opening=opening, studied=studied, idle=idle, built=built, lifted=lifted,
                    prices={"base": 20, "discounted": 19, "signed": 19, "salvage": 6},
                    screens=screens, captures=game.captures,
                    max_objects=game.objects, max_objects_per_scanline=game.scanline)
    finally:
        game.p.stop(save=False)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Keep Python assertions enabled")
    if not (args.rom.is_file() and args.rom.with_suffix(".noi").is_file()):
        parser.error("Supply a linked ROM and its adjacent .noi symbols")
    args.out.mkdir(parents=True, exist_ok=True)
    battery = JOURNAL.read_bytes()
    report = dict(rom_sha256=sha256(args.rom.read_bytes()).hexdigest(), pyboy=version("pyboy"),
                  journal_sha256=sha256(battery).hexdigest(), tariff_model=tariff_model(),
                  native=native(args.rom, args.out, battery), passed=True)
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("PASS Central Station research, quotes, fares and returns")


if __name__ == "__main__":
    main()
