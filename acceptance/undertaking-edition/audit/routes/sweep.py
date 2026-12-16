#!/usr/bin/env python3
"""Replay the menu graph from shipped journals using PyBoy and the native pad."""
import os
os.environ["UNDERTAKING_HOURS"] = "1"

import argparse
import io
import json
from collections import deque
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "mine/campaign"))
from playtest import CAMPAIGN, E, PAGES, TABLE, Run, digest, intro

CHECKPOINTS = {
    "early": "undertaking-first-shift/lessons/checkpoints/four-ore-sold.sav",
    "growth": "undertaking-first-shift/lessons/checkpoints/a-second-mine.sav",
    "civic": "undertaking-hours/release/journals/undertaking-public-council.sav",
    "staff": "undertaking-hours/release/journals/undertaking-vacancy.sav",
    "court": "undertaking-hours/release/journals/undertaking-petition.sav",
    "chapel": "undertaking-hours/release/journals/undertaking-bell-chapel.sav",
    "summit": "undertaking-first-shift/lessons/continuation/checkpoints/51A7-shift-33-before-the-rite.sav",
}
OP = {number: name for name, number in E.items() if name.startswith("OP_")}
OP[E["OP_SIGN_RULES"]] = "OP_COMMAND"
OP[E["OP_HOME"]] = "OP_SAFE"
BY_ACTION = {number: name for name, number in E.items() if name.startswith("ACT_")}
MAPS = {"TOWN", "WORLD", "RECIPES", "TRACE"}
OUT_OF_SCOPE = {"CODEX", "MANUAL", "PRIMER", "ORIGIN", "HOURS_REVIEW", "LESSON"}
ALIASES = {"TERMS": "REGION", "CLAUSE": "OVERVIEW", "HOURS_RECEIPT": "WELL",
           "CALL": "STATION", "HELP": "PICK_PIT"}
GO = ("House", "Holdings", "City", "Region", "Mine books", "Street directory")
WORK = ("Run shifts and paid jobs", "Patents and research", "Mine works", "Crew and stations",
        "Coal orders", "Plans and budget", "Service and patrols", "Railway network", "Charters")
CORE_TABS = ("Go", "Staff", "Work", "Trade", "Guide")
WELL_CELL, STATION_CELL = 58, 84
FULL, QUARTER, HALF = 0, 5, 10
LIST = 1
READING = 2
FORM = 5
DOCUMENTS = {"CONFIRM", "LINK", "RIDE"}
HALL_PORTRAITS = 3
INK_TITLE, INK_TABS, INK_TABS_END = 1, 2, 3
INK_INFO, INK_BUTTON, INK_BEVEL, INK_FOOT, INK_BODY = 4, 5, 6, 8, 9
FULL_LISTS = {"DESK", "GUIDE", "OFFICERS", "MINE", "WORKS", "PLANS", "TECHNIQUE",
              "SCIENCE", "CASES", "SHEET", "REPORT"}
CONTEXT_LISTS = {"REGION", "OVERVIEW", "STATION"}
QUARTER_LISTS = {"CASE", "GOAL", "LETTERS"}
HALF_AUDIENCES = {"CANDIDATE", "BANK", "CLUB", "CHAPEL", "MILL"}
FIELDS = ("ref", "tab", "leaf", "mark", "code", "arg", "result", "has_bill")
MN = {"offset": 136, "details": 137, "paint": 138, "tab_wave": 140}
CANVAS = {"source": 0, "style": 18, "tabs_y": 320, "focus": 72, "title": 108, "tab": 188, "entries": 323, "top": 321, "bottom": 322,
          "visible": 324, "header": 326, "subtitle": 328, "subtitle_text": 329}
NAV_COMMON = {"OP_READ", "OP_PLAN", "OP_STATION", "OP_LOCATE", "OP_TOWN", "OP_TRACE",
              "OP_ATLAS", "OP_COMMAND", "OP_ENTER", "OP_STREET", "OP_SAFE"}
NAV_DIRECT = {"ACT_BUY_GOOD", "ACT_SELL_GOOD"}
LCD_WITNESSES = {"APPROACH", "BANK", "CANDIDATE", "CHAPEL", "CLUB", "CREWS", "MILL",
                 "MOUNT", "OFFICER", "OVERVIEW", "PATRON", "PICK_PIT", "REGION", "RIDE",
                 "STATION", "WELL"}


def tick(game, frames=1, render=False):
    game.p.tick(frames, render, False)
    game.min_sp = min(game.min_sp, game.p.register_file.SP)
    assert game.min_sp >= game.stack_floor


def settle(game, initial=18):
    tick(game, initial)
    popup = False
    for _ in range(560):
        if game.settled() and not mn(game, "tab_wave"):
            tick(game, 9)
            if game.settled() and not mn(game, "tab_wave"):
                return
        if game.house(intro.PAGE) == intro.FIELD:
            return
        if not popup and game.u("quiet") and game.house(intro.PAGE) == CAMPAIGN:
            popup = True
            tick(game, 12)
            game.p.button("start", delay=5)
            tick(game, 9)
        tick(game)
    raise RuntimeError(f"Did not settle: {game.page}, pc={game.p.register_file.PC:x}, svbk={game.m[0xff70]}, first={game.u('first')}, ready={game.u('ready')}, dump={game.dump()}")


def press(game, button):
    if button == "hold-b":
        game.p.button("b", delay=40)
        settle(game, 46)
    else:
        game.p.button(button, delay=8)
        settle(game)


def snapshot(game):
    data = io.BytesIO()
    game.p.save_state(data)
    return data.getvalue()


def restore(game, data):
    game.p.load_state(io.BytesIO(data))


def mn(game, key):
    return game.m[2, game.s["_menu_state"] + MN[key]]


def canvas(game, key, i=0):
    return game.m[2, game.s["_album"] + TABLE["Album"]["printed"][0] + CANVAS[key] + i]


def text_at(game, key, i=0, size=40):
    start = game.s["_album"] + TABLE["Album"]["printed"][0] + CANVAS[key] + size * i
    return bytes(game.m[2, start:start + size]).split(b"\0")[0].decode("ascii", "replace")


def name(game):
    if game.page == "HOURS_REVIEW" and "_menu_lesson_heading" in game.s:
        return "LESSON"
    return ALIASES.get(game.page, game.page)


def page_name(opcode):
    raw = PAGES.get(opcode)
    return ALIASES.get(raw, raw)


def labels(game, lines):
    options = []
    for index, (op, arg) in enumerate(game.options()):
        row = game.u("row", index)
        order = op >= E["OP_REVIEW"]
        command = page_name(op) or OP.get(op, "REVIEW" if order else "ACTION")
        action = BY_ACTION.get(op - (E["OP_REVIEW"] if order else E["OP_ACTION"])) if op >= E["OP_ACTION"] else arg
        options.append((command, action, arg, lines[row] if row < len(lines) else ""))
    return options


def signature(game):
    if game.house(intro.PAGE) == intro.FIELD:
        return ("FIELD", game.r("where"), game.r("active"))
    page = name(game)
    contextual = {"BAD", "CONFIRM", "FREIGHT", "HOURS_REVIEW", "NEWS", "TRACE"}
    identity = [game.u(k) if k not in {"code", "arg", "result"} or page in contextual
                else 0 for k in FIELDS]
    if page == "TOWN":
        identity.extend((game.u("city"), game.u("overlay")))
    elif page in {"WORLD", "TRACE"}:
        identity.extend((game.r("focus"), game.u("overlay"), game.u("anchor")))
    return (page, *identity, mn(game, "details") if mn(game, "details") == 15
            else mn(game, "details") >> 4, mn(game, "paint"))


def read_state(game):
    paint = mn(game, "paint")
    lines = game.lines()
    cursor = game.u("cursor")
    data = dict(page=name(game), cursor=cursor, choices=game.u("choices"),
                art=game.u("art"), painted_art=game.u("last_art"), paint=paint,
                offset=mn(game, "offset"), details=mn(game, "details"),
                invalid=game.u("invalid"), tabs=game.u("tabs"), leaves=game.u("leaves"),
                city=game.u("city"), region_focus=game.r("focus"), lens=game.u("overlay"),
                anchor=game.u("anchor"),
                first_row=game.u("start"), painted_first_row=game.u("last_start"),
                scroll=bool(game.u("bar")),
                focus=canvas(game, "focus", cursor) if paint in (LIST, FORM) and cursor < 12 else None,
                top=canvas(game, "top") if paint in (LIST, FORM) else None,
                title=text_at(game, "title") if paint in (LIST, FORM) else None,
                subtitle=text_at(game, "subtitle_text") if paint == LIST else None,
                visible=canvas(game, "visible") if paint in (LIST, FORM) else None,
                tab_labels=[text_at(game, "tab", i, 20) for i in range(min(6, game.u("tabs")))]
                if paint in (LIST, FORM) and game.u("tabs") > 1 else [],
                reading_more=bool(canvas(game, "entries")) if paint == READING else False,
                options=labels(game, lines), lines=lines)
    data.update({k: game.u(k) for k in FIELDS})
    return data


def expected_art_row(game, state):
    """Assert agreed screen designs against the cartridge output."""
    page = state["page"]
    if state["paint"] == READING and state["details"]:
        return FULL
    if state["paint"] in (LIST, FORM) and page == "WELL":
        visiting = game.r("where") == E["CITY"] and not game.r("travelling")
        return HALF if visiting and state["ref"] < 4 else FULL
    if state["paint"] in (LIST, FORM) and page in HALF_AUDIENCES:
        return HALF
    if state["paint"] == FORM:
        if page == "RIDE":
            body_rows = sum(canvas(game, "style", row) == INK_BODY for row in range(17))
            return QUARTER if body_rows + state["choices"] <= 10 else FULL
        return {"CONFIRM": FULL, "LINK": FULL}.get(page)
    if state["paint"] != LIST:
        return None
    if page in FULL_LISTS:
        return FULL
    if page in CONTEXT_LISTS:
        return QUARTER if state["choices"] <= 5 else FULL
    if page == "CREWS":
        return FULL if state["tab"] else QUARTER
    if page in QUARTER_LISTS:
        return QUARTER
    if page == "CANDIDATES":
        return HALF if state["tab"] == HALL_PORTRAITS else FULL
    if page == "OFFICER":
        return QUARTER if game.agent(state["ref"], "hired") else FULL
    return None


def check_list(game, state):
    faults = []
    start, top, slots = (state[key] for key in ("first_row", "top", "visible"))
    choices, offset = state["choices"], state["offset"]
    if start not in (FULL, QUARTER, HALF):
        faults.append(f"Unsupported list art height {start}")
    elif canvas(game, "style", start) != INK_TITLE:
        faults.append("List title does not start after its art")
    station = state["page"] == "CREWS" and state["tab"]
    offices = state["page"] == "OFFICE" and state["ref"] < E["STAFF"]
    # These lists reserve a rule and two full lines for the selected
    # machine or role. Verify both the geometry and the data source.
    # Build 002 reserves rows 15 and 16 for the selected work. Read the
    # linked symbol table to keep the original six-slot check for Build 001.
    works = (state["page"] == "SECURITY" and not state["tab"] and
             "_hours_plan_receipt" in game.s and state["ref"] < E["TITLES"] and
             game.lease(state["ref"], "owned"))
    guard = (state["page"] == "VOTES" and state["tab"] == 1 and choices > 1
             and "_hours_plan_receipt" in game.s)
    end = 14 if station or offices else 15 if works or guard else 17
    if not start < top < end or slots != (end - top) // 2:
        faults.append("List button rows overlap its header or footer")
        return faults
    if guard:
        names = [title for op, _, _, title in state["options"] if op == "FACTION"]
        if choices > 5 or len(names) != len(set(names)) or canvas(game, "bottom") != 15:
            faults.append("Guard must name each ward and leave room for the selected vote")
        if state["cursor"] < choices and game.options()[state["cursor"]][0] == E["PG_FACTION"]:
            row = game.u("row", state["cursor"])
            if any(canvas(game, "style", y) != INK_BODY or canvas(game, "source", y) != src
                   for y, src in ((15, row + 1), (16, row + 2))):
                faults.append("The ward button shows another ward's guard or steward")
    if works:
        first = top + choices * 2
        if choices not in (1, 3, 5) or canvas(game, "bottom") != first or first > 15:
            faults.append("The permanent work list does not leave room for its pairs")
        if first < 15 and canvas(game, "style", first) != 11:
            faults.append("Installed works have no divider after the final button")
        if 0 <= state["cursor"] < choices:
            idx = state["cursor"]
            order = game.options()[idx][0] == E["OP_REVIEW"] + E["ACT_SECURE"]
            row = game.u("row", idx)
            sources = (row - 1, row + 1) if order else (15, 16)
            if any(canvas(game, "style", y) != INK_BODY or canvas(game, "source", y) != src
                   for y, src in zip((15, 16), sources)):
                faults.append("Permanent work preview has the wrong risk or alternative")
    if station or offices:
        divider = top + slots * 2
        if divider > 14 or canvas(game, "bottom") != divider:
            faults.append("The selected entry has no space for its two facts")
        if choices and state["cursor"] < choices:
            op = game.options()[state["cursor"]][0]
            if op == E["OP_REVIEW"] + E["ACT_CREW" if station else "ACT_OFFICE"]:
                source = game.u("row", state["cursor"]) + (-2 if station else 1)
                if (canvas(game, "style", divider) != 11 or any(
                        canvas(game, "style", divider+i+1) != INK_BODY or
                        canvas(game, "source", divider+i+1) != source+i for i in range(2))):
                    faults.append("Preview does not follow the selected machine or office")
    if canvas(game, "style", 17) != INK_FOOT:
        faults.append("List footer is unpainted")
    if not choices:
        faults.append("Empty action list")
    if state["scroll"] != (state["leaves"] > 1 or choices > slots):
        faults.append("List scrollbar disagrees with its continuation")
    if not 0 <= offset <= max(choices - slots, 0):
        faults.append("List viewport starts outside its choices")
        return faults
    if not offset <= state["cursor"] < min(offset + slots, choices):
        faults.append("Focused option is outside the viewport")
    for index in range(min(choices, 12)):
        row = canvas(game, "focus", index)
        position = index - offset
        if 0 <= position < slots:
            expected_row = top + position * 2
            if (row != expected_row
                    or (canvas(game, "style", row), canvas(game, "style", row + 1)) != (INK_BUTTON, INK_BEVEL)
                    or any(canvas(game, "source", row + k) != index for k in (0, 1))):
                faults.append(f"Choice {index} lacks its two painted button rows")
        elif row != 255:
            faults.append(f"Offscreen choice {index} claims a painted row")
    if state["tabs"] > 1:
        row = canvas(game, "tabs_y")
        if not start < row < row + 1 < top or (
            canvas(game, "style", row), canvas(game, "style", row + 1)
        ) != (INK_TABS, INK_TABS_END):
            faults.append("List tabs lack two visible rows above the actions")
    if "" in state["tab_labels"] or any(t.isdigit() for t in state["tab_labels"]):
        faults.append("Blank or fallback numeric tab title")
    return faults


def check_form(game, state):
    faults = []
    start, top, choices = (state[key] for key in ("first_row", "top", "choices"))
    if not 0 < choices <= 12 or not start <= top < 17:
        return ["Form lacks usable action rows"]
    if state["visible"] != choices or state["scroll"]:
        faults.append("Form does not fit all its choices at once")
    rows = [canvas(game, "focus", index) for index in range(choices)]
    if len(set(rows)) != choices:
        faults.append("Form actions overlap")
    for index, row in enumerate(rows):
        if not top <= row < 17:
            faults.append(f"Form choice {index} is offscreen")
            continue
        style = canvas(game, "style", row)
        if style not in {INK_BUTTON, INK_INFO} or canvas(game, "source", row) != index:
            faults.append(f"Form choice {index} has no matching painted label")
        if style == INK_BUTTON and (
            row + 1 >= 17 or row + 1 in rows or canvas(game, "style", row + 1) != INK_BEVEL
        ):
            faults.append(f"Form choice {index} overlaps another row")
    return faults


def core_destinations(game, state):
    where = game.r("where")
    at_owned_mine = game.r("ready") and where < E["PITS"] and game.lease(where, "owned")

    def mine(page):
        op = E["PG_" + page]
        return (op, where) if at_owned_mine else (E["PG_HELP"], op)

    if state["tab"] == 0:
        return [(E["PG_CABINET"], 0), (E["PG_TITLES"], 0), (E["PG_TOWN"], 0),
                (E["PG_WORLD"], 0), mine("MINE"), (E["PG_ADDRESSES"], 0)]
    return [(E["PG_SHIFT"], 0), (E["PG_SCIENCE"], 0),
            *(mine(page) for page in ("WORKS", "CREWS", "SUPPLY", "PLANS", "UPKEEP")),
            (E["PG_LINES"], 255), (E["PG_ROLL"], 0)]


def verify(game, state):
    faults = []
    if state["invalid"]:
        faults.append(f'U.invalid={state["invalid"]}')
    if state["choices"] > 12 or state["cursor"] >= max(1, state["choices"]):
        faults.append("Choice count or cursor exceeds Album bounds")
    if any(op == E["PG_NONE"] for op, _ in game.options()):
        faults.append("The list contains an unbound destination")
    if any(op == E.get("OP_RULE") for op, _ in game.options()):
        faults.append("Obsolete menu layout control is selectable")
    if state["page"] == "DESK":
        if tuple(t.strip() for t in state["tab_labels"]) != CORE_TABS or state["leaves"] != 1:
            faults.append("Core does not have five stable tabs without subpages")
        if state["tab"] in (0, 2):
            names = tuple(opt[-1].strip() for opt in state["options"])
            titles = GO if state["tab"] == 0 else WORK
            if names != titles or game.options() != core_destinations(game, state):
                faults.append(f"Core {CORE_TABS[state['tab']]} has different destinations or ordering")
    if state["paint"] in (LIST, READING, FORM):
        start = state["first_row"]
        expected = expected_art_row(game, state)
        if start not in (FULL, QUARTER, HALF):
            faults.append(f"Unsupported art height {start}")
        if expected is not None and start != expected:
            faults.append(f"{state['page']} art height is {start}, expected {expected}")
        if bool(start) != bool(state["art"]):
            faults.append("Art presence disagrees with the reserved tile rows")
        if (start, state["art"]) != (state["painted_first_row"], state["painted_art"]):
            faults.append("Painted art differs from the prepared screen")
    if state["page"] == "MILL" and state["paint"] == LIST:
        faults.append("Workshop actions are not all shown beneath the fittings")
    if state["paint"] == LIST:
        faults.extend(check_list(game, state))
    elif state["paint"] == FORM:
        faults.extend(check_form(game, state))
    if state["details"] & 15 == 15 and state["tabs"] > 1 and "L/R" not in state["lines"][17]:
        faults.append("Automatic reading hides tab navigation")
    if any(not opt[-1].strip() for opt in state["options"]) and state["paint"] != 2:
        if state["page"] not in MAPS:
            faults.append("Blank selectable command")
    return faults


def render(game, dest):
    saved = snapshot(game)
    tick(game, 3, True)
    game.p.screen.image.save(dest)
    restore(game, saved)


def hover(game, index):
    for _ in range(12):
        if game.u("cursor") == index:
            break
        here = (game.u("leaf"), game.u("cursor"))
        press(game, "down" if game.u("cursor") < index else "up")
        if here[0] != game.u("leaf") or here[1] == game.u("cursor"):
            return False
    return game.u("cursor") == index


def choice(game, op, arg=None):
    pos = game.find(op, arg)
    assert pos is not None and hover(game, pos), (op, arg, read_state(game))
    press(game, "a")


def close_linked_tip(game):
    """Dismiss Quill through B and verify the saved underlying position."""
    assert name(game) == "LESSON" and game.u("depth")
    depth = game.u("depth")
    offset, size = TABLE["Album"]["back"]
    start = game.s["_album"] + offset + (depth - 1) * size
    page, ref, focus, tab = game.m[2, start:start + size]
    balance = tuple(game.r(k) for k in ("turn", "cash", "where"))
    press(game, "b")
    assert game.u("page") == page and game.u("depth") == depth - 1, read_state(game)
    if game.page == "TOWN":
        assert game.u("city") == focus, read_state(game)
    elif game.page == "WORLD":
        assert game.r("focus") == focus, read_state(game)
    else:
        assert (game.u("ref"), game.u("cursor"), game.u("tab"), game.u("leaf")) == (
            ref, focus & 15, tab, focus >> 4), read_state(game)
    assert tuple(game.r(k) for k in ("turn", "cash", "where")) == balance


def boot(game, tips=False):
    if "_menu_region" not in game.s:
        raise ValueError("This audit requires the Hours ROM with contextual map selection.")
    route = ["start", "a"]
    press(game, "start")
    assert game.page == "RESUME", name(game)
    press(game, "a")
    if name(game) == "LESSON":
        close_linked_tip(game)
        route.append("b (dismiss linked lesson)")
    if tips is not None and bool(game.r("tutor")) != tips:
        press(game, "start")
        route.append("start (Journal)")
        assert game.page == "GUIDE", name(game)
        press(game, "right")
        route.append("right (Journal Options)")
        if game.find("OP_TUTOR", 0) is None:
            choice(game, "PG_TUTOR", 0)
            route.append("a (open Tutorial selector)")
        choice(game, "OP_TUTOR", 0)
        route.append(f"a (turn tutorial tips {'on' if tips else 'off'})")
        assert bool(game.r("tutor")) == tips, read_state(game)
        if game.page == "TUTOR":
            press(game, "b")
            route.append("b")
        press(game, "b")
        route.append("b")
    return route


def campaign_position(game):
    hours_offset, _ = TABLE["Realm"]["hours"]
    hours = game.s["_realm"] + hours_offset
    quarter = game.read("Hours", hours, "quarter")
    fields = ("cash", "turn", "where", "home", "travelling", "active")
    return tuple(game.r(field) for field in fields) + (quarter,)


def contextual_destination(game):
    if name(game) == "WORLD" and game.u("anchor") == 255:
        return "REGION", game.r("focus")
    if name(game) == "TOWN":
        cell = game.u("city")
        if game.r("where") == E["CITY"] and not game.r("travelling"):
            if cell == WELL_CELL:
                return "WELL", 0
            if cell == STATION_CELL:
                return "STATION", 0
        return "OVERVIEW", cell
    return None


def document_identity(game):
    page = name(game)
    order = (game.u("code"), game.u("arg")) if page == "CONFIRM" else ()
    return page, game.u("ref"), order


def document_tabs(game):
    return [text_at(game, "tab", i, 20).removeprefix("�").removeprefix("[i]").strip()
            for i in range(min(6, game.u("tabs")))]


def check_document(game, fail):
    """Walk each unsigned form into its terms and back using cartridge input."""
    page, ref, order = document_identity(game)
    tabs = {"CONFIRM": ["Review", "Terms"], "LINK": ["Petition", "Routes", "Costs"],
            "RIDE": ["Journey", "Terms"]}[page]
    before = campaign_position(game)
    initial_choices = tuple(game.options())
    stats = dict(page=page, ref=ref, order=order, art_rows=game.u("start"),
                 terms=0, continuations=0, linked=0, routes=0, compact=False)
    fault_count = 0

    def require(valid, stage, message):
        nonlocal fault_count
        if not valid:
            fail(f"{stage}: {message}")
            fault_count += 1
        return valid

    def safe(stage):
        require(campaign_position(game) == before, stage, "changed cash, quarter, shift or location")
        require(document_identity(game) == (page, ref, order), stage, "changed the unsigned document")
        require(not game.u("invalid"), stage, f'U.invalid={game.u("invalid")}')

    def check_tabs(stage):
        require(document_tabs(game) == tabs, stage, f"wrong tab labels {document_tabs(game)!r}")
        row = canvas(game, "tabs_y")
        require(row <= 14 and [canvas(game, "style", row + i) for i in range(2)] == [2, 3],
                stage, "tab strip has no visible two-row canvas")

    def review(stage):
        safe(stage)
        require(game.u("tab") == 0, stage, "unsigned actions did not open on their first tab")
        if not require(mn(game, "paint") == FORM, stage, "unsigned actions do not use MENU_FORM"):
            return
        state = read_state(game)
        height = expected_art_row(game, state)
        require(game.u("start") == height, stage, f"expected {height} rows of art")
        check_tabs(stage)
        require(tuple(game.options()) == initial_choices, stage, "changed the signature or options")
        count = game.u("choices")
        if not require(0 < count <= 12, stage, "no visible choices"):
            return
        top = canvas(game, "top")
        rows = [canvas(game, "focus", i) for i in range(count)]
        require(len(set(rows)) == count and canvas(game, "visible") == count, stage,
                "missing or overlapping buttons")
        for i, row in enumerate(rows):
            if not require(top <= row < 17, stage, f"choice {i} has no visible row"):
                continue
            style = canvas(game, "style", row)
            require(canvas(game, "source", row) == i and style in {INK_INFO, INK_BUTTON}, stage,
                    f"choice {i} has no matching painted label")
            if style == INK_BUTTON:
                require(row < 16 and canvas(game, "style", row + 1) == INK_BEVEL and row + 1 not in rows,
                        stage, f"choice {i} overlaps another row")
            elif style == INK_INFO:
                stats["compact"] = True
        require("Cancel" in game.lines()[17], stage, "footer lacks a cancel control")

    def read_terms():
        stage = tabs[-1]
        linked = False
        if not require(mn(game, "paint") == READING and game.u("start") == 0, stage,
                       "terms do not start as a full-height reading"):
            return
        require(game.u("leaf") == 0 and mn(game, "details") == 15, stage,
                "reading did not open at the top")
        for chunk in range(16):
            safe(stage)
            check_tabs(stage)
            require(canvas(game, "tabs_y") == 0, stage, "terms tabs are below the top row")
            require(any(game.lines()[3:17]), stage, "terms have no body")
            stats["terms"] += chunk == 0
            stats["continuations"] += chunk > 0
            options = game.options()
            require(all(op == E["PG_MANUAL"] for op, _ in options), stage,
                    "reading exposes a command other than a definition")
            next_chunk = bool(canvas(game, "entries")) or game.u("leaf") + 1 < game.u("leaves")
            if next_chunk:
                require(game.u("bar"), stage, "continuation lacks a scrollbar")
            term = next(((i, arg) for i, (op, arg) in enumerate(options) if op == E["PG_MANUAL"]), None)
            if not linked and term is not None and hover(game, term[0]):
                linked = True
                position = (signature(game), game.u("cursor"), mn(game, "details"), tuple(game.options()))
                press(game, "a")
                if require(name(game) == "MANUAL" and game.u("ref") == term[1], stage,
                           "linked word did not open its definition"):
                    require(not game.u("invalid"), stage, f'definition U.invalid={game.u("invalid")}')
                    require(campaign_position(game) == before, stage, "opening a definition changed the campaign")
                    press(game, "b")
                    require((signature(game), game.u("cursor"), mn(game, "details"), tuple(game.options()))
                            == position, stage, "B did not restore the same word and reading position")
                    safe(stage)
                    stats["linked"] += 1
                if document_identity(game) != (page, ref, order):
                    return
            if not next_chunk:
                return
            start = (game.u("leaf"), mn(game, "details"))
            if options:
                require(hover(game, len(options) - 1), stage, "last linked word cannot be reached")
            press(game, "down")
            if not require(document_identity(game) == (page, ref, order) and
                           (game.u("leaf"), mn(game, "details")) != start, stage,
                           "Down did not open the next reading chunk"):
                return
        require(False, stage, "more than 16 continuation chunks")

    review(tabs[0])
    if game.u("tab") == 0 and game.u("tabs") > 1:
        press(game, "right")
        if page == "LINK":
            safe("Routes")
            if require(game.u("tab") == 1, "Routes", "Right did not open the route comparison"):
                stats["routes"] += 1
                press(game, "right")
        safe(tabs[-1])
        if require(game.u("tab") == len(tabs) - 1, tabs[-1], "Right did not open the reading tab"):
            read_terms()
        for _ in range(len(tabs) - 1):
            if document_identity(game) != (page, ref, order) or not game.u("tab"):
                break
            press(game, "left")
        if require(game.u("tab") == 0, tabs[0], "Left did not return to unsigned actions"):
            review(tabs[0] + " return")
    stats["faults"] = fault_count
    return stats


def explore(game, route, output, limit=None):
    queue = deque([(snapshot(game), route)])
    entry_route = route
    queued = set()
    visited = set()
    states = []
    faults = []
    edges = []
    captured = set()
    lcd_witnesses = {}
    forms = []
    checked_documents = set()
    quote_entries = 0
    contextual_selections = 0
    documents_supported = "_menu_document" in game.s

    def add(state, button, label=None, priority=False):
        code = signature(game)
        path = route + [button if label is None else f"{button} ({label})"]
        edges.append(dict(source=state, button=button, label=label, target=code))
        if code not in visited and code not in queued and code[0] not in OUT_OF_SCOPE | {"FIELD"}:
            queue_func = queue.appendleft if priority else queue.append
            queue_func((snapshot(game), path))
            queued.add(code)

    while queue and (limit is None or len(visited) < limit):
        data, route = queue.popleft()
        restore(game, data)
        key = signature(game)
        if key in visited:
            continue
        visited.add(key)
        if len(visited) % 50 == 0:
            print(f"{len(visited)} states, {len(queue)} pending, {len(faults)} faults", flush=True)
        page = key[0]
        if not game.settled():
            raise RuntimeError(f"Queued state did not settle after {route}: {game.dump()}")
        state = read_state(game)
        states.append(dict(route=route, **state))
        if page in LCD_WITNESSES and page not in lcd_witnesses:
            shot = f"lcd-{page.lower()}.png"
            render(game, output / shot)
            lcd_witnesses[page] = dict(screenshot=shot, route=route, **state)

        def audit(cur_route, extra=()):
            state = read_state(game)
            bad = [*verify(game, state), *extra]
            if not bad:
                return
            focus = (page, state["tab"], state["leaf"], state["cursor"], *bad)
            if focus in captured:
                return
            captured.add(focus)
            shot = f"failure-{len(faults)+1:03}-{page.lower()}.png"
            render(game, output / shot)
            faults.append(dict(route=cur_route, screenshot=shot, faults=bad, **state))
            print(f"FAIL {shot} {bad} {cur_route}", flush=True)

        def inspect_entry(label, origin, opening, cursor, order=None, exchange=False, reading=False):
            nonlocal quote_entries
            entry = route + [f"a ({label})"]
            def fault(message):
                shot = f"failure-{len(faults)+1:03}-{name(game).lower()}.png"
                render(game, output / shot)
                faults.append(dict(route=entry, screenshot=shot, faults=[message], **read_state(game)))
                print(f"FAIL {shot} {message} {entry}", flush=True)
            if order is not None and (name(game) != "CONFIRM" or
                                      (game.u("code"), game.u("arg")) != order):
                fault("Review did not open a quote for the selected order")
            elif exchange and (name(game) != "GOOD" or not game.u("mark")):
                fault("Exchange offer did not open a quantity quote")
            if reading:
                if name(game) != page or mn(game, "paint") != READING:
                    fault("Read did not open the selected explanation")
                    return
                if campaign_position(game) != opening:
                    fault("Opening the explanation changed cash, quarter, shift or location")
                press(game, "b")
                if signature(game) != origin or game.u("cursor") != cursor:
                    fault(f"Leaving the explanation did not restore {page} focus at row {cursor}")
                if campaign_position(game) != opening:
                    fault("Leaving the explanation changed cash, quarter, shift or location")
                return
            document = documents_supported and name(game) in DOCUMENTS and (
                order is not None or game.u("tab") == 0
            )
            if order is None and not (exchange or document):
                return
            quote_entries += 1
            if campaign_position(game) != opening:
                fault("Opening a quote changed cash, quarter, shift or location")
            if document:
                identity = signature(game)
                if identity not in checked_documents:
                    checked_documents.add(identity)
                    forms.append(dict(route=entry, **check_document(game, fault)))
            if document or (order is not None and name(game) == "CONFIRM") or (exchange and game.u("mark")):
                press(game, "b")
                if signature(game) != origin or game.u("cursor") != cursor:
                    fault(f"Cancel did not restore {page} focus at row {cursor}")
                if campaign_position(game) != opening:
                    fault("Cancelling the quote changed cash, quarter, shift or location")

        audit(route)
        if route == entry_route:
            press(game, "start")
            if name(game) != "GUIDE":
                audit(route + ["start"], ["Start did not open the Journal"])
            add(key, "start", priority=True)
            restore(game, data)
        if page in MAPS:
            opening = campaign_position(game)
            cursor = game.u("cursor")
            destination = contextual_destination(game)
            press(game, "a")
            add(key, "a")
            inspect_entry("map selection", key, opening, cursor)
            if destination is not None:
                contextual_selections += 1
                if (name(game), game.u("ref")) != destination:
                    audit(route + ["a"], [f"Map selection expected {destination}"])
                else:
                    press(game, "b")
                    if signature(game) != key:
                        audit(route + ["a", "b"], ["B did not restore the highlighted map cell and lens"])
                if campaign_position(game) != opening:
                    audit(route + ["a"], ["Map inspection changed cash, quarter, shift or location"])
            restore(game, data)
            press(game, "select")
            add(key, "select")
            continue
        if page in OUT_OF_SCOPE:
            continue
        if state["tab"] + 1 < state["tabs"] and (
            state["paint"] != READING or state["details"] & 15 == 15
        ) and not state["mark"]:
            restore(game, data)
            press(game, "right")
            next_tab = state["tab"] + 1
            if name(game) != page or game.u("tab") != next_tab:
                audit(route + ["right"], [f"Right cannot reach tab {next_tab}"])
            add(key, "right", priority=True)
        if state["paint"] == READING:
            restore(game, data)
            has_next = state["reading_more"] or state["leaf"] + 1 < state["leaves"]
            for i in range(max(state["choices"], 1)):
                press(game, "down")
                if signature(game) != key:
                    add(key, "down", label=f"{i+1} presses", priority=True)
                    break
            else:
                if has_next and (state["reading_more"] or state["details"] & 15 == 15):
                    audit(route + ["down"], ["Down cannot reach the next reading chunk"])
            continue
        restore(game, data)
        if not hover(game, 0):
            restore(game, data)
        for index, (op, arg) in enumerate(game.options()):
            if not hover(game, index):
                audit(route + [f"focus {index}"], [f"Direction input cannot reach choice {index}"])
                break
            audit(route + [f"focus {index}"])
            source = game.u("row", index)
            row = game.lines()[source] if source < 18 else ""
            if op >= E["OP_REVIEW"] or (op < E["PG_TOTAL"] and page_name(op) not in OUT_OF_SCOPE) or (
                OP.get(op) in NAV_COMMON or (op == E["OP_SIGN_RULES"]) or
                BY_ACTION.get(op - E["OP_ACTION"]) in NAV_DIRECT
            ):
                focused = snapshot(game)
                origin = signature(game)
                opening = campaign_position(game)
                cursor = game.u("cursor")
                try:
                    press(game, "a")
                except (RuntimeError, AssertionError) as exc:
                    evidence = dict(route=route, state=state, selection=row, cursor=cursor,
                                    opcode=op, arg=arg, failure=str(exc))
                    (output / "unsettled.json").write_text(json.dumps(evidence, indent=2) + "\n")
                    (output / "before-input.bin").write_bytes(focused)
                    raise RuntimeError(f"Failed to open {row} from {route}") from exc
                add(key, "a", label=row)
                order = (op - E["OP_REVIEW"], arg) if op >= E["OP_REVIEW"] else None
                exchange = BY_ACTION.get(op - E["OP_ACTION"]) in {"ACT_BUY_GOOD", "ACT_SELL_GOOD"}
                inspect_entry(row, origin, opening, cursor, order=order, exchange=exchange,
                              reading=op == E["OP_READ"])
                restore(game, focused)
        if state["paint"] == LIST and state["leaf"] + 1 < state["leaves"]:
            press(game, "down")
            if (name(game), game.u("tab"), game.u("leaf")) != (page, state["tab"], state["leaf"] + 1):
                audit(route + ["down"], ["Down cannot reach the next list chunk"])
            add(key, "down", label="next chunk", priority=True)
        if page not in ("RESUME", "CLASH", "END", "DESK"):
            restore(game, data)
            press(game, "select")
            add(key, "select")
    return dict(states=states, faults=faults, edges=edges, forms=forms, pending=len(queue),
                lcd_witnesses=lcd_witnesses,
                contextual_selections=contextual_selections, quote_entries=quote_entries,
                cap=limit, stack_low=hex(game.min_sp))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True, help="ROM with adjacent .noi symbols")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--checkpoint", choices=CHECKPOINTS, required=True)
    parser.add_argument("--limit", type=int, help="Stop after this many states for diagnosis")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    ram = ROOT / "acceptance" / CHECKPOINTS[args.checkpoint]
    game = Run(args.output, ram.read_bytes(), trace=False, rom=args.rom)
    try:
        route = boot(game)
        game_metadata = dict(seed=game.r("seed"), turn=game.r("turn"), cash=game.r("cash"))
        automatic_tips = bool(game.r("tutor"))
        report = explore(game, route, args.output, args.limit)
        report.update(rom_sha256=digest(args.rom), symbols_sha256=digest(args.rom.with_suffix(".noi")),
                      journal=CHECKPOINTS[args.checkpoint], journal_sha256=digest(ram),
                      checkpoint=args.checkpoint, campaign=game_metadata,
                      setup=route, automatic_tips=automatic_tips)
        (args.output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    finally:
        game.p.stop(save=False)


if __name__ == "__main__":
    main()
