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
SETTING = {"quarter": 0, "half": 1, "full": 2}
OP = {number: name for name, number in E.items() if name.startswith("OP_")}
OP[E["OP_RULE"]] = "OP_LAYOUT"
OP[E["OP_SIGN_RULES"]] = "OP_COMMAND"
BY_ACTION = {number: name for name, number in E.items() if name.startswith("ACT_")}
MAPS = {"TOWN", "WORLD", "RECIPES", "TRACE"}
OUT_OF_SCOPE = {"CODEX", "MANUAL", "PRIMER", "HELP", "ORIGIN", "HOURS_REVIEW", "LESSON"}
ALIASES = {"TERMS": "SETTINGS", "CLAUSE": "OVERVIEW", "HOURS_RECEIPT": "CREATURE"}
READING = 2
FORM = 5
DOCUMENTS = {"CONFIRM", "LINK", "RIDE"}
FIELDS = ("ref", "tab", "leaf", "mark", "code", "arg", "result", "has_bill")
MN = {"offset": 136, "details": 137, "paint": 138, "tab_wave": 140}
CANVAS = {"source": 0, "style": 18, "tabs_y": 320, "focus": 72, "title": 108, "tab": 188, "entries": 323, "top": 321, "bottom": 322,
          "visible": 324, "header": 326, "subtitle": 328, "subtitle_text": 329}
NAV_COMMON = {"OP_READ", "OP_PLAN", "OP_STATION", "OP_LOCATE", "OP_TOWN", "OP_TRACE",
              "OP_ATLAS", "OP_COMMAND", "OP_ENTER", "OP_STREET"}
NAV_DIRECT = {"ACT_BUY_GOOD", "ACT_SELL_GOOD"}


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


def labels(game):
    return [(PAGES.get(op, OP.get(op, "REVIEW" if op >= E["OP_REVIEW"] else "ACTION")),
             BY_ACTION.get(op - (E["OP_REVIEW"] if op >= E["OP_REVIEW"] else E["OP_ACTION"]))
             if op >= E["OP_ACTION"] else arg,
             arg, game.lines()[game.u("row", i)])
            for i, (op, arg) in enumerate(game.options())]


def signature(game):
    page = name(game)
    contextual = {"BAD", "CONFIRM", "FREIGHT", "HOURS_REVIEW", "NEWS", "TRACE"}
    identity = [game.u(k) if k not in {"code", "arg", "result"} or page in contextual
                else 0 for k in FIELDS]
    if page in MAPS:
        identity.append(game.u("city") if page == "TOWN" else game.r("focus"))
    return (page, *identity, mn(game, "details") if mn(game, "details") == 15
            else mn(game, "details") >> 4, mn(game, "paint"))


def read_state(game):
    paint = mn(game, "paint")
    data = dict(page=name(game), cursor=game.u("cursor"), choices=game.u("choices"),
                view=game.m[game.s["_menu_view"]], paint=paint,
                offset=mn(game, "offset"), details=mn(game, "details"),
                invalid=game.u("invalid"), tabs=game.u("tabs"), leaves=game.u("leaves"),
                first_row=game.u("start"), scroll=bool(game.u("bar")),
                focus=canvas(game, "focus", game.u("cursor")) if paint in (1, FORM) else None,
                top=canvas(game, "top") if paint in (1, FORM) else None,
                title=text_at(game, "title") if paint in (1, FORM) else None,
                subtitle=text_at(game, "subtitle_text") if paint == 1 else None,
                visible=canvas(game, "visible") if paint in (1, FORM) else None,
                tab_labels=[text_at(game, "tab", i, 20) for i in range(min(6, game.u("tabs")))]
                if paint in (1, FORM) and game.u("tabs") > 1 else [],
                reading_more=bool(canvas(game, "entries")) if paint == 2 else False,
                options=labels(game), lines=game.lines())
    data.update({k: game.u(k) for k in FIELDS})
    return data


def verify(game, state):
    faults = []
    if state["invalid"]:
        faults.append(f'U.invalid={state["invalid"]}')
    if state["choices"] > 12 or state["cursor"] >= max(1, state["choices"]):
        faults.append("Choice count or cursor exceeds Album bounds")
    if any(op == E["PG_NONE"] for op, _ in game.options()):
        faults.append("The list contains an unbound destination")
    if state["paint"] == 1:
        expected_start = 0 if state["page"] in {"DESK", "SETTINGS"} else (5, 10, 0)[state["view"]]
        if state["first_row"] != expected_start:
            faults.append("List does not use the selected layout")
        if (state["leaves"] > 1 or state["choices"] > state["visible"]) and not state["scroll"]:
            faults.append("List continuation has no scrollbar")
        if not (state["top"] <= state["focus"] < 16):
            faults.append("Focused option has no visible canvas row")
        if "" in state["tab_labels"] or any(t.isdigit() for t in state["tab_labels"]):
            faults.append("Blank or fallback numeric tab title")
        if not state["choices"]:
            faults.append("Empty action list")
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


def boot(game, profile, tips=False):
    route = ["start", "a"]
    press(game, "start")
    assert game.page == "RESUME", name(game)
    press(game, "a")
    if name(game) == "LESSON":
        close_linked_tip(game)
        route.append("b (dismiss linked lesson)")
    press(game, "start")
    route.extend(["start", "pick-menu-layout", f"pick-{profile}"])
    assert game.page == "GUIDE", name(game)
    choice(game, "PG_TERMS")
    assert name(game) == "SETTINGS", name(game)
    choice(game, "OP_RULE", SETTING[profile])
    assert game.m[game.s["_menu_view"]] == SETTING[profile]
    press(game, "b")
    route.append("b")
    if tips is not None and bool(game.r("tutor")) != tips:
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
    stats = dict(page=page, ref=ref, order=order, terms=0, continuations=0, linked=0, routes=0,
                 compact=False)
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
            require(canvas(game, "source", row) == i and style in {4, 6}, stage,
                    f"choice {i} has no matching painted label")
            if style == 6:
                require(row < 16 and canvas(game, "style", row + 1) == 7 and row + 1 not in rows,
                        stage, f"choice {i} overlaps another row")
            elif style == 4:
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


def explore(game, route, output, limit):
    queue = deque([(snapshot(game), route)])
    queued = set()
    visited = set()
    states = []
    faults = []
    edges = []
    variants = {}
    captured = set()
    forms = []
    documents_supported = "_menu_document" in game.s

    def add(state, button, follow=True, label=None, priority=False):
        code = signature(game)
        path = route + [button if label is None else f"{button} ({label})"]
        edges.append(dict(source=state, button=button, label=label, target=code))
        base = code[0], code[2], code[3], code[-2], code[-1]
        group = variants.setdefault(base, set())
        if (follow and len(group) < 4 and code != state and code not in visited
                and code not in queued and code[0] not in OUT_OF_SCOPE):
            group.add(code)
            queue_func = queue.appendleft if priority else queue.append
            queue_func((snapshot(game), path))
            queued.add(code)

    while queue and len(visited) < limit:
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
            continue
        state = read_state(game)
        states.append(dict(route=route, **state))

        def audit(cur_route):
            state = read_state(game)
            bad = verify(game, state)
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

        def inspect_entry(label, origin, opening, cursor, order=None, exchange=False):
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
            document = documents_supported and name(game) in DOCUMENTS and (
                order is not None or game.u("tab") == 0
            )
            if order is None and not (exchange or document):
                return
            if campaign_position(game) != opening:
                fault("Opening a quote changed cash, quarter, shift or location")
            if document:
                forms.append(dict(route=entry, **check_document(game, fault)))
            if document or (order is not None and name(game) == "CONFIRM") or (exchange and game.u("mark")):
                press(game, "b")
                if signature(game) != origin or game.u("cursor") != cursor:
                    fault(f"Cancel did not restore {page} focus at row {cursor}")
                if campaign_position(game) != opening:
                    fault("Cancelling the quote changed cash, quarter, shift or location")

        audit(route)
        if page in MAPS:
            opening = campaign_position(game)
            cursor = game.u("cursor")
            press(game, "a")
            add(key, "a")
            inspect_entry("map selection", key, opening, cursor)
            restore(game, data)
            press(game, "select")
            add(key, "select")
            continue
        if page in OUT_OF_SCOPE:
            continue
        if state["tabs"] > 1 and (state["paint"] != 2 or state["details"] & 15 == 15) and not state["mark"]:
            restore(game, data)
            press(game, "right")
            add(key, "right", priority=True)
        if state["paint"] == 2:
            restore(game, data)
            for i in range(max(state["choices"], 1)):
                press(game, "down")
                if signature(game) != key:
                    add(key, "down", label=f"{i+1} presses", priority=True)
                    break
            continue
        restore(game, data)
        if not hover(game, 0):
            restore(game, data)
        for index, (op, arg) in enumerate(game.options()):
            if not hover(game, index):
                break
            audit(route + [f"focus {index}"])
            row = game.lines()[game.u("row", index)]
            if op >= E["OP_REVIEW"] or (op < E["PG_TOTAL"] and PAGES[op] not in OUT_OF_SCOPE) or (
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
                inspect_entry(row, origin, opening, cursor, order=order, exchange=exchange)
                restore(game, focused)
        if state["leaves"] > 1 and state["leaf"]+1 < state["leaves"]:
            press(game, "down")
            add(key, "down", label="next chunk", priority=True)
        if page not in ("RESUME", "CLASH", "END", "DESK"):
            restore(game, data)
            press(game, "select")
            add(key, "select")
    return dict(states=states, faults=faults, edges=edges, forms=forms, pending=len(queue),
                cap=limit, stack_low=hex(game.min_sp))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True, help="ROM with adjacent .noi symbols")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--checkpoint", choices=CHECKPOINTS, required=True)
    parser.add_argument("--profile", choices=SETTING, default="quarter")
    parser.add_argument("--limit", type=int, default=160)
    args = parser.parse_args()
    ram = ROOT / "acceptance" / CHECKPOINTS[args.checkpoint]
    game = Run(args.output, ram.read_bytes(), trace=False, rom=args.rom)
    try:
        route = boot(game, args.profile)
        game_metadata = dict(seed=game.r("seed"), turn=game.r("turn"), cash=game.r("cash"))
        automatic_tips = bool(game.r("tutor"))
        report = explore(game, route, args.output, args.limit)
        report.update(rom_sha256=digest(args.rom), symbols_sha256=digest(args.rom.with_suffix(".noi")),
                      journal=CHECKPOINTS[args.checkpoint], journal_sha256=digest(ram),
                      profile=args.profile, campaign=game_metadata,
                      setup=route, automatic_tips=automatic_tips)
        (args.output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    finally:
        game.p.stop(save=False)


if __name__ == "__main__":
    main()
