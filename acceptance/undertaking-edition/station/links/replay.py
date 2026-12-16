#!/usr/bin/env python3
"""Follow native railway definitions and verify that Back restores the reading."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from replay import (
    CITY, EDGE, E, JOURNAL, RELAY, STATION, Run, back_from_plot, check_text,
    choose, economic, open_plot, quote, station,
)
from sweep import READING, hover, name, press, read_state

RAIL = "Regional rail lines"
ROUTES = "Routes"
WRONG_RAIL_TOPICS = {"Mine track", "Shaft lift"}


def capture(game, label):
    game.advance(2)
    game.check()
    game.capture(label)
    return f"{label}.png"


def read_links(game, surface, expected, rail_context=True):
    """Activate every linked term, including those on continuation pages."""
    records = []
    issues = []
    chapter = 0
    while True:
        reading = read_state(game)
        assert reading["paint"] == READING, reading
        links_by_row = {}
        for index, (op, ref) in enumerate(game.options()):
            assert op == E["PG_MANUAL"], reading
            row_index = game.u("row", index)
            row = reading["lines"][row_index]
            occurrence = links_by_row.get(row_index, 0) + 1
            links_by_row[row_index] = occurrence
            term = row.split("\ufffd")[occurrence].strip()
            assert hover(game, index), (surface, index, game.dump())
            position = read_state(game)
            balance = economic(game)
            identifier = f"{surface}-{chapter + 1:02d}-{index + 1:02d}"
            selected = any(term.casefold().startswith(label.casefold()) for label in expected)
            selected |= rail_context and term.casefold().startswith(("lift", "track"))
            origin = capture(game, identifier) if selected else None
            game.key("a", "MANUAL")
            assert game.u("ref") == ref, game.dump()
            destination = game.lines()[1].strip()
            assert destination, game.dump()
            definition = capture(game, f"{identifier}-definition") if selected else None
            game.back()
            assert read_state(game) == position, (surface, term, position, read_state(game))
            assert economic(game) == balance, (surface, term, "Changed the unsigned railway")
            records.append(dict(term=term, row=row, destination=destination, reference=ref,
                                chapter=chapter + 1, restored=True))
            if selected:
                records[-1].update(screenshot=origin, definition_screenshot=definition)
            if rail_context and destination in WRONG_RAIL_TOPICS:
                issues.append(f"{surface}: {term!r} opened {destination}")
        if not reading["reading_more"]:
            break
        if game.options():
            assert hover(game, len(game.options()) - 1), (surface, game.dump())
        press(game, "down")
        chapter += 1
        assert chapter < 16 and read_state(game)["details"] != reading["details"], (
            surface, game.dump())
    for label, target in expected.items():
        matches = [link["destination"] for link in records
                   if link["term"].casefold().startswith(label.casefold())]
        if not matches or any(found != target for found in matches):
            issues.append(f"{surface}: expected {label!r} to open {target}, saw {matches}")
    return dict(links=records, issues=issues)


def reading_from_list(game, page, surface, expected, rail_context=True):
    choose(game, "OP_READ", target=page)
    packet = read_links(game, surface, expected, rail_context)
    game.back(page)
    return packet


def keep_track(game, return_page, source, issues):
    default = read_state(game)["options"][game.u("cursor")][-1]
    screenshot = capture(game, f"{source}-open")
    stayed_signed = False
    if default == "Keep track" and game.options()[game.u("cursor")] == (E["OP_BACK"], 0):
        game.key("a", return_page)
        stayed_signed = True
    else:
        issues.append(f"{source}: removal petition opened on {default!r}")
        game.back(return_page)
    return dict(default=default, kept_with_a=stayed_signed, screenshot=screenshot)


def timetable(game, start, return_page, source, readings, issues, signed=False):
    choose(game, "PG_LINES", start, "LINES")
    readings[f"{source}-timetable"] = reading_from_list(
        game, "LINES", f"{source}-timetable", {"shift": "Shift clock"})
    game.tab(1)
    assert game.u("leaves") == 3, game.dump()
    for leaf in range(game.u("leaves")):
        game.leaf(leaf)
        surface = f"{source}-stations-{leaf + 1}"
        readings[surface] = reading_from_list(
            game, "LINES", surface, {"Train": ROUTES, "lift track": RAIL})
        assert game.u("tab") == 1 and game.u("leaf") == leaf, game.dump()
    removal = None
    if signed:
        game.tab(0)
        game.tab(1)
        game.highlight("PG_LINK", EDGE)
        position = read_state(game)
        balance = economic(game)
        game.key("a", "LINK")
        assert game.u("ref") == EDGE and game.u("tab") == 0, game.dump()
        check_text(game, "One third back +$6")
        removal = keep_track(game, "LINES", f"{source}-timetable-removal", issues)
        assert read_state(game) == position and economic(game) == balance, game.dump()
    game.back(return_page)
    return removal


def native(rom, out, battery):
    game = Run(out, battery, rom=rom)
    readings = {}
    issues = []
    try:
        game.key("start", "RESUME")
        game.key("a", "TOWN")
        station(game)
        readings["station-railway"] = reading_from_list(
            game, STATION, "station-railway", {"Rail routes": ROUTES, "Freight tenders": "Tender"})
        game.tab(1)
        readings["station-research"] = reading_from_list(
            game, STATION, "station-research", {"fast carts": "Mine track"}, rail_context=False)
        game.tab(0)
        timetable(game, CITY, STATION, "central", readings, issues)

        unsigned = economic(game)
        open_plot(game, 20)
        quote(game, 20)
        game.tab(1)
        if read_state(game)["paint"] == READING:
            readings["build-routes"] = read_links(
                game, "build-routes", {"Cheapest new link": RAIL})
        else:
            readings["build-routes"] = reading_from_list(
                game, "LINK", "build-routes", {"Cheapest new link": RAIL})
        game.tab(2)
        readings["build-costs"] = read_links(game, "build-costs", {
            "Rail 2 hexes": RAIL, "Stations": RAIL, "New track": RAIL, "Train": ROUTES,
        })
        game.tab(0)
        assert economic(game) == unsigned
        choose(game, E["OP_ACTION"] + E["ACT_CONNECT"], EDGE, "WORLD")
        signed = economic(game)
        assert signed["lines"] == signed["fares"] == 1
        assert game.r("act_cost") == 20

        press(game, "a")
        assert name(game) == "REGION", game.dump()
        region = game.page
        region_screenshot = capture(game, "regional-relay")
        choose(game, "PG_RIDE", game.r("posts", RELAY), "RIDE")
        game.tab(1)
        readings["regional-journey"] = read_links(game, "regional-journey", {"Train": ROUTES})
        game.back(region)
        timetable_removal = timetable(game, RELAY, region, "regional", readings, issues, signed=True)
        game.back("WORLD")
        back_from_plot(game)
        assert economic(game) == signed

        open_plot(game, 6, lift=True)
        quote(game, 6, lift=True)
        map_removal = keep_track(game, "WORLD", "removal", issues)
        assert game.r("focus") == game.r("posts", RELAY) and game.u("anchor") == CITY
        assert economic(game) == signed
        map_removal["return_screenshot"] = capture(game, "removal-return")
        quote(game, 6, lift=True)
        game.tab(1)
        if read_state(game)["paint"] == READING:
            readings["removal-routes"] = read_links(game, "removal-routes", {
                "Lift this line": RAIL, "train after removal": ROUTES,
            })
        else:
            readings["removal-routes"] = reading_from_list(game, "LINK", "removal-routes", {
                "Lift this line": RAIL, "train after removal": ROUTES,
            })
        game.tab(2)
        readings["removal-costs"] = read_links(game, "removal-costs", {
            "Rail 2 hexes": RAIL, "Stations": RAIL, "Train": ROUTES,
        })
        game.tab(0)
        assert economic(game) == signed
        check_text(game, "Lift track")
        game.back("WORLD")
        assert economic(game) == signed and game.u("anchor") == CITY
        for result in readings.values():
            issues.extend(result["issues"])
        return dict(readings=readings, issues=issues, captures=game.captures,
                    regional_relay=region_screenshot,
                    removal=dict(map=map_removal, timetable=timetable_removal))
    finally:
        game.p.stop(save=False)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path, help="ROM with adjacent .noi symbols")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Keep Python assertions enabled")
    if not (args.rom.is_file() and args.rom.with_suffix(".noi").is_file()):
        parser.error("Supply a linked ROM and its adjacent .noi symbols")
    args.out.mkdir(parents=True, exist_ok=True)
    battery = JOURNAL.read_bytes()
    result = native(args.rom, args.out, battery)
    report = dict(rom_sha256=sha256(args.rom.read_bytes()).hexdigest(),
                  journal_sha256=sha256(battery).hexdigest(), pyboy=version("pyboy"),
                  passed=not result["issues"], **result)
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for issue in result["issues"]:
        print(f"FAIL {issue}")
    if result["issues"]:
        return 1
    print("PASS native railway definitions, reading returns and Keep track default")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
