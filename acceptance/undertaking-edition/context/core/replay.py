#!/usr/bin/env python3
"""Check the cartridge's Core rows, destinations and return points with pad input."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
from runpy import run_path

import sys
import traceback

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "mine/campaign"), str(ROOT / "mine/tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

from playtest import E, PAGES, SIZE, TABLE, Run, intro

spec = spec_from_file_location("opening_story", ROOT / "acceptance/undertaking-edition/opening/story/replay.py")
opening = module_from_spec(spec)
spec.loader.exec_module(opening)

CHECKPOINTS = ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints"
LOCAL = CHECKPOINTS / "two-quiet-watches.sav"
STAFF = CHECKPOINTS / "a-spare-hand.sav"
CITY = ROOT / "acceptance/undertaking-hours/release/journals/undertaking-public-council.sav"
PIT_BOOK = "HELP"
PIT = "PIT"
CREDIT = "CREDIT"
OPENING_STORY = opening.OpeningStory
STAMP_PIXELS = run_path(str(ROOT / "acceptance/undertaking-edition/title/replay.py"))["stamp_pixels"]
# MenuCanvas stores six 20-byte tab labels after the two 40-byte title buffers.
VIEW_TABS = 4 * 18 + 3 * 12 + 2 * 40

# This contract is handwritten independently of the Core page builder.
# The number following a row is the book reference, not the row's position.
TABS = {
    "Go": (
        ("House", "CABINET", 0),
        ("Holdings", "TITLES", 0),
        ("City", "TOWN", 0),
        ("Region", "WORLD", 0),
        ("Mine books", PIT, "MINE"),
        ("Street directory", "ADDRESSES", 0),
    ),
    "Staff": (
        ("Company roster", "OFFICERS", 0),
        ("Hiring hall", "CANDIDATES", 0),
        ("House rules", "OFFICE", E["NONE"]),
        ("Works", "POST", 0),
        ("Purse", "POST", 1),
        ("Envoy", "POST", 2),
        ("Lanterns", "POST", 3),
        ("Regent", "POST", 4),
        ("[i] What officers do", "MANUAL", 13),
    ),
    "Work": (
        ("Run shifts and paid jobs", "SHIFT", 0),
        ("Patents and research", "SCIENCE", 0),
        ("Mine works", PIT, "WORKS"),
        ("Crew and stations", PIT, "CREWS"),
        ("Coal orders", PIT, "SUPPLY"),
        ("Plans and budget", PIT, "PLANS"),
        ("Service and patrols", PIT, "UPKEEP"),
        ("Railway network", "LINES", E["NONE"]),
        ("Charters", "ROLL", 0),
    ),
    "Trade": (
        ("Exchange and prices", "MARKET", 0),
        ("Market forecast", "HOURS_MARKET", "industry"),
        ("Warehouse", "BAG", 0),
        ("Workshop recipes", "RECIPES", E["GLASS"]),
        ("Freight office", "PORT", E["NONE"]),
        ("Freight tenders", "TENDERS", 0),
        ("Letters of credit", CREDIT, 0),
    ),
    "Guide": (
        ("Journal and options", "GUIDE", 0),
        ("[i] Controller guide", "MANUAL", 229),
        ("[i] Definitions", "MANUAL", E["NONE"]),
        ("Illustrated Codex", "CODEX", 0),
        ("Tutorials", "TUTOR", 0),
    ),
}

# Pre-repair row destinations. Foreground ledger visits return to the
# underlying story room, whereas a loan quote must survive all other detours.
OPENING_LESSONS = {
    "Holdings": 21,
    "City": 3,
    "Region": 19,
    "Mine books": 12,
    "Street directory": 3,
    "Company roster": 17,
    "Hiring hall": 17,
    "House rules": 17,
    "Works": 17,
    "Purse": 17,
    "Envoy": 17,
    "Lanterns": 17,
    "Regent": 17,
    "Run shifts and paid jobs": 13,
    "Patents and research": 37,
    "Mine works": 12,
    "Crew and stations": 12,
    "Coal orders": 12,
    "Plans and budget": 12,
    "Service and patrols": 18,
    "Railway network": 24,
    "Charters": 23,
    "Exchange and prices": 33,
    "Market forecast": 33,
    "Warehouse": 33,
    "Workshop recipes": 34,
    "Freight office": 10,
    "Freight tenders": 10,
    "Letters of credit": 5,
}
EFFECTS = ("_campaign_act", "_campaign_save", "_campaign_next", "_campaign_tick",
           "_sim_tick", "_sim_tick_with_services", "_sim_tick_with_utilities")


def digest(value):
    return sha256(value).hexdigest()


def offset(record, field):
    return TABLE[record][field][0]


def mnemonic(op):
    if op in PAGES:
        return PAGES[op]
    return next((key for key, value in E.items() if key.startswith("OP_") and value == op), str(op))


def labelled(game):
    lines = game.lines()
    return [(game.u("row", index), lines[game.u("row", index)], op, ref)
            for index, (op, ref) in enumerate(game.options())]


def state(game):
    page = PAGES[game.u("page")]
    item = game.options()[game.u("cursor")] if game.options() else None
    data = {key: game.u(key) for key in ("ref", "tab", "leaf", "cursor", "depth")}
    if page in ("WORLD", "TOWN"):
        data.update(anchor=game.u("anchor"), overlay=game.u("overlay"),
                    cell=game.r("focus") if page == "WORLD" else game.u("city"))
    if page == "CONFIRM":
        data.update(code=game.u("code"), arg=game.u("arg"), draft=game.u("draft"),
                    open_cash=game.u("open_cash"), has_bill=game.u("has_bill"))
    data.update(page=page, selected=item, listed=labelled(game),
                scroll=game.u("scroll"), text=game.lines())
    return data


def expected_row(game, row):
    label, command, ref = row
    where = game.r("where")
    if command == PIT:
        if game.r("ready") and where < E["PITS"] and game.lease(where, "owned"):
            return label, E["PG_" + ref], where
        return label, E["PG_" + PIT_BOOK], E["PG_" + ref]
    if command == CREDIT:
        return label, E["PG_FINANCE"] if where == E["CITY"] else E["OP_HOME"], ref
    if command == "POST":
        base = game.s["_realm"] + offset("Realm", "hours")
        seat = game.r("regent") if ref == 4 else game.read("Hours", base, "office", ref)
        filled = 0 < seat <= E["STAFF"] and game.agent(seat - 1, "hired") and game.agent(seat - 1, "dead") != E["DEAD"]
        caption = label + ("   " if filled else "   Vacant")
        if ref == 4:
            return caption, E["PG_POST"], E["CITY_COUNCIL"]
        return caption, E["PG_OFFICE"], 16 + ref
    if command == "CODEX":
        return label, E["OP_CODEX"], ref
    if command == "HOURS_MARKET":
        return label, E["PG_HOURS_MARKET"], game.r(ref)
    return label, E["PG_" + command], ref


def matrix(game, navigation, seen, shot_prefix=None):
    """Each row's label, logical position and action operands are checked on every visit."""
    assert game.u("page") == E["PG_DESK"] and game.u("tab") == 0, game.dump()
    for index, (name, rows) in enumerate(TABS.items()):
        if index:
            navigation("right", "DESK")
        assert game.u("tab") == index and game.u("tabs") == 5, game.dump()
        assert game.u("leaf") == 0 and game.u("leaves") == 1 and game.u("cursor") == 0, game.dump()
        caption = game.lines()[game.u("start")]
        wanted = "  ".join("[" + tab + "]" if tab == name else tab for tab in TABS)
        assert caption == wanted, (caption, wanted)
        tab_labels = game.s["_album"] + offset("Album", "printed") + VIEW_TABS
        painted = []
        for tab in range(game.u("tabs")):
            label_start = tab_labels + 20 * tab
            painted.append(bytes(game.m[2, label_start:label_start + 20]).split(b"\0")[0].decode("ascii"))
        assert painted == list(TABS), painted
        current = labelled(game)
        assert len(current) == len(rows), (name, current, rows)
        assert len({label for _, label, _, _ in current}) == len(rows), current
        assert len({(op, ref) for _, _, op, ref in current}) == len(rows), current
        assert all(op < E["OP_ACTION"] for _, _, op, _ in current), current
        for ordinal, (row, actual) in enumerate(zip(rows, current)):
            label, op, ref = expected_row(game, row)
            y, actual_label, actual_op, actual_ref = actual
            same_label = actual_label.startswith(label) if label.endswith("   ") else actual_label == label
            assert same_label and (y, actual_op, actual_ref) == (4 + ordinal, op, ref), (name, row, actual, op, ref)
        seen[name] = [{"line": y, "label": label, "operation": mnemonic(op), "arg": ref}
                      for y, label, op, ref in current]
        if shot_prefix:
            game.capture(shot_prefix + "-" + name.lower())


class Cartridge(Run):
    def __init__(self, out, ram, rom):
        super().__init__(out, ram, rom=rom)
        self.effects = []
        self.outcomes = {}
        self.matrices = {}
        self.returns = {}
        self.stable_checks = 0
        for symbol in EFFECTS:
            address = self.s[symbol]
            self.p.hook_register(address >> 16, address & 0xffff, self.note_effect, symbol)

    def note_effect(self, symbol):
        self.effects.append((self.p.frame_count, symbol))

    def boot(self, expected):
        self.key("a", "RESUME")
        self.pick("OP_LOAD", target=expected)

    def freeze(self):
        realm = self.s["_realm"]
        data = bytearray(self.m[2, realm:realm + SIZE["Realm"]])
        # Moving the Region cursor can update the browsed cell without moving the party.
        data[offset("Realm", "focus")] = 0
        base = realm + offset("Realm", "hours")
        return {
            "campaign": digest(data), "tip_bits": list(data[offset("Realm", "tutor"):offset("Realm", "outer")]),
            "turn": self.r("turn"), "quarter": self.read("Hours", base, "quarter"),
            "home": self.r("home"), "where": self.r("where"), "active": self.r("active"),
            "travel": self.r("travelling"), "house_cash": self.r("cash"),
            "pit_cash": self.state(intro.CASH), "pit_clock": self.state(intro.CLOCK),
            "signed_calls": len(self.effects),
        }

    def unchanged(self, before):
        after = self.freeze()
        assert after == before, ({key: (before[key], val) for key, val in after.items() if before[key] != val},
                                 self.dump())
        self.stable_checks += 1

    def focus_row(self, index, expected=None):
        for _ in range(12):
            row = self.u("cursor")
            if row == index:
                return
            self.key("up" if row > index else "down", expected or self.page)
        raise AssertionError((index, self.dump()))

    def core_matrix(self, label):
        previous = state(self)
        return_stack = self.s["_album"] + offset("Album", "back")
        duplicate = any(self.m[2, return_stack + 4 * frame] == E["PG_DESK"]
                        for frame in range(1, previous["depth"]))
        before = self.freeze()
        self.key("select", "DESK")
        seen = self.matrices[label] = {}
        tabs_on_lcd = label in {"mine-command", "city-present"}
        matrix(self, self.key, seen, label + "-core" if tabs_on_lcd else None)
        if not tabs_on_lcd:
            self.capture(label + "-core-guide")
        self.back(previous["page"])
        after = state(self)
        # A second Core visits the current subject without accumulating a ring of hubs.
        previous["depth"] -= duplicate
        assert previous == after, (label, previous, after)
        self.returns[label] = {key: after[key] for key in
                               ("page", "ref", "tab", "leaf", "cursor", "selected", "cell", "overlay", "anchor")
                               if key in after}
        self.returns[label]["duplicate_hub_pruned"] = duplicate
        self.unchanged(before)

    def open_core(self, tab_index, row_index):
        self.key("select", "DESK")
        self.tab(tab_index)
        self.focus_row(row_index, "DESK")

    def map_from_core(self, target):
        assert target in ("WORLD", "TOWN")
        self.desk()
        self.nav(target, 0)

def outcome_name(tab_name, label):
    return f"{tab_name.lower()}-{label.replace('[i] ', '').lower().replace(' ', '-')}"


def visit_core_commands(game):
    """Follow every named command twice across the two ready journals."""
    opener = state(game)
    before = game.freeze()
    for tab_index, (name, rows) in enumerate(TABS.items()):
        for row_index, row in enumerate(rows):
            game.open_core(tab_index, row_index)
            core = state(game)
            label, op, arg = expected_row(game, row)
            command, ref = row[1:]
            target = PAGES[op] if op in PAGES else {"CODEX": "CODEX", CREDIT: "RIDE"}[command]
            game.key("a", target)
            expected_ref = game.station(E["CITY"]) if op == E["OP_HOME"] else arg
            assert game.u("ref") == expected_ref, (label, expected_ref, game.dump())
            key = outcome_name(name, row[0])
            game.outcomes[key] = {"entry": [core["tab"], core["cursor"]], "page": target, "ref": expected_ref}
            if target == PIT_BOOK:
                visit_pit_choices(game, ref, key)
            if command == "POST":
                city_regent = ref == 4
                action = E["ACT_ASSIGN"] if city_regent else E["ACT_OFFICE"]
                role = E["CITY_COUNCIL"] if city_regent else ref
                reviews = [arg for op, arg in game.options() if op == E["OP_REVIEW"] + action]
                assert reviews and all(arg >> 4 == role for arg in reviews), (key, reviews, game.dump())
                game.outcomes[key]["appointment_targets"] = [arg & 15 for arg in reviews]
                appointment = next((arg for arg in reviews if arg & 15), None)
                if appointment is not None:
                    game.pick(E["OP_REVIEW"] + action, appointment, "CONFIRM")
                    assert (game.u("code"), game.u("arg")) == (action, appointment), game.dump()
                    game.back(target)
            if row[0] == "Letters of credit" and target == "RIDE":
                assert any("Saint Orra" in line for line in game.lines()), game.dump()
                assert not any(op > E["OP_REVIEW"] for op, _ in game.options()), game.dump()
            game.back("DESK")
            assert state(game) == core, (name, label, core, state(game))
            game.back(opener["page"])
            assert state(game) == opener, (name, label, opener, state(game))
            game.unchanged(before)


def visit_pit_choices(game, target, name):
    before = game.freeze()
    owned = [pit for pit in range(E["PITS"]) if game.lease(pit, "owned")]
    assert len(owned) >= 2, owned
    travel = target in ("MINE", "WORKS")
    options = [(E["PG_RIDE"], game.station(pit)) if travel else (E["PG_" + target], pit) for pit in owned]
    assert options == game.options(), (target, options, game.dump())
    instruction = "Visit to work in person" if travel else "Choose a mine"
    assert instruction in game.lines(), (target, game.lines())
    game.capture(name + "-pit-picker")
    destinations = []
    for i, (pit, (_, ref)) in enumerate(zip(owned, options)):
        game.focus_row(i, PIT_BOOK)
        picker = state(game)
        page = "RIDE" if travel else target
        game.key("a", page)
        assert game.u("ref") == ref, (page, pit, game.dump())
        destinations.append({"pit": pit, "page": page, "ref": ref})
        if target == "UPKEEP":
            game.tab(1)
            order = E["ACT_GUARD"] if game.find(E["OP_REVIEW"] + E["ACT_GUARD"], pit) is not None else E["ACT_UPGRADE"]
            review = E["OP_REVIEW"] + order
            if game.find(review, pit) is not None:
                game.pick(review, pit, "CONFIRM")
                assert game.find("OP_ACCEPT") is None, game.dump()
                assert any("Visit to place the order" in line for line in game.lines()), game.dump()
                game.capture(f"{name}-pit-{pit}-blocked-order")
                destinations[-1]["blocked_order"] = order
                game.back(page)
            game.tab(0)
        game.back(PIT_BOOK)
        assert state(game) == picker, (name, pit, picker, state(game))
        game.unchanged(before)
    game.outcomes[name]["pit_choices"] = destinations


def compare_destination(game, tab, index, map_origin, cell, op, ref):
    origin = state(game)
    before = game.freeze()
    game.open_core(tab, index)
    game.key("a", op)
    assert game.u("ref") == ref, (op, ref, game.dump())
    direct = game.page, game.u("ref"), game.u("tab"), game.u("leaf"), game.options()
    game.back("DESK")
    game.back(origin["page"])
    assert state(game) == origin, game.dump()
    game.map_from_core(map_origin)
    game.point(cell, town=map_origin == "TOWN")
    game.overlay()
    map_state = state(game)
    context = "CLAUSE" if map_origin == "TOWN" else "TERMS"
    game.key("a", context)
    game.pick("PG_" + op, ref, op)
    assert (game.page, game.u("ref"), game.u("tab"), game.u("leaf"), game.options()) == direct, game.dump()
    game.back(context)
    game.back(map_origin)
    assert state(game) == map_state, game.dump()
    game.back("DESK")
    game.back(origin["page"])
    assert state(game) == origin, game.dump()
    game.unchanged(before)
    outcome = game.outcomes[f"shared-{op.lower()}"] = {"map_cell": cell, "ref": ref, "linked": True}
    if op == "HOURS_MARKET":
        outcome["initial_good"] = game.r("industry")


def mine(game):
    game.boot("MINE")
    assert not game.r("tutor")
    game.core_matrix("mine-command")
    visit_core_commands(game)
    home = game.r("where")
    compare_destination(game, 0, 4, "WORLD", game.r("home"), "MINE", home)
    compare_destination(game, 3, 1, "TOWN", game.address(4), "HOURS_MARKET", game.r("industry"))
    for index, page in ((2, "WORKS"), (6, "UPKEEP")):
        compare_destination(game, 2, index, "WORLD", game.r("home"), page, home)

    game.map_from_core("WORLD")
    game.overlay()
    other = next(i for i in range(E["PITS"]) if game.lease(i, "owned") and i != home)
    game.point(game.station(other))
    game.core_matrix("region-distant-survey-lens")
    game.overlay()
    game.core_matrix("region-distant-place-lens")
    game.key("a", "TERMS")
    game.core_matrix("region-distant-action-sheet")
    game.back("WORLD")
    game.point(game.r("home"))
    game.core_matrix("region-present")
    game.key("a", "TERMS")
    game.core_matrix("region-present-action-sheet")
    game.back("WORLD")
    game.back("MINE")

    game.map_from_core("TOWN")
    game.point(game.address(4), town=True)
    game.overlay()
    game.core_matrix("city-distant-district-lens")
    game.overlay()
    game.core_matrix("city-distant-street-lens")
    game.overlay()  # Keep this as the last live lens for the held Back witness.
    game.key("a", "CLAUSE")
    game.core_matrix("city-distant-action-sheet")
    game.back("TOWN")
    game.back("MINE")

    game.nav("WORKS", home)
    game.pick(E["OP_REVIEW"] + E["ACT_WITHDRAW"], 0x80 | home, "CONFIRM")
    game.highlight("OP_ACCEPT")
    game.core_matrix("unsigned-signature")
    game.tab(1)
    game.key("down", "CONFIRM")
    game.core_matrix("unsigned-terms")
    game.tab(0)
    game.highlight("OP_ACCEPT")
    before = game.freeze()
    game.open_core(2, 2)
    game.key("a", "WORKS")
    game.highlight("OP_READ")
    game.key("a", "WORKS")
    game.key("down", "WORKS")
    op, ref = game.options()[game.u("cursor")]
    assert op == E["PG_MANUAL"], game.dump()
    game.key("a", "MANUAL")
    assert game.u("ref") == ref, game.dump()
    game.buttons.append((game.p.frame_count, "b", 42))
    game.p.button("b", delay=42)
    game.advance(20)
    game.check("MANUAL")
    game.wait(lambda: game.page == "TOWN" and game.settled(), 480)
    game.advance(25)
    assert game.u("depth") == 0 and game.u("city") == game.address(4) and game.u("overlay") == 1, game.dump()
    game.unchanged(before)
    game.capture("unsigned-quote-held-back-to-last-map")
    game.back("WORLD")
    game.back("MINE")

    game.nav("SHIFT", 0)
    baseline, started = game.freeze(), len(game.effects)
    game.act("WAIT", 1)
    game.check("SHIFT")
    calls = [call for _, call in game.effects[started:]]
    assert calls.count("_campaign_act") == calls.count("_campaign_next") == 1, calls
    assert game.r("turn") == baseline["turn"] + 1, game.dump()
    game.outcomes["signed-single-shift"] = {"before": baseline["turn"], "after": game.r("turn"), "calls": calls}
    game.core_matrix("signed-shift")

    game.open_core(4, 1)
    game.key("a", "MANUAL")
    game.core_matrix("open-definition")
    game.back("SHIFT")

    # Enter and leave the working lift's live field using the controller.
    game.back("MINE")
    game.highlight("OP_ENTER", 0)
    game.key("a", "field")
    lift_x = game.m[game.ui]
    game.buttons.append((game.p.frame_count, "left", 4))
    game.p.button("left", delay=4)
    game.advance(12)
    reticle = tuple(game.m[game.ui:game.ui + 7])
    assert reticle[0] < lift_x, reticle
    game.key("select", "DESK")
    before = game.freeze()
    matrix(game, game.key, game.matrices.setdefault("working-lift-field", {}))
    game.capture("working-lift-field-core")
    game.unchanged(before)
    game.buttons.append((game.p.frame_count, "b", 4))
    game.p.button("b", delay=4)
    game.wait(lambda: game.house(intro.PAGE) == intro.FIELD, 480)
    assert tuple(game.m[game.ui:game.ui + 7]) == reticle, game.dump()
    game.outcomes["working-lift-return"] = {"reticle_x": reticle[0], "reticle_y": reticle[1],
                                            "viewport": reticle[6], "active_pit": game.r("active")}
    after = game.freeze()
    calls = [name for _, name in game.effects[before["signed_calls"]:]]
    assert set(calls) <= {"_sim_tick", "_sim_tick_with_services", "_sim_tick_with_utilities"}, calls
    # The simulation is allowed to resume as soon as Back restores the field.
    for key in ("tip_bits", "turn", "quarter", "home", "where", "active", "travel", "house_cash", "pit_cash"):
        assert after[key] == before[key], (key, before, after)


def city(game):
    game.boot("TOWN")
    assert game.r("where") == E["CITY"] and not game.r("tutor")
    game.point(game.address(7), town=True)
    game.overlay()
    game.core_matrix("city-present")
    game.overlay()
    game.core_matrix("city-present-street-lens")
    game.key("a", "CLAUSE")
    game.core_matrix("city-present-action-sheet")
    game.back("TOWN")
    visit_core_commands(game)
    compare_destination(game, 3, 0, "TOWN", game.address(4), "MARKET", 0)
    compare_destination(game, 3, 1, "TOWN", game.address(4), "HOURS_MARKET", game.r("industry"))
    compare_destination(game, 3, 4, "TOWN", game.address(4), "PORT", E["NONE"])
    compare_destination(game, 3, 6, "TOWN", game.address(7), "FINANCE", 0)
    compare_destination(game, 2, 1, "TOWN", game.address(6), "SCIENCE", 0)

    # Complete the second remote choice through an explicit departure.
    before = game.freeze()
    game.open_core(0, 4)
    game.key("a", PIT_BOOK)
    game.focus_row(1, PIT_BOOK)
    pit = [pit for pit in range(E["PITS"]) if game.lease(pit, "owned")][1]
    station = game.station(pit)
    game.key("a", "RIDE")
    assert game.u("ref") == station, game.dump()
    game.unchanged(before)
    assert any("1 shift" in line and "Arrive" in line and str(before["turn"] + 1) in line for line in game.lines()), game.dump()
    assert any("No fare" in line for line in game.lines()), game.dump()
    game.capture("remote-red-abbey-preview")
    started = len(game.effects)
    game.act("TRAVEL", station)
    game.check("MINE")
    assert game.u("ref") == pit and game.r("where") == pit and game.r("home") == station, game.dump()
    assert game.r("turn") == before["turn"] + 1, game.dump()
    calls = [call for _, call in game.effects[started:]]
    assert calls.count("_campaign_act") == calls.count("_campaign_next") == 1, calls
    game.capture("remote-red-abbey-arrival")
    game.outcomes["explicit-pit-departure"] = {"arrived_pit": pit, "station": station,
                                               "shifts": 1, "quoted_fare": 0, "calls": calls}


def forecast(game):
    title = game.p.screen.image.convert("RGB")
    bounds, stamp = STAMP_PIXELS("Build 001")
    legacy = title.crop(bounds).tobytes() == stamp.tobytes()
    if not legacy:
        bounds, stamp = STAMP_PIXELS("Build 002")
        assert title.crop(bounds).tobytes() == stamp.tobytes(), "Expected Build 001 or 002 on the title screen"

    game.boot("MINE")
    before = game.freeze()
    game.desk()
    game.nav("TITLES", 0)
    game.nav("REPORT", 0)
    game.tab(1)
    game.highlight("PG_RISK", 0)
    steward = state(game)
    forecast_label = "Compare risks and cover" if legacy else "Forecast and patrols"
    assert steward["listed"][steward["cursor"]][1] == forecast_label, steward
    game.capture("steward-compare-risks")
    game.key("a", "HOURS_REVIEW")
    assert game.u("ref") == 18, game.dump()
    game.capture("automatic-keeping-order")
    game.back("RISK")
    changed = game.freeze()
    bits = before["tip_bits"].copy()
    bits[3] |= 2
    assert changed["tip_bits"] == bits and changed["tip_bits"] != before["tip_bits"], changed
    assert {key for key in before if before[key] != changed[key]} == {"campaign", "tip_bits"}, (before, changed)
    if legacy:
        game.highlight("PG_REPORT", 0)
        selected_forecast = state(game)
        assert selected_forecast["listed"][selected_forecast["cursor"]][1] == "Dated statement", game.dump()
        game.capture("forecast-dated-statement-selected")
        game.key("a", "REPORT")
    else:
        assert game.find("PG_REPORT", 0) is None, game.dump()
        game.capture("forecast-without-repeated-statement")
        game.back("REPORT")
        assert state(game) == steward, (steward, state(game))
        game.capture("forecast-back-to-steward")
        game.tab(0)
    assert (game.u("ref"), game.u("tab"), game.u("leaf")) == (0, 0, 0), game.dump()
    assert "Nine Bells" in game.lines() and "[i] Filed shift 2" in game.lines(), game.dump()
    game.capture("dated-statement-accounts")
    game.highlight("OP_READ")
    accounts = state(game)
    game.key("a", "REPORT")
    assert any("Filed shift 2" in line for line in game.lines()), game.dump()
    game.capture("dated-statement-read")
    game.back("REPORT")
    if legacy:
        game.back("RISK")
        assert state(game) == selected_forecast, (selected_forecast, state(game))
        game.capture("forecast-restored")
        game.back("REPORT")
    else:
        assert state(game) == accounts, (accounts, state(game))
        game.tab(1)
        game.highlight("PG_RISK", 0)
    assert state(game) == steward, (steward, state(game))
    game.capture("steward-restored")
    game.unchanged(changed)
    game.core_matrix("holding-statement")
    steward = state(game)
    game.key("a", "RISK")
    game.highlight("PG_SECURITY", 0)
    risk_with_security_selected = state(game)
    game.key("a", "SECURITY")
    assert game.u("ref") == 0 and game.u("tabs") >= 2, game.dump()
    game.tab(1)
    game.key("down", "SECURITY")
    game.core_matrix("security")
    game.back("RISK")
    assert state(game) == risk_with_security_selected, (risk_with_security_selected, state(game))
    game.back("REPORT")
    assert state(game) == steward, (steward, state(game))
    game.unchanged(changed)
    game.outcomes["dated-statement"] = {"holding": "Nine Bells", "ref": 0, "filed_shift": 2,
                                        "return_selection": (["Dated statement", forecast_label]
                                                             if legacy else [forecast_label]),
                                        "automatic_tip": {"lesson": 18, "occurrences": 1}}


def appoint(game):
    game.boot("MINE")
    before = game.freeze()
    hours = game.s["_realm"] + offset("Realm", "hours")
    assert game.read("Hours", hours, "office", 0) == 0 and game.lease(0, "officer") == 1, game.dump()
    game.open_core(1, 3)
    assert game.options()[game.u("cursor")] == (E["PG_OFFICE"], 16), game.dump()
    game.key("a", "OFFICE")
    assert game.u("ref") == 16, game.dump()
    review = E["OP_REVIEW"] + E["ACT_OFFICE"]
    game.highlight(review, 1)
    game.capture("vacant-works-office")

    game.highlight("PG_CANDIDATES", 0)
    selected = state(game)
    game.key("a", "CANDIDATES")
    game.capture("works-office-hiring-hall")
    game.highlight("PG_CANDIDATE", 13)
    hall = state(game)
    assert hall["listed"][hall["cursor"]][1] == "Ansel Beck   $14", hall
    game.key("a", "CANDIDATE")
    game.pick(E["OP_REVIEW"] + E["ACT_RECRUIT"], 13, "CONFIRM")
    assert "Ansel Beck" in game.lines() and "Fee    $14" in game.lines(), game.dump()
    game.capture("works-office-recruit-review")
    game.back("CANDIDATE")
    game.back("CANDIDATES")
    assert state(game) == hall, (hall, state(game))
    game.back("OFFICE")
    assert state(game) == selected, (selected, state(game))
    game.unchanged(before)
    game.outcomes["works-recruit-review"] = {"candidate": "Ansel Beck", "fee": 14, "signed": False}

    game.highlight(review, 1)
    picker = state(game)
    assert "Inez Shaw" in picker["listed"][picker["cursor"]][1], picker
    game.key("a", "CONFIRM")
    assert (game.u("code"), game.u("arg")) == (E["ACT_OFFICE"], 1), game.dump()
    assert "Inez Shaw" in " ".join(game.lines()) and any("No fee" in line for line in game.lines()), game.dump()
    game.highlight("OP_ACCEPT")
    game.capture("works-appointment-review")
    game.back("OFFICE")
    assert state(game) == picker, (picker, state(game))
    game.unchanged(before)

    game.key("a", "CONFIRM")
    game.highlight("OP_ACCEPT")
    game.core_matrix("unsigned-works-appointment")
    before = game.freeze()
    game.key("a", "NEWS")
    assert "Office granted" in game.lines() and "Inez Shaw" in game.lines(), game.dump()
    assert game.read("Hours", hours, "office", 0) == 1, game.dump()
    assert game.lease(0, "officer") == 1 and game.r("regent") == 0, game.dump()
    after = game.freeze()
    elapsed = (after["turn"] - before["turn"]) * 4 + after["quarter"] - before["quarter"]
    assert elapsed == 1, (before, after)
    if before["turn"] == after["turn"]:
        assert after["house_cash"] == before["house_cash"], (before, after)
    calls = [name for _, name in game.effects[before["signed_calls"]:]]
    assert calls.count("_campaign_act") == 1 and "_campaign_save" not in calls, calls
    game.capture("works-appointment-receipt")
    game.core_matrix("signed-works-appointment")
    game.back("OFFICE")
    assert game.u("ref") == 16 and any("Inez Shaw" in line for line in game.lines()), game.dump()
    game.open_core(1, 3)
    assert game.options()[game.u("cursor")] == (E["PG_OFFICE"], 16), game.dump()
    assert labelled(game)[3][1] == "Works   Inez Shaw", game.dump()
    game.capture("works-appointment-updated-core")
    game.back("OFFICE")
    game.back("MINE")
    game.unchanged(after)
    game.outcomes["works-appointment"] = {"officer": "Inez Shaw", "seat": 1, "fee": 0, "quarters": elapsed,
                                           "working_post_retained": "Nine Bells", "calls": calls}


def retainer(game):
    game.boot("MINE")
    game.open_core(1, 3)
    game.key("a", "OFFICE")
    game.nav("CANDIDATES", 0)
    game.nav("CANDIDATE", 13)
    game.pick(E["OP_REVIEW"] + E["ACT_RECRUIT"], 13, "CONFIRM")
    before = game.freeze()
    assert not game.agent(2, "hired"), game.dump()
    game.pick("OP_ACCEPT", 0, "NEWS")
    signed = game.freeze()
    assert game.agent(2, "hired") and signed["house_cash"] == before["house_cash"] - 14, game.dump()
    assert signed["turn"] == before["turn"] and signed["quarter"] == before["quarter"] + 1, game.dump()
    calls = [call for _, call in game.effects[before["signed_calls"]:]]
    assert calls == ["_campaign_act"], calls
    assert labelled(game) == [(14, "Choose a working post", E["PG_WATCH"], 2),
                              (15, "Choose a House office", E["PG_OFFICE"], 2),
                              (16, "Close record", E["OP_BACK"], 0)], game.dump()
    assert "Ansel Beck" in game.lines() and "Retainer    $14" in game.lines(), game.dump()
    game.capture("ansel-retainer")
    game.core_matrix("signed-retainer")

    for page, action in (("WATCH", "ASSIGN"), ("OFFICE", "OFFICE")):
        game.highlight("PG_" + page, 2)
        choice = state(game)
        game.key("a", page)
        command = E["ACT_" + action]
        game.pick(E["OP_REVIEW"] + command, 3, "CONFIRM")
        assert (game.u("code"), game.u("arg")) == (command, 3), game.dump()
        game.capture("ansel-preview-" + page.lower())
        game.back(page)
        game.back("NEWS")
        assert state(game) == choice, (choice, state(game))
        game.capture("ansel-retainer-restored-" + page.lower())
        game.unchanged(signed)

    game.pick("OP_BACK", 0, "CANDIDATE")
    assert game.u("ref") == 13 and "The House signed this name." in game.lines(), game.dump()
    game.unchanged(signed)
    game.outcomes["ansel-retainer"] = {"candidate": "Ansel Beck", "seat": 3, "fee": 14, "quarters": 1,
                                        "preview_actions": ["working post", "House office"], "calls": calls}


def original_rooms(game):
    def navigate(button, name):
        game.pad(button)
        game.overlay("PG_" + name)

    def focus_row(row):
        for _ in range(game.u("choices")):
            cursor = game.u("cursor")
            if cursor == row:
                return
            navigate("down" if cursor < row else "up", "DESK")
        raise AssertionError((row, game.dump()))

    def opening_state():
        realm = game.s["_realm"]
        tips = bytes(game.m[2, realm + offset("Realm", "tutor"):realm + offset("Realm", "outer")])
        return game.accounts(), game.position(), tips

    def check_journal(caption):
        blocked = {E["OP_SAVE"], E["OP_LOAD"], E["PG_RESTORE"], E["PG_RESTART"]}
        assert caption in game.lines(), game.dump()
        for tab in (0, 1):
            if tab:
                navigate("right", "GUIDE")
            assert game.u("tab") == tab and not any(op in blocked for op, _ in game.options()), game.dump()

    def check_core(label, journal_caption):
        original = opening_state()
        navigate("select", "DESK")
        assert "First visit   House and help" in game.lines(), game.dump()
        seen = game.matrices[label] = {}
        matrix(game, navigate, seen)
        game.capture(label + "-core-guide")
        expected = state(game)
        navigate("a", "GUIDE")
        game.capture(label + "-journal")
        check_journal(journal_caption)
        navigate("b", "DESK")
        assert state(game) == expected, (label, expected, state(game))
        game.pad("b")
        game.room(original[1][0])
        assert opening_state() == original, label

    game.deed()
    check_core("before-repair-deed", "Saving opens after setup")
    before = opening_state()
    navigate("select", "DESK")
    game.pad("a")
    game.room(intro.BOOK)
    game.capture("before-repair-original-ledger")
    game.pad("b")
    game.room(intro.DEED)
    assert opening_state() == before

    navigate("select", "DESK")
    for tab_index, (name, rows) in enumerate(TABS.items()):
        if tab_index:
            navigate("right", "DESK")
        for index, row in enumerate(rows):
            label, page, _ = row
            if label == "House":
                continue
            focus_row(index)
            current = state(game)
            tip = OPENING_LESSONS.get(label)
            introductory_city = label in {"City", "Street directory"}
            target = "HOURS_REVIEW" if tip is not None else page
            navigate("a", target)
            if tip is not None:
                assert game.u("ref") == tip, (label, tip, game.dump())
                assert not any(op >= E["OP_ACTION"] for op, _ in game.options()), game.dump()
            if introductory_city:
                game.capture(outcome_name(name, label) + "-arrival-guide")
            if label == "Journal and options":
                check_journal("Saving opens after setup")
            game.outcomes[outcome_name(name, label)] = {"page": target, "ref": game.u("ref")}
            navigate("b", "DESK")
            assert state(game) == current, (label, current, state(game))
    game.pad("b")
    game.room(intro.DEED)
    assert opening_state() == before

    game.pad("a")
    game.room(intro.TOWN)
    game.news()
    game.pad("a")
    game.room(intro.TOWN)
    game.at_site(opening.BANK)
    game.pad("a")
    game.room(intro.BANK)
    game.pad("a")
    game.room(intro.OFFER)
    check_core("before-repair-unsigned-loan", "Fit the lift to save")
    game.pad("a")
    game.room(intro.SIGNED)
    assert game.house(intro.LOAN) == 1
    check_core("before-repair-signed-loan", "Fit the lift to save")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    rom = args.rom.resolve()
    if not __debug__ or not rom.with_suffix(".noi").is_file():
        parser.error("Enable Python assertions and provide the ROM's adjacent .noi file")
    args.out.mkdir(parents=True, exist_ok=True)
    report = {"features": ["ONO-301", "ONO-307", "ONO-309"],
              "rom_sha256": digest(rom.read_bytes()),
              "symbols_sha256": digest(rom.with_suffix(".noi").read_bytes()),
              "pyboy": version("pyboy"), "routes": {}}
    for name, fixture, method in (("mine", LOCAL, mine), ("city", CITY, city),
                                  ("forecast", STAFF, forecast), ("opening", None, original_rooms),
                                  ("appointment", LOCAL, appoint), ("retainer", LOCAL, retainer)):
        ram = fixture.read_bytes() if fixture else None
        driver = Cartridge if fixture else OPENING_STORY
        game = driver(args.out / name, ram, rom=rom)
        if not fixture:
            game.matrices, game.outcomes = {}, {}
        result = {"kind": "native controller", "starting_state": "existing battery journal" if fixture else "fresh deed",
                  "fixture": str(fixture.relative_to(ROOT)) if fixture else None,
                  "fixture_sha256": digest(ram) if ram else None,
                  "matrices": game.matrices, "destinations": game.outcomes}
        report["routes"][name] = result
        try:
            method(game)
        except AssertionError as error:
            result["failure"] = str(error) or repr(game.dump())
            result["traceback"] = traceback.format_exc()
            game.p.screen.image.save(game.out / "failure.png")
        finally:
            result.update(passed="failure" not in result, buttons=game.buttons,
                          captures=game.captures, frames=game.p.frame_count,
                          minimum_stack=hex(game.min_sp))
            if isinstance(game, Cartridge):
                result.update(restored=game.returns, stable_checks=game.stable_checks,
                              observed_calls=game.effects)
            game.p.stop(save=False)
        print(f'{"PASS" if result["passed"] else "FAIL"} {name}', flush=True)
        if "failure" in result:
            print(result["failure"][:2500], flush=True)
    report["passed"] = all(route["passed"] for route in report["routes"].values())
    report["totals"] = {key: sum(len(route[key]) for route in report["routes"].values())
                        for key in ("matrices", "destinations", "captures")}
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
