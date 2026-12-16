#!/usr/bin/env python3
"""Witness Hours field inspection, construction, and Journal returns."""

from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import re

from sweep import E, ROOT, action_class, campaign, context, native, selection
from deep_test import Lens
from native import ACTIVE, BUILD, CONFIRM_BUILD, CONTEXT, FIELD, INFO, TITLE


JOURNAL = "undertaking-first-shift/lessons/checkpoints/a-spare-hand.sav"
VIEWS = {
    (TITLE, FIELD): "TITLE",
    (ACTIVE, FIELD): "FIELD",
    (ACTIVE, CONTEXT): "FIELD_COMMAND",
    (ACTIVE, INFO): "FIELD_INFO",
    (ACTIVE, BUILD): "FIELD_BUILD",
    (ACTIVE, CONFIRM_BUILD): "FIELD_BUILD",
}
PRESS_FRAMES = 4
PANEL_WAIT = 22
BOOK_WAIT = 65


class LinkedLens(Lens):
    def rom_span(self, label, count):
        return bytes(self.read(label, count))


class FieldTrace:
    def __init__(self, game):
        self.game = game
        self.lens = LinkedLens(game)
        self.route = []
        self.checks = []
        self.edges = []
        self.lcd = {}
        self.current = self.observe()

    def observe(self):
        game = self.game
        if game.settled():
            assert not game.u("invalid"), game.dump()
            state = context(game)
            read = native.read_state(game)
            state.update({key: read[key] for key in ("lines", "options", "title", "tabs", "leaves", "tab_labels")})
            return native.signature(game), state

        assert game.house(native.intro.PAGE) == native.intro.FIELD
        x, y, _, cursor, mode, interaction = game.m[game.ui:game.ui + 6]
        page = VIEWS[mode, interaction]
        adjacent = dict(ui_mode=mode, interaction=interaction)
        state = dict(page=page, raw_page=game.page, depth=0, history=[], adjacent=adjacent)
        if page == "TITLE":
            return (page, *([0] * 10)), state

        view = self.lens.view()
        assert view["reticle"] == [x, y] and not view["fallback_reason"], view
        scale, origin = view["scale"], [view["x"], view["y"]]
        where, active = game.r("where"), game.r("active")
        state.update(where=where, active=active, map_focus=[x, y], lens=scale, lines=[])
        adjacent.update(origin=origin, panel_phase=self.lens.panel_phase())
        if interaction == FIELD:
            return ("FIELD", where, active), state

        state["cursor"] = cursor
        state["lines"] = [" ".join(row.split()) for row in self.lens.menu_text()]
        if interaction in (CONTEXT, BUILD):
            row, = self.lens.focused_menu_rows()
            state.update(choice_row=row, focus=state["lines"][row])
        # Keep Album fields neutral. The native interaction distinguishes
        # the palette and the quote even when they share a model page.
        return (page, *([0] * 8), interaction, *origin, 0, 0), state

    def settled(self):
        game = self.game
        if game.settled():
            return not native.mn(game, "tab_wave")
        if game.house(native.intro.PAGE) != native.intro.FIELD:
            return False
        mode, interaction = game.m[game.ui + 4:game.ui + 6]
        phase = 0 if interaction == FIELD else 4
        return (mode == ACTIVE and self.lens.ready() and self.lens.panel_phase() == phase
                and not game.m[game.s["_mine_panel_rows_pending"]] and self.lens.pad_matches(""))

    def tap(self, button, *, wait=PANEL_WAIT):
        game = self.game
        source_key, source = self.current
        before = campaign(game)
        picked = None
        label = None
        if button == "a":
            if game.settled():
                picked = selection(game)
                label = picked["label"] if picked else None
            else:
                label = source.get("focus")
                if source["page"] == "FIELD_INFO":
                    label = source["lines"][-1].split(" B BACK")[0].strip()
        frame = game.p.frame_count
        game.p.button_press(button)
        game.advance(PRESS_FRAMES)
        game.p.button_release(button)
        game.advance(wait - PRESS_FRAMES)
        game.wait(self.settled, 180)
        self.current = self.observe()
        target_key, target = self.current
        self.route.append(button)
        if source["page"] == "TITLE":
            kind = "title-entry"
        elif button == "b":
            kind = "back"
        elif button == "start":
            kind = "hub"
        elif button != "a":
            kind = "map-move" if source["page"] == "FIELD" else "focus"
        elif source["page"] == "RESUME":
            kind = action_class(source, picked)
        elif target.get("adjacent", {}).get("interaction") == CONFIRM_BUILD:
            kind = "quote-open"
        else:
            kind = "live-entry"
        edge = dict(source=source_key, target=target_key, button=button, label=label, selection=picked,
                    source_context=source, target_context=target, kind=kind, route=list(self.route),
                    campaign_before=before, campaign_after=campaign(game),
                    controller_boundary="adjacent" in source or "adjacent" in target,
                    frame=frame, press_frames=PRESS_FRAMES, elapsed_frames=game.p.frame_count - frame)
        if kind == "restore":
            edge["isolated_commit"] = True
        if kind == "quote-open":
            edge["form_lines"] = target["lines"]
        self.edges.append(edge)
        return target

    def expect(self, page, *words, interaction=None, cell=None, focus=None):
        state = self.current[1]
        assert state["page"] == page, state
        if interaction is not None:
            assert state["adjacent"]["interaction"] == interaction, state
        if cell is not None:
            assert state["map_focus"] == list(cell), state
        if focus is not None:
            assert state["focus"] == focus, state
        for text in words:
            assert any(text in line for line in state["lines"]), (text, state)
        return state

    def note(self, label, **evidence):
        self.checks.append(dict(label=label, passed=True, route=list(self.route), **evidence))

    def shot(self, name):
        image = self.game.p.screen.image.convert("RGB")
        assert image.size == (160, 144) and len(image.getcolors(160 * 144)) > 3, name
        path = self.game.out / f"{name}.png"
        image.save(path)
        checksum = native.digest(path)
        self.lcd[name] = dict(file=path.name, sha256=checksum, route=list(self.route))
        return checksum

    def reticle(self, cell):
        state = self.expect("FIELD")
        x, y = state["map_focus"]
        tx, ty = cell
        for delta, inc, dec in ((tx - x, "right", "left"), (ty - y, "down", "up")):
            for _ in range(abs(delta)):
                self.tap(inc if delta > 0 else dec)
        return self.expect("FIELD", cell=cell)

    def restore(self, before, *, pixels=None, capture=None):
        after = self.tap("b")
        keys = ("page", "where", "active", "map_focus", "lens", "cursor", "focus", "lines", "adjacent")
        expected = {key: before.get(key) for key in keys}
        observed = {key: after.get(key) for key in keys}
        edge = self.edges[-1]
        edge["return_probe"] = dict(expected=expected, observed=observed,
                                    source_options=before["lines"], restored_options=after["lines"],
                                    expected_depth=before["depth"], observed_depth=after["depth"],
                                    matched=expected == observed,
                                    route=edge["route"], witness="actual-player-back")
        assert observed == expected, (expected, observed)
        if pixels:
            assert self.shot(capture) == self.lcd[pixels]["sha256"], pixels
        self.note(f"B restores {before.get('focus') or before['page']}", bookmark=observed)

    def mine_position(self):
        snapshot = self.lens.snapshot()
        return dict(campaign=campaign(self.game), mine=snapshot.mine,
                    topology=self.lens.topology_identity())


def journey(trace):
    game = trace.game
    trace.tap("a", wait=BOOK_WAIT)
    trace.expect("RESUME", "Last entry   Shift 2", "Resume the House")
    trace.tap("a", wait=BOOK_WAIT)
    trace.expect("MINE", "Nine Bells", "Enter live mine")
    index = game.find("OP_ENTER")
    assert index is not None and game.u("cursor") <= index
    for _ in range(index - game.u("cursor")):
        trace.tap("down")
    trace.tap("a", wait=BOOK_WAIT)
    lift = trace.expect("FIELD", cell=(10, 4))
    trace.shot("live-field")

    trace.tap("start", wait=BOOK_WAIT)
    trace.expect("GUIDE", "Journal", "Saved   2")
    trace.shot("field-journal")
    trace.note("Start from the live field opens Journal", destination="GUIDE", source=lift["adjacent"])
    trace.restore(lift)

    drill = trace.reticle((7, 8))
    trace.tap("a")
    trace.expect("FIELD_COMMAND", "DRILL", interaction=CONTEXT)
    trace.tap("down")
    trace.tap("down")
    command = trace.expect("FIELD_COMMAND", focus="INSPECT CUTTING")
    trace.tap("a")
    inspection = trace.expect("FIELD_INFO", "HP 12/12", "STAFFED", "IRONSTONE", "A [i] CREWS",
                              interaction=INFO, cell=(7, 8))
    trace.shot("drill-inspection")
    frozen = trace.mine_position()
    trace.tap("a", wait=BOOK_WAIT)
    trace.expect("MANUAL", "Staffed machine")
    trace.shot("staffed-machine-help")
    trace.restore(inspection, pixels="drill-inspection", capture="drill-inspection-returned")
    assert trace.mine_position() == frozen
    trace.note("Reading drill help preserves the mine clock and works", snapshot=frozen)
    trace.restore(command)
    trace.restore(drill)
    trace.shot("drill-reticle-returned")

    pad = trace.reticle((12, 4))
    trace.tap("a")
    surface = trace.expect("FIELD_COMMAND", "SURFACE", interaction=CONTEXT, cell=(12, 4), focus="BUILD")
    trace.tap("a")
    trace.expect("FIELD_BUILD", "BOILER", interaction=BUILD, cell=(12, 4))
    trace.tap("down")
    palette = trace.expect("FIELD_BUILD", "A REVIEW PRICE", interaction=BUILD, focus="TURRET $16")
    trace.shot("build-palette")
    frozen = trace.mine_position()
    trace.tap("start", wait=BOOK_WAIT)
    trace.expect("GUIDE", "Journal", "Saved   2")
    trace.shot("build-journal")
    trace.note("Start from Build opens Journal", destination="GUIDE", source=palette["adjacent"])
    trace.restore(palette, pixels="build-palette", capture="build-returned-from-journal")
    trace.tap("a")
    quote = trace.expect("FIELD_BUILD", "PLACE ORDER?", "TURRET $16", "A CONFIRM B CANCEL",
                         interaction=CONFIRM_BUILD, cell=(12, 4))
    amounts = next((match.groups() for line in quote["lines"]
                    if (match := re.fullmatch(r"CASH \$(\d+) AFTER \$(\d+)", line))), None)
    assert amounts and int(amounts[0]) - int(amounts[1]) == 16, quote
    trace.shot("unsigned-turret-quote")
    assert trace.mine_position() == frozen
    trace.restore(palette, pixels="build-palette", capture="build-returned-from-quote")
    trace.restore(surface)
    assert trace.mine_position() == frozen
    trace.note("Turret quote and cancellation preserve the till, clock and works", snapshot=frozen)
    trace.restore(pad)
    trace.shot("surface-reticle-returned")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not args.rom.is_file() or not args.rom.with_suffix(".noi").is_file():
        parser.error("--rom requires the linked cartridge and its adjacent .noi file")
    journal = ROOT / "acceptance" / JOURNAL
    game = native.Run(args.output, journal.read_bytes(), rom=args.rom)
    try:
        trace = FieldTrace(game)
        signature, state = trace.current
        journey(trace)
        result = dict(
            format="undertaking-native-menu-2", journey="field", checkpoint="a-spare-hand", setup=[],
            rom_sha256=native.digest(args.rom), symbols_sha256=native.digest(args.rom.with_suffix(".noi")),
            journal=JOURNAL, journal_sha256=native.digest(journal),
            states=[dict(route=[], signature=signature, context=state)],
            edges=trace.edges, boundaries=[], faults=[], checks=trace.checks, lcd=trace.lcd,
            coverage=Counter(edge[end]["page"] for edge in trace.edges
                             for end in ("source_context", "target_context")),
            pending=0, stack_low=hex(game.min_sp),
        )
        (args.output / "report.json").write_text(json.dumps(result, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"field: {len(trace.edges)} edges, {len(trace.checks)} passed checks, {len(trace.lcd)} LCDs")
    finally:
        game.p.stop(save=False)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with Python assertions enabled.")
    main()
