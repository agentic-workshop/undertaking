#!/usr/bin/env python3
"""Replay the coach, recipe pipes and workshop graphics on the native LCD."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
import os
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE.parent / "routes"), str(ROOT / "mine/campaign"),
                str(ROOT / "mine/tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

from sweep import E, FORM, READING, Run, TABLE, canvas, choice, document_tabs, hover, mn, press, read_state
from playtest import SIZE, intro


JOURNAL = ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints/a-house-patent.sav"
CLOCK = (136, 0, 160, 24)
EFFECTS = ("_campaign_act", "_campaign_next", "_campaign_save", "_sim_tick",
           "_sim_tick_with_services", "_sim_tick_with_utilities")
TRAVEL = E["OP_ACTION"] + E["ACT_TRAVEL"]
MAKE = E["OP_REVIEW"] + E["ACT_MAKE"]
FIT = E["OP_REVIEW"] + E["ACT_FIT"]
AUTOMATE = E["OP_REVIEW"] + E["ACT_AUTOMATE"]
STAMP_PIXELS = run_path(str(ROOT / "acceptance/undertaking-edition/title/replay.py"))["stamp_pixels"]


def digest(data):
    return sha256(data).hexdigest()


def position(game):
    hours = game.s["_realm"] + TABLE["Realm"]["hours"][0]
    fields = ("turn", "cash", "home", "where", "travelling", "rng", "press", "crafted")
    return dict(**{key: game.r(key) for key in fields},
                quarter=game.read("Hours", hours, "quarter"),
                mine_clock=game.state(intro.CLOCK), pit_cash=game.state(intro.CASH),
                stock=[game.r("inventory", i) for i in range(E["GOODS"])])


def visible_objects(game, first=0):
    oam = game.m[0xfe00:0xfea0]
    return [(i // 4, *oam[i:i+4]) for i in range(first * 4, 160, 4)
            if 8 < oam[i] < 160 and 0 < oam[i+1] < 168]


def object_shape(objects):
    # The fixtures can cycle their palette while their positions stay fixed.
    return [(slot, y, x, tile) for slot, y, x, tile, _ in objects]


def image_hash(image):
    return digest(image.tobytes())


def photograph(game, report, key, page, start, art, paint, *, diagram_objects=None):
    # The pad helpers settle the renderer without ticking its LCD. Render
    # three complete frames here and read OAM from the photographed state.
    game.advance(3)
    game.check(page)
    image = game.p.screen.image.convert("RGB")
    assert image.size == (160, 144)
    image.save(game.out / f"{key}.png")
    row = report["screens"][key] = dict(
        image=f"{key}.png", frame=game.p.frame_count, lcd_sha256=image_hash(image), page=page,
        ref=game.u("ref"), tab=game.u("tab"), leaf=game.u("leaf"), cursor=game.u("cursor"),
        first_tile_row=game.u("start"), art=game.u("art"), paint=mn(game, "paint"),
        dial_sha256=image_hash(image.crop(CLOCK)), objects=visible_objects(game),
        options=[(op, arg, game.lines()[game.u("row", i)])
                 for i, (op, arg) in enumerate(game.options())], lines=game.lines(),
    )
    assert row["first_tile_row"] == game.u("last_start") == start, (key, row)
    assert row["art"] == game.u("last_art") == art and row["paint"] == paint, (key, row)
    assert row["dial_sha256"] == report["dial_sha256"], (key, "Shift dial pixels changed", row)
    assert len(image.crop((0, 136, 160, 144)).getcolors()) >= 2, (key, "Blank footer")
    if start:
        graphic = image.crop((0, 24, 160, 8 * start))
        row["art_sha256"] = image_hash(graphic)
        row["art_colors"] = len(graphic.getcolors(160 * 144))
        assert row["art_colors"] >= 4, (key, "Missing artwork", row)
    if diagram_objects is not None:
        assert len(visible_objects(game, 5)) == diagram_objects, (key, "Diagram objects", row)
    return image


def tap(game, key, page):
    press(game, key)
    game.check(page)


def choose(game, op, arg, page):
    choice(game, op, arg)
    game.check(page)


def tab_strip(game, row, names):
    assert document_tabs(game) == names and canvas(game, "tabs_y") == row, game.dump()
    assert [canvas(game, "style", row + i) for i in range(2)] == [2, 3], game.dump()


def compact_commands(game, commands, start):
    assert mn(game, "paint") == FORM and game.options() == commands, game.dump()
    assert canvas(game, "visible") == len(commands), game.dump()
    rows = [canvas(game, "focus", i) for i in range(len(commands))]
    assert rows == sorted(set(rows)) and all(start <= row < 17 for row in rows), game.dump()
    for index, row in enumerate(rows):
        assert canvas(game, "source", row) == index, game.dump()
        assert canvas(game, "style", row) in (4, 5), game.dump()
        assert hover(game, index), game.dump()
        game.advance(3)
        # A blank text-only row or an off-screen selection fails even
        # when the Album still contains the right opcode and label.
        image = game.p.screen.image.convert("RGB")
        selected = image.crop((10, row * 8, 153, row * 8 + 8))
        assert len(selected.getcolors()) >= 2, (index, row, game.dump())
    assert hover(game, 0), game.dump()


def journey_facts(game, image):
    # Map every fact below the coach to painted text before the first action.
    first_command = canvas(game, "top")
    body = [row for row in range(7, first_command) if canvas(game, "style", row) == 9]
    assert [canvas(game, "source", row) for row in body] == list(range(5, 11)), game.dump()
    assert all(len(image.crop((5, row * 8, 153, row * 8 + 8)).getcolors()) >= 2
               for row in body), game.dump()


def assert_reading(game, terms):
    assert mn(game, "paint") == READING and game.u("start") == 0 and not game.u("art"), game.dump()
    assert not visible_objects(game), game.dump()
    lines = " ".join(game.lines())
    assert all(term in lines for term in terms), (terms, game.dump())
    assert all(op == E["PG_MANUAL"] for op, _ in game.options()), game.dump()


def ride(game, report):
    tap(game, "select", "DESK")
    choose(game, "PG_WORLD", None, "WORLD")
    target = game.r("posts", 0)
    game.point(target)
    assert game.r("focus") == target != game.r("home"), game.dump()
    tap(game, "a", "TERMS")
    choose(game, "PG_RIDE", target, "RIDE")
    commands = [(TRAVEL, target), (E["OP_PLAN"], 0), (E["PG_LINES"], 0)]
    image = photograph(game, report, "ride-journey", "RIDE", 5, E["I_ROAD"], FORM, diagram_objects=0)
    journey_facts(game, image)
    tab_strip(game, 5, ["Journey", "Terms"])
    compact_commands(game, commands, 7)
    assert "Nine Bells" in game.lines() and "Road" in " ".join(game.lines()), game.dump()
    tap(game, "right", "RIDE")
    assert game.u("ref") == target and game.u("tab") == 1, game.dump()
    photograph(game, report, "ride-terms", "RIDE", 0, 0, READING, diagram_objects=0)
    tab_strip(game, 0, ["Journey", "Terms"])
    assert_reading(game, ("Road", "No fare", "Arrive"))
    assert game.options(), game.dump()
    term = game.options()[0][1]
    tap(game, "a", "MANUAL")
    assert game.u("ref") == term, game.dump()
    tap(game, "b", "RIDE")
    assert game.u("tab") == 1 and game.u("cursor") == 0 and game.options()[0][1] == term, game.dump()
    tap(game, "left", "RIDE")
    image = photograph(game, report, "ride-journey-return", "RIDE", 5, E["I_ROAD"], FORM, diagram_objects=0)
    journey_facts(game, image)
    assert (game.u("ref"), game.u("tab"), game.u("cursor")) == (target, 0, 0), game.dump()
    compact_commands(game, commands, 7)
    choose(game, "PG_LINES", 0, "LINES")
    tap(game, "b", "RIDE")
    assert game.options()[game.u("cursor")] == (E["PG_LINES"], 0), game.dump()
    tap(game, "b", "TERMS")
    tap(game, "b", "WORLD")
    assert game.r("focus") == target, game.dump()
    tap(game, "a", "TERMS")
    choose(game, "PG_RIDE", target, "RIDE")
    choose(game, "OP_PLAN", 0, "WORLD")
    assert (game.u("anchor"), game.r("focus")) == (0, target), game.dump()


def recipe_pipes(game, report):
    tap(game, "select", "DESK")
    for _ in range(3):
        tap(game, "right", "DESK")
    choose(game, "PG_RECIPES", E["GLASS"], "RECIPES")
    samples = {}
    for key, good, product, inputs in (
        (None, E["GLASS"], "Glassworks", ("Cinder", "Salt")),
        ("right", E["COIL"], "Engine Hall", ("Glass", "Cinder")),
    ):
        if key:
            tap(game, key, "RECIPES")
        assert game.u("ref") == good and not game.options(), game.dump()
        image = photograph(game, report, f"recipe-{product.lower().replace(' ', '-')}",
                           "RECIPES", 10, E["I_PIPES"], 0)
        lines = game.lines()
        assert all(ingredient in lines[12 + index] for index, ingredient in enumerate(inputs)), game.dump()
        assert product in lines[16] and "D-pad" in lines[17] and "Back" in lines[17], game.dump()
        objects = object_shape(visible_objects(game, 5))
        assert len(objects) > 4 and all(8 < y <= 88 for _, y, _, _ in objects), game.dump()
        samples[good] = (image_hash(image.crop((0, 24, 160, 80))), objects)
    assert samples[E["GLASS"]][0] != samples[E["COIL"]][0]
    assert samples[E["GLASS"]][1] != samples[E["COIL"]][1]
    tap(game, "left", "RECIPES")
    assert game.u("ref") == E["GLASS"], game.dump()


def mill(game, report, fitted):
    refine = [(E["OP_READ"], 0), (MAKE, 0), (E["PG_SOCKET"], 0), (E["PG_MARKET"], 0)]
    if fitted:
        orders = [(E["OP_READ"], 0), (AUTOMATE, 0), (E["PG_POST"], E["DISTRICT"])]
    else:
        orders = [(E["OP_READ"], 0), (E["PG_WARD"], 0)]
    if game.build_number == 1:
        orders.append((E["PG_RECIPES"], E["GLASS"]))
    photograph(game, report, "mill-refine", "MILL", 10, E["I_SOCKET"], FORM,
               diagram_objects=5 if fitted else 0)
    machine = object_shape(visible_objects(game, 5))
    tab_strip(game, 11, ["Refine", "Orders"])
    compact_commands(game, refine, 13)
    assert f"{int(fitted)}/2" in game.lines()[game.u("row", 2)], game.dump()
    choose(game, "OP_READ", 0, "MILL")
    photograph(game, report, "mill-recipe-and-stock", "MILL", 0, 0, READING, diagram_objects=0)
    assert_reading(game, ("Cinder", "Salt", "Glass"))
    tap(game, "b", "MILL")
    assert game.u("tab") == 0 and game.u("cursor") == 0 and game.options() == refine, game.dump()
    choose(game, MAKE, 0, "CONFIRM")
    assert game.u("code") == E["ACT_MAKE"] and game.u("arg") == 0, game.dump()
    tap(game, "b", "MILL")
    assert game.options()[game.u("cursor")] == (MAKE, 0), game.dump()
    tap(game, "right", "MILL")
    assert game.u("tab") == 1, game.dump()
    photograph(game, report, "mill-orders", "MILL", 10, E["I_SOCKET"], FORM,
               diagram_objects=5 if fitted else 0)
    assert object_shape(visible_objects(game, 5)) == machine, game.dump()
    tab_strip(game, 11, ["Refine", "Orders"])
    compact_commands(game, orders, 13)
    choose(game, "OP_READ", 0, "MILL")
    photograph(game, report, "mill-standing-order-terms", "MILL", 0, 0, READING, diagram_objects=0)
    assert_reading(game, ("Steward",) if fitted else ("guest pays", "How orders work"))
    tap(game, "b", "MILL")
    assert game.u("tab") == 1 and game.u("cursor") == 0 and game.options() == orders, game.dump()
    if fitted:
        choose(game, AUTOMATE, 0, "CONFIRM")
        assert game.u("code") == E["ACT_AUTOMATE"] and game.u("arg") == 0, game.dump()
    else:
        choose(game, "PG_WARD", 0, "WARD")
    tap(game, "b", "MILL")
    assert game.u("tab") == 1 and game.u("cursor") == 1 and game.options() == orders, game.dump()
    tap(game, "left", "MILL")
    choose(game, "PG_SOCKET", 0, "SOCKET")


def sockets(game, report, fitted):
    assert game.options() == [(FIT, 0), (FIT, 1)], game.dump()
    pipe_objects = []
    for index, key in enumerate(("left", "right")):
        if index:
            tap(game, "down", "SOCKET")
        assert game.u("cursor") == index, game.dump()
        photograph(game, report, f"sockets-{key}", "SOCKET", 10, E["I_SOCKET"], 0,
                   diagram_objects=9 if fitted else 4)
        pipe_objects.append(object_shape(visible_objects(game, 5)))
        line = game.lines()[game.u("row", index)]
        assert ("Twin mould" if index == 0 else "Cutting wheel") in line, game.dump()
        assert ("Fitted" in line) == (fitted and index == 0), game.dump()
    left, right = pipe_objects
    assert max(item[2] for item in left[:4]) < min(item[2] for item in right[:4]), (left, right)
    assert left[4:] == right[4:], (left, right)
    tap(game, "a", "CONFIRM")
    assert game.u("code") == E["ACT_FIT"] and game.u("arg") == 1, game.dump()
    photograph(game, report, "sockets-right-quote", "CONFIRM", 0, 0, FORM, diagram_objects=0)
    assert "Right socket" in " ".join(game.lines()), game.dump()
    tap(game, "b", "SOCKET")
    photograph(game, report, "sockets-right-return", "SOCKET", 10, E["I_SOCKET"], 0,
               diagram_objects=9 if fitted else 4)
    assert game.u("cursor") == 1 and object_shape(visible_objects(game, 5)) == right, game.dump()
    tap(game, "b", "MILL")
    assert game.options()[game.u("cursor")] == (E["PG_SOCKET"], 0), game.dump()


def workshop_recipe_link(game, report):
    tap(game, "b", "TOWN")
    game.point(game.address(0), town=True)
    tap(game, "a", "CLAUSE")
    choose(game, "PG_MILL", 0, "MILL")
    tap(game, "right", "MILL")
    assert game.u("tab") == 1, game.dump()
    recipe = game.find("PG_RECIPES", E["GLASS"])
    assert recipe is not None and hover(game, recipe), game.dump()
    assert game.lines()[game.u("row", recipe)] == "Recipe map", game.dump()
    orders = read_state(game), game.u("depth")
    tap(game, "a", "RECIPES")
    assert game.u("ref") == E["GLASS"], game.dump()
    photograph(game, report, "recipe-from-workshop", "RECIPES", 10, E["I_PIPES"], 0)
    tap(game, "b", "MILL")
    assert (read_state(game), game.u("depth")) == orders, game.dump()


def industry(game, report, fitted):
    recipe_pipes(game, report)
    recipe = read_state(game), game.u("depth")
    tap(game, "a", "MILL")
    assert game.u("ref") == 0, game.dump()
    mill(game, report, fitted)
    sockets(game, report, fitted)
    tap(game, "b", "RECIPES")
    assert game.u("ref") == E["GLASS"], game.dump()
    if game.build_number == 2:
        assert (read_state(game), game.u("depth")) == recipe, game.dump()
    tap(game, "b", "DESK")
    assert not visible_objects(game), game.dump()
    if game.build_number == 2:
        workshop_recipe_link(game, report)


def fitted_fixture(game):
    # Controlled drawing state in volatile WRAM only. All page entry and
    # focus movement still use the pad. The guest route uses the journal as-is.
    base = game.s["_realm"]
    ward = base + TABLE["Realm"]["site"][0] + E["DISTRICT"] * SIZE["Holding"]
    fields = [
        ("Glassworks owned", ward + TABLE["Holding"]["owned"][0]),
        ("Glassworks Twin mould fitted", base + TABLE["Realm"]["press"][0]),
    ]
    for _, address in fields:
        assert game.m[2, address] == 0, (address, game.dump())
        game.m[2, address] = 1
    return {label: 1 for label, _ in fields}


def build_number(game):
    title = game.p.screen.image.convert("RGB")
    for build in (1, 2):
        bounds, stamp = STAMP_PIXELS(f"Build {build:03}")
        if title.crop(bounds).tobytes() == stamp.tobytes():
            return build
    raise AssertionError("Expected Build 001 or 002 on the title screen")


def run(out, rom, battery, route, *, fitted=False):
    game = Run(out, battery, rom=rom)
    result = dict(screens={}, calls=[])
    saved = BytesIO()
    try:
        game.build_number = build_number(game)
        tap(game, "start", "RESUME")
        tap(game, "a", "TOWN")
        assert not game.r("tutor"), game.dump()
        if fitted:
            result["controlled_wram"] = fitted_fixture(game)
        for symbol in EFFECTS:
            address = game.s[symbol]
            game.p.hook_register(address >> 16, address & 0xffff, result["calls"].append, symbol)
        game.advance(3)
        dial = game.p.screen.image.convert("RGB").crop(CLOCK)
        assert len(dial.getcolors()) >= 4, "Shift dial doesn't have its expected inks"
        result["dial_sha256"] = image_hash(dial)
        result["position"] = position(game)
        route(game, result)
        assert position(game) == result["position"] and not result["calls"], (result["calls"], game.dump())
    except (AssertionError, RuntimeError) as error:
        result["failure"] = str(error) or repr(game.dump())
        game.p.screen.image.save(out / "failure.png")
    finally:
        game.p.stop(save=True, ram_file=saved)
    result.update(max_lcd_objects=game.objects, max_objects_per_scanline=game.scanline,
                  min_stack_pointer=f"{game.min_sp:04x}", battery_sha256=digest(saved.getvalue()),
                  battery_unchanged=saved.getvalue() == battery)
    result["passed"] = "failure" not in result and result["battery_unchanged"]
    return result


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path, help="Hours ROM with its adjacent .noi file")
    parser.add_argument("--out", required=True, type=Path, help="Directory for native PNGs and report.json")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Keep Python assertions enabled")
    rom = args.rom.resolve()
    symbols = rom.with_suffix(".noi")
    if not rom.is_file() or not symbols.is_file():
        parser.error("A linked ROM and its adjacent .noi file are required")
    battery = JOURNAL.read_bytes()
    report = dict(rom_sha256=digest(rom.read_bytes()), symbols_sha256=digest(symbols.read_bytes()),
                  journal=str(JOURNAL.relative_to(ROOT)), journal_sha256=digest(battery),
                  pyboy=version("pyboy"), routes={})
    routes = (("travel", ride, False),
              ("guest-workshop", lambda game, record: industry(game, record, False), False),
              ("fitted-workshop", lambda game, record: industry(game, record, True), True))
    for label, route, fitted in routes:
        result = run(args.out / label, rom, battery, route, fitted=fitted)
        report["routes"][label] = result
        print(f'{"PASS" if result["passed"] else "FAIL"} {label}', flush=True)
        if "failure" in result:
            print(result["failure"], flush=True)
    report["passed"] = all(result["passed"] for result in report["routes"].values())
    report["verdict"] = "pass" if report["passed"] else "fail"
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
