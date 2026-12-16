#!/usr/bin/env python3
"""Replay the Nine Bells status and cost readings on the linked cartridge."""

from argparse import ArgumentParser
from io import BytesIO
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent / "audit/detours"))

from replay import Detour, E, JOURNAL, ROOT, VIEWS, digest


def words(game):
    # The replay driver decodes inline link and commodity glyphs as U+FFFD.
    return [" ".join(row.replace("\ufffd", "").split()) for row in game.lines()]


def check_text(game, *fragments):
    page = " ".join(filter(None, words(game)))
    for fragment in fragments:
        assert fragment in page, (fragment, game.dump())


def focus_link(game, label):
    rows = words(game)
    target = next((arg for i, (op, arg) in enumerate(game.options())
                   if op == E["PG_MANUAL"] and rows[game.u("row", i)].startswith(label)), None)
    assert target is not None, (label, game.dump())
    game.focus("PG_MANUAL", target)
    return target


def open_note(game, target, name, title):
    assert game.options()[game.u("cursor")] == (E["PG_MANUAL"], target), game.dump()
    game.press("a", "MANUAL")
    assert game.u("ref") == target and words(game)[1] == title, (title, game.dump())
    if name:
        return game.capture_scene(name, "MANUAL")


def return_to(game, name, page, before, animated=False):
    game.press("b", page)
    after = game.capture_scene(name, page)
    # The holding menu has animated art. The reading's whole LCD should match.
    fields = [key for key in before if not (animated and key == "lcd_sha256")]
    differences = {key: (before[key], after[key]) for key in fields if before[key] != after[key]}
    assert not differences, (name, differences)


def status_route(game):
    before, since = game.freeze(), len(game.effects)
    position = before["position"]
    assert (position["turn"], position["house_cash"], position["pit_cash"]) == (2, 27, 28), position
    assert game.r("where") == game.r("active") == E["HOME_PIT"], game.dump()

    game.focus("OP_READ")
    holding = game.capture_scene("mine-menu", "MINE")
    check_text(game, "Mine status and costs")
    game.press("a", "MINE")
    check_text(game, "Mine status Nine Bells", "Mine till $28", "Unpaid bills $0", "Field payroll $8",
               "Expense line $8", "Cash above the line $20", "House cash $27", "Warehouse Ichor 2",
               "Ore reserve 55 at shift 2", "This rock is still underground.",
               "Status Open", "Steward Inez Shaw", "Equipment offline?")

    expense = focus_link(game, "Expense line $8")
    expense_focus = game.capture_scene("expense-link", "MINE")
    open_note(game, expense, "expense-line", "Expense line")
    check_text(game, "unpaid bills plus the next field payroll", "Two hands cost $8.",
               "With $3 in mine debt, the line is at $11.")
    return_to(game, "expense-link-restored", "MINE", expense_focus)

    cost = focus_link(game, "Field order costs")
    cost_focus = game.capture_scene("status", "MINE")
    open_note(game, cost, None, "Field order costs")
    assert game.u("leaf") == 0 and game.u("bar"), game.dump()
    check_text(game, "A tunnel cut starts at $2", "Rows 8 to 15 add nothing",
               "Add $1 for each full eight rows below row 8")

    depth = focus_link(game, "Depth is the cursor row")
    depth_focus = game.capture_scene("field-price", "MANUAL")
    open_note(game, depth, "depth", "Depth")
    check_text(game, "top is row 0, the surface is row 4", "rows 8 to 15 has no extra depth cost",
               "Rows 16 to 23 add $1 and rows 24 to 31 add $2")
    return_to(game, "depth-link-restored", "MANUAL", depth_focus)

    # One press per remaining link, then one more to go to the worked examples.
    for _ in range(game.u("choices") - game.u("cursor")):
        game.press("down", "MANUAL")
    assert game.u("ref") == cost and game.u("leaf") == 1 and game.u("bar"), game.dump()
    check_text(game, "At X12 on row 8, a tunnel costs $2", "At X13 on row 16",
               "depth and shaft distance each add $1, so it costs $4",
               "cash left in the till with the expense line before you sign")

    distance = focus_link(game, "Shaft distance is how many")
    # Enter from the link inside the worked example so Back must restore
    # a non-default focus on the scrolled page.
    links = [i for i, option in enumerate(game.options()) if option == (E["PG_MANUAL"], distance)]
    assert len(links) == 2, game.dump()
    for _ in range(links[1] - links[0]):
        game.press("down", "MANUAL")
    assert game.u("cursor") == links[1], game.dump()
    distance_focus = game.capture_scene("worked-price", "MANUAL")
    open_note(game, distance, "distance", "Shaft distance")
    check_text(game, "X7 and X13 are both three columns away", "X11 or X12 adds nothing",
               "X13 or X14 adds $1 and X15 or X16 adds $2")
    return_to(game, "distance-link-restored", "MANUAL", distance_focus)
    return_to(game, "cost-link-restored", "MINE", cost_focus)
    offline = focus_link(game, "Equipment offline?")
    off_focus = game.capture_scene("equipment-link", "MINE")
    open_note(game, offline, "equipment-offline", "Equipment offline")
    check_text(game, "A cross means the machine is broken.", "Two upright bars mean work has stopped.")
    return_to(game, "equipment-link-restored", "MINE", off_focus)
    return_to(game, "mine-menu-restored", "MINE", holding, animated=True)
    game.assert_frozen(before, since)
    return dict(before=before, after=game.freeze(), calls=game.effects[since:])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path, help="Linked Hours ROM with its adjacent .noi file")
    parser.add_argument("--out", required=True, type=Path, help="Destination for report.json and native LCD PNGs")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with Python assertions enabled")
    rom = args.rom.resolve()
    symbols = rom.with_suffix(".noi")
    if not rom.is_file() or not symbols.is_file():
        parser.error("The ROM needs its matching adjacent .noi file")

    journal = JOURNAL.read_bytes()
    report = dict(rom_sha256=digest(rom.read_bytes()), symbols_sha256=digest(symbols.read_bytes()),
                  journal=str(JOURNAL.relative_to(ROOT)), journal_sha256=digest(journal), views={})
    for view in VIEWS:
        game = Detour(args.out / view, journal, rom)
        result = report["views"][view] = {}
        try:
            game.boot(view)
            result.update(status_route(game))
        except AssertionError as error:
            result.update(failure=str(error) or repr(game.dump()))
            game.p.screen.image.save(game.out / "failure.png")
        finally:
            battery = BytesIO()
            game.p.stop(save=True, ram_file=battery)
            result.update(inputs=game.inputs, scenes=game.scenes, battery_sha256=digest(battery.getvalue()),
                          battery_unchanged=battery.getvalue() == journal)
        result["passed"] = "failure" not in result and result["battery_unchanged"]
        print(f'{"PASS" if result["passed"] else "FAIL"} {view}', flush=True)

    report["passed"] = all(result["passed"] for result in report["views"].values())
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
