#!/usr/bin/env python3
"""Record native control edges and exact return probes for the Hours edition."""
import argparse
from collections import Counter, deque
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import resource
import sys
from zlib import compress, decompress

ROOT = Path(__file__).resolve().parents[4]
spec = spec_from_file_location("edition_sweep", ROOT / "acceptance/undertaking-edition/audit/routes/sweep.py")
native = module_from_spec(spec)
spec.loader.exec_module(native)

E = native.E
MAPS = native.MAPS
DIRECTIONS = ("up", "down", "left", "right")
COMMON = {
    "OP_ATLAS", "OP_BACK", "OP_CODEX", "OP_COMMAND", "OP_DESK", "OP_ENTER",
    "OP_HERE", "OP_LEAVE", "OP_LOCATE", "OP_PLAN", "OP_READ", "OP_SAFE",
    "OP_STATION", "OP_STREET", "OP_TOWN", "OP_TRACE",
}
ORDER_FORMS = native.DOCUMENTS | {"RESTORE", "RESTART"}
SUBJECT_PAGES = {"GOOD", "MINE", "NOTE", "ORDERS", "OVERVIEW", "PLANS", "REPORT",
                 "RISK", "SECURITY", "SHEET", "STATION", "UPKEEP", "WELL"}
POINTER = (
    "page", "ref", "tab", "leaf", "cursor", "focus", "choice_row", "paint", "details",
    "offset", "mark", "contextual", "map_focus", "lens", "anchor", "deed",
)
LIBRARY_PAINT = 4
RETURN_POINT_WIDTH = 11
EXCHANGE = {"ACT_BUY_GOOD", "ACT_SELL_GOOD"}


def page_name(number):
    return "LESSON" if number == E["PG_HOURS_REVIEW"] else native.page_name(number)


def campaign(game):
    position = dict(zip(
        ("cash", "turn", "where", "home", "travelling", "active", "quarter"),
        native.campaign_position(game),
    ))
    position.update({
        field: game.r(field)
        for field in ("seed", "receipts", "expenses", "extracted", "crafted", "borrowed", "ending", "route", "round")
    })
    position["inventory"] = [game.r("inventory", i) for i in range(E["GOODS"])]
    return position


def context(game):
    page = native.signature(game)[0]
    if page == "FIELD":
        return dict(page=page, raw_page=game.page, history=[], depth=0,
                    where=game.r("where"), active=game.r("active"))
    state = {key: game.u(key) for key in (
        "ref", "tab", "leaf", "cursor", "code", "arg", "result", "has_bill",
        "city", "anchor", "mark", "depth", "draft", "open_cash", "intro", "flags",
    )}
    state.update(page=page, raw_page=game.page, paint=native.mn(game, "paint"),
                 details=native.mn(game, "details"), offset=native.mn(game, "offset"),
                 lens=game.u("overlay"), region_focus=game.r("focus"),
                 invalid=game.u("invalid"), history=[])
    state["choice_row"] = game.u("row", state["cursor"]) if state["cursor"] < game.u("choices") else None
    state["focus"] = (native.canvas(game, "focus", state["cursor"])
                      if state["paint"] in {native.LIST, native.FORM} and state["cursor"] < 12
                      else None)
    state["map_focus"] = dict(TOWN=state["city"], WORLD=state["region_focus"],
                              TRACE=state["region_focus"], RECIPES=state["ref"]).get(page)
    action_values = ("code", "arg", "result", "has_bill", "draft", "open_cash")
    state["contextual"] = ([state[key] for key in action_values]
                           if page in {"BAD", "CONFIRM", "NEWS", "FREIGHT", "TRACE"}
                           or page == "GOOD" and state["mark"] else [])
    state["deed"] = [state["draft"], state["intro"]] if page == "ORIGIN" else None
    offset, width = native.TABLE["Album"]["back"]
    first = game.s["_album"] + offset
    assert offset + state["depth"] * width <= native.TABLE["Album"]["opcode"][0]
    for i in range(state["depth"]):
        at = first + width * i
        raw_page, ref, pointer, tab = game.m[2, at:at + width]
        at = game.s["_menu_state"] + RETURN_POINT_WIDTH * i
        mark, code, arg, origin, flags, bill, result, lo_draft, hi_draft, lo_cash, hi_cash = game.m[
            2, at:at + RETURN_POINT_WIDTH]
        state["history"].append(dict(
            page=page_name(raw_page), page_id=raw_page, ref=ref, pointer=pointer, tab=tab,
            mark=mark, code=code, arg=arg, offset=origin, details=flags, has_bill=bill, result=result,
            draft=lo_draft | hi_draft << 8, open_cash=lo_cash | hi_cash << 8,
        ))
    return state


def pointer(state):
    data = {key: state.get(key) for key in POINTER}
    if state["page"] not in {"TOWN", "WORLD", "TRACE"}:
        data.update(lens=None, anchor=None)
    return data


def selection(game):
    index = game.u("cursor")
    opts = game.options()
    if index >= len(opts):
        return None
    op, arg = opts[index]
    row = game.u("row", index)
    library_icon = native.mn(game, "paint") == LIBRARY_PAINT
    command = "CODEX" if library_icon else page_name(op) or native.OP.get(op)
    action = None
    if not library_icon and op >= E["OP_ACTION"]:
        review = op >= E["OP_REVIEW"]
        command = "REVIEW" if review else "ACTION"
        action = native.BY_ACTION.get(op - E["OP_REVIEW" if review else "OP_ACTION"])
    at = game.s["_album"] + native.TABLE["Album"]["line"][0] + row * 40
    label = (bytes(game.m[2, at:at + 40]).split(b"\0")[0].decode("ascii", "replace")
             if row < 18 else "")
    return dict(index=index, row=row, opcode=op, command=command, action=action, arg=arg, label=label,
                encoding="codex-icon" if library_icon else "menu-opcode")


def action_class(state, picked):
    page = state["page"]
    if page == "ORIGIN":
        return "deed-sign"
    if page == "GOOD" and state["mark"]:
        return "receipt" if state["mark"] & 128 else "exchange-sign"
    if page in MAPS:
        return "map-selection"
    if picked is None:
        return "no-selection"
    command = picked["command"]
    if command == "ACTION":
        if page == "GOOD" and picked["action"] in EXCHANGE and not state["mark"]:
            return "quote-open"
        return "commit"
    if command == "REVIEW":
        return "quote-open"
    if command == "OP_ACCEPT":
        return "commit"
    if command in {"OP_NEW", "OP_LOAD", "OP_SAVE"}:
        return {"OP_NEW": "restart", "OP_LOAD": "restore", "OP_SAVE": "save"}[command]
    if command == "OP_SOUND" or (command == "OP_TUTOR" and not picked["arg"]):
        return "setting"
    if command == "OP_ENTER":
        return "live-entry"
    if command == "OP_BACK":
        return "back"
    if command == "OP_READ" or command in {"CODEX", "MANUAL", "OP_CODEX", "LESSON", "PRIMER"}:
        return "read"
    if 0 < picked["opcode"] < E["PG_TOTAL"] or command in COMMON or (
            command == "OP_TUTOR" and picked["arg"]):
        return "link"
    return "unknown-action"


WITHHELD = {
    "deed-sign": "A would sign and initialize a new deed",
    "exchange-sign": "A would authorize the current quantity",
    "commit": "A can execute a campaign order",
    "restart": "A would start or replace a deed",
    "restore": "A would replace the current campaign with saved data",
    "save": "A may write the cartridge journal",
    "setting": "A would change settings and affect subsequent routes",
    "unknown-action": "No review-only control contract has been established",
}


class Observer:
    def __init__(self, game, out, limit, map_steps, families=False):
        self.game = game
        self.out = out
        self.limit = limit
        self.map_steps = map_steps
        self.families = families
        self.queue = deque()
        self.queue_bytes = 0
        self.peak_queue_bytes = 0
        self.queued = {}
        self.states = []
        self.edges = []
        self.boundaries = []
        self.faults = []
        self.lcd_witnesses = {}
        self.captured_faults = set()
        self.return_cache = {}
        self.map_sampled = set()
        self.buttons_sampled = set()
        self.active_input = None

    def fault(self, message, route, before, after=None, screenshot=False):
        key = (before["page"], before.get("tab"), before.get("leaf"), message)
        if screenshot and key in self.captured_faults:
            return
        item = dict(route=route, page=before["page"], faults=[message], source_context=before)
        if after is not None:
            item["target_context"] = after
        if screenshot and len(self.captured_faults) < 32:
            self.captured_faults.add(key)
            shot = f"fault-{len(self.captured_faults):02d}-{before['page'].lower()}.png"
            native.render(self.game, self.out / shot)
            item["screenshot"] = shot
        self.faults.append(item)

    def enqueue(self, route, mode="page"):
        game = self.game
        signature = native.signature(game)
        page = signature[0]
        if page == "FIELD":
            return "live-boundary"
        # Some builders change the exposed options based on their parent.
        options = tuple(game.options())
        details = native.mn(game, "details")
        if self.families:
            location = game.u("ref") if page in SUBJECT_PAGES else None
            if page in MAPS:
                location = dict(TOWN=game.u("city"), WORLD=game.r("focus"),
                                TRACE=game.u("mark"), RECIPES=game.u("ref"))[page]
            if page == "CONFIRM":
                location = game.u("code")
            key = (page, location, game.u("tab"), game.u("leaf"), native.mn(game, "paint"), details,
                   bool(game.u("mark")), game.u("anchor") != 255 if page == "WORLD" else None,
                   tuple(op for op, _ in options))
        else:
            key = signature + (options, details)
        if mode in {"map-move", "map-lens"} and key[0] != "RECIPES":
            if not self.map_steps:
                return "map-movement-boundary"
            steps = 0
            for button in reversed(route):
                if button not in (*DIRECTIONS, "a+b"):
                    break
                steps += 1
            if steps > self.map_steps:
                return "map-movement-boundary"
        if key in self.queued:
            return "already-queued" if self.queued[key] == signature else "equivalent-representative"
        self.queued[key] = signature
        data = compress(native.snapshot(game), 1)
        self.queue_bytes += len(data)
        self.peak_queue_bytes = max(self.peak_queue_bytes, self.queue_bytes)
        self.queue.append((data, route))
        return "queued"

    def record(self, route, button, *, permit=False, enqueue=True, probe=True):
        game = self.game
        source = context(game)
        source_key = native.signature(game)
        picked = selection(game) if button == "a" and source["page"] != "FIELD" else None
        kind = action_class(source, picked) if button == "a" else (
            {"b": "back", "start": "hub", "select": "hub", "hold-b": "escape", "a+b": "map-lens"}.get(button, "direction"))
        if kind in WITHHELD and not permit:
            self.boundaries.append(dict(source=source_key, source_context=source, selection=picked,
                                        route=route + [button], button=button, kind=kind, reason=WITHHELD[kind]))
            return None
        self.active_input = route + [button]
        before = campaign(game)
        start_frame = game.p.frame_count
        controls = tuple(game.options())
        if button == "a+b":
            game.p.button("a", delay=8)
            game.p.button("b", delay=8)
            native.settle(game)
        else:
            native.press(game, button)
        target = context(game)
        target_key = native.signature(game)
        after = campaign(game)
        if kind == "direction":
            if source["page"] in MAPS:
                kind = "map-move"
            elif source["page"] == "GOOD" and source["mark"]:
                kind = "quote-quantity"
            elif source["page"] == "ORIGIN":
                kind = "deed-edit"
            elif source["tab"] != target.get("tab"):
                kind = "tab"
            elif source["leaf"] != target.get("leaf") or source["details"] != target.get("details"):
                kind = "continuation"
            else:
                kind = "focus"
        elif button == "b" and source["page"] == target["page"] == "WORLD" and (
                source["anchor"] < E["STATIONS"] and target["anchor"] == 255
                and source["map_focus"] == target["map_focus"] and source["history"] == target["history"]):
            kind = "anchor-cancel"
        elif button == "a" and target["page"] in ORDER_FORMS and kind == "link":
            kind = "quote-open" if target["page"] in native.DOCUMENTS else "prompt-open"
        elapsed_frames = game.p.frame_count - start_frame
        edge = dict(source=source_key, target=target_key, button=button,
                    label=picked["label"] if picked else None,
                    source_context=source, target_context=target, selection=picked,
                    route=route + [button], kind=kind, campaign_before=before, campaign_after=after,
                    elapsed_frames=elapsed_frames)
        if button == "a" and target["page"] in ORDER_FORMS | {"GOOD"} and kind in {"quote-open", "prompt-open"}:
            edge["form_lines"] = game.lines()
        self.edges.append(edge)
        if source["page"] == "FIELD" and button == "start" and target["page"] == "RESUME":
            edge["kind"] = kind = "title-entry"
        if permit and kind in WITHHELD:
            edge["isolated_commit"] = True
        if before != after and kind not in WITHHELD and kind not in {"live-entry", "title-entry"}:
            changed = [field for field in before if before[field] != after[field]]
            self.fault(f"Unsigned control changed {', '.join(changed)}", edge["route"], source, target)
        if target.get("invalid"):
            self.fault(f"U.invalid={target['invalid']}", edge["route"], target, screenshot=True)
        if button == "a" and source["page"] in {"TOWN", "WORLD"}:
            expected = (("REGION", source["map_focus"])
                        if source["page"] == "WORLD" and source["anchor"] == 255 else None)
            if source["page"] == "TOWN":
                cell = source["map_focus"]
                visiting = before["where"] == E["CITY"] and not before["travelling"]
                expected = (("WELL", 0) if visiting and cell == native.WELL_CELL else
                            ("STATION", 0) if visiting and cell == native.STATION_CELL else ("OVERVIEW", cell))
            if expected and (target["page"], target.get("ref")) != expected:
                self.fault(f"Map action expected {expected}", edge["route"], source, target)
        if enqueue:
            edge["disposition"] = self.enqueue(edge["route"], kind) if (
                pointer(source) != pointer(target) and kind != "focus"
            ) else "focus-within-state" if kind == "focus" else "unchanged"
        else:
            edge["disposition"] = "scripted"
        if probe and button in {"a", "select", "start"} and kind not in WITHHELD and (
                target["depth"] > source["depth"] or (
                    kind == "quote-open" and target["page"] in ORDER_FORMS | {"GOOD"}) or (
                    picked and picked["command"] == "OP_READ" and target["details"])):
            self.probe_return(edge, controls)
        return edge

    def probe_return(self, opening, source_controls):
        game = self.game
        source = opening["source_context"]
        target = opening["target_context"]
        # Preserve repeats from different callers and active return bookmarks.
        key = (opening["source"], opening["target"], source["cursor"],
               tuple((item["page"], item["ref"], item["pointer"], item["tab"])
                     for item in target["history"][-2:]))
        if key in self.return_cache:
            opening["return_probe"] = {"reused_route": self.return_cache[key]}
            return
        data = native.snapshot(game)
        returned = self.record(opening["route"], "b", enqueue=False, probe=False)
        if returned["kind"] == "anchor-cancel":
            returned["disposition"] = "anchor-cancel"
            opening["anchor_cancel"] = returned["route"]
            returned = self.record(returned["route"], "b", enqueue=False, probe=False)
        self.return_cache[key] = returned["route"]
        returned.update(kind="return-probe", disposition="return-probe")
        observed = returned["target_context"]
        expected = pointer(source)
        same_history = source["history"] == observed["history"]
        matched = (expected == pointer(observed) and source_controls == tuple(game.options())
                   and opening["campaign_before"] == returned["campaign_after"] and same_history)
        opening["return_probe"] = dict(expected=expected, observed=pointer(observed), matched=matched,
                                       source_options=source_controls, restored_options=game.options(),
                                       expected_depth=source["depth"], observed_depth=observed["depth"],
                                       same_history=same_history,
                                       route=returned["route"])
        if not matched:
            self.fault("B did not restore the exact opening focus and unsigned campaign",
                       returned["route"], source, observed)
        native.restore(game, data)

    def expand(self, route):
        game = self.game
        state = native.read_state(game)
        point = context(game)
        self.states.append(dict(route=route, signature=native.signature(game), context=point, **state))
        page = state["page"]
        if page not in self.lcd_witnesses:
            shot = f"lcd-{page.lower()}.png"
            native.render(game, self.out / shot)
            self.lcd_witnesses[page] = dict(screenshot=shot, route=route, context=point)
        for message in native.verify(game, state):
            if state["paint"] == LIBRARY_PAINT and message == "The list contains an unbound destination":
                # In this mode the opcode byte contains a sprite icon, including zero.
                continue
            self.fault(message, route, point, screenshot=True)
        data = native.snapshot(game)
        category = (page, state["paint"], bool(state["mark"]), (state["details"] & 15) == 15)
        fresh_class = category not in self.buttons_sampled
        self.buttons_sampled.add(category)
        buttons = ["b", "start", "select"] if fresh_class else []
        if page not in MAPS:
            if state["tab"] or state["mark"] or page == "ORIGIN":
                buttons.append("left")
            if state["tab"] + 1 < state["tabs"] or state["mark"] or page == "ORIGIN":
                buttons.append("right")
        for button in buttons:
            self.record(route, button)
            native.restore(game, data)
        if page in MAPS:
            self.record(route, "a")
            native.restore(game, data)
            category = (page, point["anchor"] != 255, point["lens"])
            if self.map_steps or category not in self.map_sampled:
                self.map_sampled.add(category)
                for button in (*DIRECTIONS, *(("a+b",) if page != "RECIPES" else ())):
                    self.record(route, button, probe=False)
                    native.restore(game, data)
            return
        if (page == "GOOD" and point["mark"]) or page == "ORIGIN" or not state["choices"]:
            for button in ("a", "up", "down"):
                self.record(route, button)
                native.restore(game, data)
            return
        focus_route = route
        for _ in range(min(point["cursor"], 12)):
            edge = self.record(focus_route, "up", probe=False)
            if edge["kind"] != "focus" or pointer(edge["source_context"]) == pointer(edge["target_context"]):
                break
            focus_route = edge["route"]
        if game.u("cursor") == 0 and (fresh_class or state["leaf"] or state["details"] >> 4):
            focused = native.snapshot(game)
            self.record(focus_route, "up", probe=False)
            native.restore(game, focused)
        for _ in range(state["choices"]):
            focused = native.snapshot(game)
            self.record(focus_route, "a")
            native.restore(game, focused)
            edge = self.record(focus_route, "down", probe=False)
            if edge["kind"] != "focus" or pointer(edge["source_context"]) == pointer(edge["target_context"]):
                break
            focus_route = edge["route"]

    def explore(self, route):
        self.enqueue(route)
        while self.queue and (self.limit is None or len(self.states) < self.limit):
            data, route = self.queue.popleft()
            self.queue_bytes -= len(data)
            native.restore(self.game, decompress(data))
            try:
                self.expand(route)
            except (RuntimeError, AssertionError) as error:
                (self.out / "unsettled.json").write_text(json.dumps(
                    dict(route=route, active_input=self.active_input, error=str(error)), indent=2) + "\n")
                raise
            if len(self.states) % 50 == 0:
                print(f"{len(self.states)} representatives, {len(self.queue)} pending, "
                      f"{len(self.edges)} edges, {self.queue_bytes >> 20} MiB snapshots, "
                      f"{rss_bytes() >> 20} MiB peak RSS", flush=True)


def rss_bytes():
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak if sys.platform == "darwin" else peak * 1024


def boot(game, tips=False):
    route = []

    def tap(button):
        native.press(game, button)
        route.append(button)

    tap("start")
    assert game.page == "RESUME", game.dump()
    tap("a")
    if native.name(game) == "LESSON":
        native.close_linked_tip(game)
        route.append("b")
    if tips is not None and bool(game.r("tutor")) != tips:
        tap("start")
        assert game.page == "GUIDE", game.dump()
        tap("right")
        for op in ("PG_TUTOR", "OP_TUTOR"):
            index = game.find(op, 0)
            if index is None:
                continue
            for _ in range(12):
                cursor = game.u("cursor")
                if cursor == index:
                    break
                tap("down" if cursor < index else "up")
            assert game.u("cursor") == index, game.dump()
            tap("a")
        assert bool(game.r("tutor")) == tips, game.dump()
        if game.page == "TUTOR":
            tap("b")
        tap("b")
    return route


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--checkpoint", choices=native.CHECKPOINTS, required=True)
    parser.add_argument("--limit", type=int, help="Stop after this many representatives")
    parser.add_argument("--families", action="store_true", help="Explore a representative of each configured menu family and control shape")
    parser.add_argument("--map-steps", type=int, choices=(0, 1), default=0,
                        help="Also enqueue the neighboring cells at each route's map entry")
    args = parser.parse_args()
    if not args.rom.is_file() or not args.rom.with_suffix(".noi").is_file():
        parser.error("--rom requires the linked cartridge and its adjacent .noi file")
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    ram = ROOT / "acceptance" / native.CHECKPOINTS[args.checkpoint]
    game = native.Run(args.output, ram.read_bytes(), trace=False, rom=args.rom)
    try:
        route = boot(game)
        report = Observer(game, args.output, args.limit, args.map_steps, args.families)
        report.explore(route)
        pages = Counter(state["page"] for state in report.states)
        inventory = {str(i): page_name(i) for i in native.PAGES}
        result = dict(
            format="undertaking-native-menu-2", checkpoint=args.checkpoint, setup=route,
            rom_sha256=native.digest(args.rom), symbols_sha256=native.digest(args.rom.with_suffix(".noi")),
            journal=native.CHECKPOINTS[args.checkpoint], journal_sha256=native.digest(ram),
            states=report.states, edges=report.edges, boundaries=report.boundaries, faults=report.faults,
            lcd_witnesses=report.lcd_witnesses, coverage=pages, inventory=inventory,
            pending=len(report.queue), queue_closed=not report.queue, cap=args.limit,
            map_steps=args.map_steps, families=args.families, stack_low=hex(game.min_sp),
            peak_rss_bytes=rss_bytes(), peak_queue_bytes=report.peak_queue_bytes,
        )
        with (args.output / "report.json").open("w") as stream:
            json.dump(result, stream, ensure_ascii=False, separators=(",", ":"))
            stream.write("\n")
        print(f"{len(report.states)} representatives, {len(report.edges)} real edges, "
              f"{len(report.boundaries)} withheld actions, {len(report.faults)} checks flagged, "
              f"{len(report.queue)} pending")
    finally:
        game.p.stop(save=False)


if __name__ == "__main__":
    main()
