#!/usr/bin/env python3
"""Verify both map action sheets on the native CGB cartridge."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "mine/campaign"), str(ROOT / "mine/tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"

from playtest import ATLAS, E, PAGES, Run, TABLE

EARLY = ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints/four-ore-sold.sav"
CIVIC = ROOT / "acceptance/undertaking-hours/release/journals/undertaking-public-council.sav"
WELL, CENTRAL = 58, 84
CITY, NONE = E["CITY"], E["NONE"]
TOWN_MENU = PAGES[E.get("PG_OVERVIEW", E["PG_CLAUSE"])]
REGION_MENU = PAGES[E.get("PG_REGION", E["PG_TERMS"])]
WELL_PAGE = PAGES[E.get("PG_WELL", E["PG_HOURS_RECEIPT"])]
STATION_PAGE = PAGES[E.get("PG_STATION", E["PG_CALL"])]
LANDMARKS = ["WARD"] * 4 + ["MARKET", "COUNCIL", "LAB", "BANK", "CLUB"]
CITY_LOCAL = {E["PG_" + p] for p in LANDMARKS + ["BLOCK", "PRECINCT", "MILL", "FINANCE", "PRIVILEGE"]}
CITY_LOCAL -= {E["PG_MARKET"]}  # Exchange prices are public.
REGION_LOCAL = {E["PG_" + p] for p in ("LAND", "MINE", "WORKS", "UPKEEP", "CHAPEL", "MOUNT", "WILD", "RANGE")}


class MapRun(Run):
    controlled = False

    def advance(self, frames):
        if not self.controlled:
            return super().advance(frames)
        self.p.tick(frames, False, False)
        self.min_sp = min(self.min_sp, self.p.register_file.SP)
        assert self.min_sp >= self.stack_floor

    def key(self, button, expected=None, allow_error=False):
        super().key(button, allow_error=allow_error)
        if expected and self.page == "HOURS_REVIEW" and self.page != expected:
            super().key("b", expected)
        elif expected:
            self.check(expected)

    def write(self, record, symbol, field, value, index=0):
        offset, width = TABLE[record][field]
        address = self.s[symbol] + offset + index * width
        self.m[2, address:address + width] = value.to_bytes(width, "little")

    def set_point(self, page, cell):
        if page == "TOWN":
            self.write("Album", "_album", "city", cell)
        else:
            self.write("Realm", "_realm", "focus", cell)

    def economy(self):
        fields = ("turn", "cash", "receipts", "expenses", "debt", "rng", "home", "where", "active", "travelling")
        return tuple(self.r(name) for name in fields) + tuple(self.r("inventory", i) for i in range(E["GOODS"]))

    def view(self):
        return (self.page, self.u("city") if self.page == "TOWN" else self.r("focus"),
                self.u("overlay"), self.u("anchor"), self.u("depth"))

    def context(self, page, cell, expected):
        assert self.page == page and self.view()[1] == cell, self.dump()
        self.key("a", expected)
        assert (self.u("ref"), self.u("cursor"), self.u("tabs"), self.u("leaves")) == (cell, 0, 1, 1), self.dump()
        options = self.options()
        assert 1 <= len(options) <= 7 and len(options) == len(set(options)), self.dump()
        assert all(op < E["OP_ACTION"] for op, _ in options), self.dump()
        assert self.u("start") == (5 if len(options) <= 5 else 0), self.dump()
        return options

    def core_map(self, name):
        self.desk()
        self.nav(name)

    def title(self):
        return self.lines()[5]


def open_journal(game):
    game.key("a", "RESUME")
    game.pick("OP_LOAD")


def city_fixture(game, report):
    assert game.r("where") == CITY
    game.core_map("TOWN")
    game.overlay()
    opening = game.economy()
    for office, page in enumerate(LANDMARKS):
        cell = game.address(office)
        game.point(cell, town=True)
        view = game.view()
        first = game.context("TOWN", cell, TOWN_MENU)[0]
        assert first == (E["PG_" + page], office if office < 4 else 0), game.dump()
        if office in (0, 5):
            game.capture("city-" + page.lower() + "-actions")
        if office == 0:
            game.nav("MILL", office)
            game.back(TOWN_MENU)
            assert game.u("cursor") == 1 and game.u("ref") == cell, game.dump()
            game.key("up", TOWN_MENU)
        game.key("a", page)
        game.back(TOWN_MENU)
        assert game.u("ref") == cell and game.u("cursor") == 0, game.dump()
        game.back("TOWN")
        assert game.view() == view and game.economy() == opening, game.dump()
    for name, cell, page in (("well", WELL, WELL_PAGE), ("central-station", CENTRAL, STATION_PAGE)):
        game.point(cell, town=True)
        view = game.view()
        assert name.replace("-", " ").replace("well", "saint's well") in game.lines()[14].lower(), game.dump()
        game.key("a", page)
        game.capture("city-" + name)
        game.back("TOWN")
        assert game.view() == view and game.economy() == opening, game.dump()
    game.key("select", "DESK")
    game.nav("ADDRESSES")
    for cell in (WELL, CENTRAL):
        game.pick("OP_LOCATE", cell, "TOWN")
        assert game.u("city") == cell, game.dump()
        game.back("ADDRESSES")
    report["native_local_city"] = {"landmarks": len(LANDMARKS), "new_venues": 2, "locators": 2}


def city_away(game, report):
    assert game.r("where") != CITY
    game.core_map("TOWN")
    game.point(game.address(5), town=True)
    game.overlay()
    view, opening = game.view(), game.economy()
    options = game.context("TOWN", view[1], TOWN_MENU)
    assert options[0] == (E["OP_TOWN"], 0) and (E["PG_VOTES"], 0) in options, game.dump()
    game.capture("away-council-actions")
    game.nav("VOTES")
    assert "Filed" in " ".join(game.lines()), game.dump()
    game.back(TOWN_MENU)
    assert game.u("cursor") == 1 and game.u("ref") == view[1], game.dump()
    game.pick("OP_TOWN", target="RIDE")
    game.capture("away-council-journey")
    assert game.u("ref") == game.station(CITY) and game.economy() == opening, game.dump()
    game.tab(1)
    assert game.economy() == opening, game.dump()
    game.back(TOWN_MENU)
    game.back("TOWN")
    assert game.view() == view and game.economy() == opening, game.dump()
    exchange = game.address(4)
    game.point(exchange, town=True)
    game.context("TOWN", exchange, TOWN_MENU)
    game.nav("MARKET", 0)
    game.nav("GOOD", E["CINDER"])
    assert not any(op >= E["OP_ACTION"] for op, _ in game.options()), game.dump()
    game.back("MARKET")
    game.back(TOWN_MENU)
    game.back("TOWN")
    game.point(WELL, town=True)
    options = game.context("TOWN", WELL, TOWN_MENU)
    assert options[:3] == [(E["OP_TOWN"], 0), (E["PG_CASES"], 0), (E["PG_TREASURY"], 0)], game.dump()
    game.back("TOWN")
    game.point(CENTRAL, town=True)
    options = game.context("TOWN", CENTRAL, TOWN_MENU)
    assert options[:3] == [(E["OP_TOWN"], 0), (E["PG_LINES"], NONE), (E["PG_SCIENCE"], 0)], game.dump()
    game.back("TOWN")
    assert game.economy() == opening
    report["native_away_city"] = {"council": view[1], "lens": view[2], "well": WELL, "central_station": CENTRAL}


def city_arrival(game, report, cell):
    game.core_map("TOWN")
    game.point(cell, town=True)
    opening = game.economy()
    game.context("TOWN", cell, TOWN_MENU)
    if cell == CENTRAL:
        page = STATION_PAGE
        game.pick("PG_SCIENCE", 0, page)
        assert game.u("tab") == 1, game.dump()
        game.capture("remote-station-research")
    else:
        page = WELL_PAGE
        game.nav("CASES", 0)
        game.capture("remote-casebook")
    game.back(TOWN_MENU)
    game.pick("OP_TOWN", target="RIDE")
    assert game.economy() == opening, game.dump()
    game.act("TRAVEL", game.station(CITY))
    if game.page == "HOURS_REVIEW":
        game.back("TOWN")
    game.check("TOWN")
    assert game.r("where") == CITY and game.u("city") == cell and game.r("turn") > opening[0], game.dump()
    game.key("a", page)
    game.capture("visit-after-arrival")
    report.setdefault("native_city_arrivals", []).append({"cell": cell, "shifts": game.r("turn") - opening[0]})


def region_fixture(game, report):
    game.core_map("WORLD")
    origin, opening = game.r("home"), game.economy()
    assert game.view()[1] == origin
    game.context("WORLD", origin, REGION_MENU)
    assert game.options()[0] == (E["PG_MINE"], game.r("where")), game.dump()
    game.capture("current-mine-actions")
    game.key("a", "MINE")
    game.back(REGION_MENU)
    game.back("WORLD")
    assert game.economy() == opening

    other = next(i for i in range(E["PITS"]) if not game.lease(i, "owned"))
    other_hex = game.station(other)
    game.point(other_hex)
    game.overlay()
    view = game.view()
    game.context("WORLD", other_hex, REGION_MENU)
    assert game.options()[0] == (E["PG_RIDE"], other_hex), game.dump()
    game.capture("remote-lease-actions")
    game.pick("OP_PLAN", other, "WORLD")
    assert game.view()[1:4] == (other_hex, view[2], other), game.dump()
    game.key("a", "WORLD")  # The origin of the proposal is not a valid endpoint.
    assert game.view()[1:4] == (other_hex, view[2], other), game.dump()
    next_hex = game.station(CITY)
    game.point(next_hex)
    plan = game.view()
    game.key("a", "LINK")
    lo, hi = sorted((other, CITY))
    assert game.u("ref") == hi * (hi - 1) // 2 + lo, game.dump()
    game.capture("regional-rail-petition")
    game.back("WORLD")
    assert game.view() == plan and game.economy() == opening, game.dump()
    game.back("WORLD")
    assert game.u("anchor") == NONE and game.r("focus") == next_hex, game.dump()

    game.point(other_hex)
    game.context("WORLD", other_hex, REGION_MENU)
    game.key("a", "RIDE")
    game.tab(1)
    game.tab(0)
    assert game.economy() == opening
    game.act("TRAVEL", other_hex)
    if game.page == "HOURS_REVIEW":
        game.back("LAND")
    assert game.page == "LAND" and game.r("where") == other and game.r("turn") > opening[0], game.dump()
    assert not game.lease(other, "owned"), game.dump()
    game.core_map("WORLD")
    assert game.r("focus") == other_hex
    game.context("WORLD", other_hex, REGION_MENU)
    assert game.options()[0] == (E["PG_LAND"], other), game.dump()
    game.key("a", "LAND")
    lease_open = game.economy()
    game.pick(E["OP_REVIEW"] + E["ACT_BUY"], other, "CONFIRM")
    game.capture("local-lease-terms")
    game.back("LAND")
    assert game.economy() == lease_open and not game.lease(other, "owned"), game.dump()

    game.core_map("WORLD")
    named = {game.station(i) for i in range(E["STATIONS"])}
    wild = next(h for h in range(E["HEXES"], E["ATLAS_SIZE"]) if h not in named and 1 < ATLAS[h][0] < 7)
    game.point(wild)
    game.context("WORLD", wild, REGION_MENU)
    assert game.options() == [(E["PG_RIDE"], wild)], game.dump()
    game.key("a", "RIDE")
    game.act("TRAVEL", wild)
    if game.page == "HOURS_REVIEW":
        game.back("RANGE")
    assert game.page == "RANGE" and game.r("home") == wild and game.r("where") == NONE, game.dump()
    game.core_map("WORLD")
    game.context("WORLD", wild, REGION_MENU)
    assert game.options()[0] == (E["PG_RANGE"], wild), game.dump()
    game.capture("wild-country-actions")
    game.key("a", "RANGE")

    outer = E["PLACES"]
    outer_hex = game.station(outer)
    game.core_map("WORLD")
    game.point(outer_hex)
    game.context("WORLD", outer_hex, REGION_MENU)
    assert game.options()[0] == (E["PG_RIDE"], outer_hex), game.dump()
    game.key("a", "RIDE")
    game.act("TRAVEL", outer_hex)
    if game.page == "HOURS_REVIEW":
        game.back("RANGE")
    game.check("RANGE")
    game.core_map("WORLD")
    game.context("WORLD", outer_hex, REGION_MENU)
    assert game.options()[0] == (E["PG_RANGE"], outer_hex), game.dump()
    game.key("a", "RANGE")
    game.act("EXPLORE", outer_hex)
    game.core_map("WORLD")
    measured = game.economy()
    game.context("WORLD", outer_hex, REGION_MENU)
    assert game.options()[0] == (E["PG_SERVICE"], outer), game.dump()
    game.key("a", "SERVICE")
    game.pick(E["OP_REVIEW"] + E["ACT_CHARTER"], outer, "CONFIRM")
    game.capture("local-charter-terms")
    game.back("SERVICE")
    assert game.economy() == measured, game.dump()
    report["native_region"] = {"current_mine": origin, "rail_origin": other, "rail_endpoint": CITY,
                               "unsigned_lease": other_hex, "wild_country": wild, "unsigned_charter": outer_hex}


def matrix(game, local, report):
    game.controlled = True
    coverage = Counter()
    opening = game.economy()
    game.core_map("TOWN")
    seats = {game.address(office): office for office in range(9)}
    stage = game.r("city_stage")
    owned_example = None
    if local:
        game.write("Realm", "_realm", "city_stage", 0)
    for lens in (0, 1):
        game.write("Album", "_album", "overlay", lens)
        for cell in range(E["TOWN_SIZE"]):
            game.set_point("TOWN", cell)
            view = game.view()
            if local and cell in (WELL, CENTRAL):
                game.key("a", WELL_PAGE if cell == WELL else STATION_PAGE)
                game.back("TOWN")
                assert game.view() == view, game.dump()
                coverage["town-direct-venue"] += 1
                continue
            options = game.context("TOWN", cell, TOWN_MENU)
            row, col = divmod(cell, E["TOWN_COLS"])
            assert game.title().startswith(f"{chr(65 + row)}{col + 1} "), game.dump()
            if local:
                office = seats.get(cell)
                expected = (E["PG_BLOCK"], cell) if office is None else (
                    E["PG_" + LANDMARKS[office]], office if office < 4 else 0)
                assert options[0] == expected, game.dump()
                status = game.lines()[6]
                coverage[status] += 1
                if office is None and status == "Unclaimed block" and game.title().endswith("Avenue"):
                    ward = next(ref for op, ref in options if op == E["PG_PRECINCT"])
                    if game.lease(E["DISTRICT"] + ward, "owned") and game.r("votes", ward):
                        owned_example = cell, ward
            else:
                assert options[0] == (E["OP_TOWN"], 0), game.dump()
                assert not any(op in CITY_LOCAL for op, _ in options), game.dump()
                coverage["town-away"] += 1
            game.back("TOWN")
            assert game.view() == view and game.economy() == opening, game.dump()
    if local:
        assert all(coverage[label] for label in ("Undrained marsh", "Canal   No lot", "Unclaimed block")), coverage
        assert owned_example is not None, coverage
        cell, ward = owned_example
        byte, bit = divmod(cell, 8)
        old = game.r("blocks", byte)
        lots = game.r("city_data", ward)
        game.write("Realm", "_realm", "blocks", old | (1 << bit), byte)
        game.write("Realm", "_realm", "city_data", lots + 1, ward)
        game.set_point("TOWN", cell)
        game.context("TOWN", cell, TOWN_MENU)
        assert game.options()[0] == (E["PG_BLOCK"], cell), game.dump()
        assert game.lines()[6] in ("House block", "Block rents halted"), game.dump()
        game.key("a", "BLOCK")
        assert game.u("ref") == cell and game.economy() == opening, game.dump()
        game.back(TOWN_MENU)
        game.back("TOWN")
        game.write("Realm", "_realm", "blocks", old, byte)
        game.write("Realm", "_realm", "city_data", lots, ward)
        game.write("Realm", "_realm", "city_stage", stage)
        coverage["owned-avenue"] += 1
    if not local:
        game.core_map("WORLD")
        station_at = {game.station(i): i for i in range(E["STATIONS"])}
        home = game.r("home")
        for lens in (0, 1):
            game.write("Album", "_album", "overlay", lens)
            for cell in range(E["ATLAS_SIZE"]):
                game.set_point("WORLD", cell)
                view = game.view()
                options = game.context("WORLD", cell, REGION_MENU)
                if cell != home:
                    assert options[0] == (E["PG_RIDE"], cell), game.dump()
                    assert not any(op in REGION_LOCAL for op, _ in options), game.dump()
                if cell in station_at:
                    stop = station_at[cell]
                    assert (E["OP_PLAN"], stop) in options and (E["PG_LINES"], stop) in options, game.dump()
                else:
                    assert options == [(E["PG_RIDE"], cell)], game.dump()
                game.back("WORLD")
                assert game.view() == view and game.economy() == opening, game.dump()
                coverage["region-station" if cell in station_at else "region-country"] += 1
    report["controlled_city_local" if local else "controlled_away"] = dict(coverage)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--skip-matrix", action="store_true", help="run only native navigation witnesses")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    report = {"rom_sha256": sha256(args.rom.read_bytes()).hexdigest(), "pyboy": version("pyboy")}
    routes = (("city-visit", CIVIC, city_fixture, True), ("away", EARLY, city_away, False),
              ("station-arrival", EARLY, lambda game, report: city_arrival(game, report, CENTRAL), None),
              ("well-arrival", EARLY, lambda game, report: city_arrival(game, report, WELL), None),
              ("region", EARLY, region_fixture, None))
    try:
        for label, journal, replay, local in routes:
            game = MapRun(args.out / label, journal.read_bytes(), rom=args.rom)
            try:
                open_journal(game)
                replay(game, report)
                report[label] = {"screenshots": game.captures, "pad": list(game.buttons)}
                if not args.skip_matrix and local is not None:
                    matrix(game, local, report)
            finally:
                game.p.stop(save=False)
        report["verdict"] = "pass"
    except (AssertionError, RuntimeError) as error:
        report.update(verdict="fail", error=str(error))
        raise
    finally:
        (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
