#!/usr/bin/env python3
"""Verify unsigned Mine Works quote detours and Back on the native pad."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "mine/campaign"), str(ROOT / "mine/tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

from playtest import E, SIZE, TABLE, Run, intro


JOURNAL = ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints/a-spare-hand.sav"
VIEWS = {"quarter": 0, "half": 1, "full": 2}
ALL_CASH = (E["OP_REVIEW"] + E["ACT_WITHDRAW"], 0x80)
RUN_ONE_SHIFT = (E["OP_REVIEW"] + E["ACT_WAIT"], 1)
HOLD_EXIT = 30
SETTLE = 110
EFFECTS = (
    "_campaign_act", "_campaign_save", "_campaign_next", "_campaign_tick",
    "_sim_tick", "_sim_tick_with_services", "_sim_tick_with_utilities",
)
# Each ReturnPoint is 11 bytes. MenuState follows the 12 return points.
MENU_LIVE = 12 * 11
QUOTE_FIELDS = ("ref", "tab", "leaf", "cursor", "depth", "code", "arg")


def digest(data):
    return sha256(data).hexdigest()


class Detour(Run):
    def __init__(self, out, journal, rom):
        super().__init__(out, journal, rom=rom)
        self.inputs = []
        self.effects = []
        self.scenes = {}
        for label in (*EFFECTS, "_menu_back_live"):
            address = self.s[label]
            self.p.hook_register(address >> 16, address & 0xffff, self.observe, label)

    def observe(self, label):
        self.effects.append(dict(frame=self.p.frame_count, call=label))

    def send(self, buttons, hold=5, settle=SETTLE):
        self.inputs.append(dict(frame=self.p.frame_count, buttons=buttons, held_frames=hold))
        for button in buttons.split("+"):
            self.p.button(button, delay=hold)
        self.advance(settle)

    def press(self, button, page=None, **kwargs):
        self.send(button, **kwargs)
        self.check(page)

    def choose(self, op, arg=None, page=None, **kwargs):
        self.focus(op, arg)
        self.press("a", page, **kwargs)

    def focus(self, op, arg=None):
        row = self.find(op, arg)
        assert row is not None, (op, arg, self.dump())
        for _ in range(self.u("choices")):
            current = self.u("cursor")
            if current == row:
                return
            self.press("down" if current < row else "up")
        raise AssertionError((op, arg, self.dump()))

    def boot(self, view):
        self.press("start", "RESUME")
        self.choose("OP_LOAD")
        if self.page == "HOURS_REVIEW":
            self.press("b")
        self.check("MINE")
        self.press("start", "GUIDE")
        self.choose("PG_TERMS", page="TERMS")
        self.choose("OP_RULE", VIEWS[view], "TERMS")
        assert self.m[self.s["_menu_view"]] == VIEWS[view]
        self.press("b", "GUIDE")
        if self.r("tutor"):
            self.press("right", "GUIDE")
            if self.find("OP_TUTOR", 0) is None:
                self.choose("PG_TUTOR", 0, "TUTOR")
            self.choose("OP_TUTOR", 0)
            assert not self.r("tutor"), self.dump()
            if self.page == "TUTOR":
                self.press("b", "GUIDE")
        self.press("b", "MINE")

    def map_position(self):
        self.check("WORLD")
        return {"focus": self.r("focus"), "overlay": self.u("overlay")}

    def mark_last_live_map(self):
        self.press("select", "DESK")
        self.choose("PG_WORLD", page="WORLD")
        default = self.map_position()
        self.press("right", "WORLD")
        self.press("a+b", "WORLD")
        live = self.map_position()
        assert live["focus"] != default["focus"] and live["overlay"] != default["overlay"], live
        self.capture_scene("last-live-map", "WORLD")
        self.press("b", "DESK")
        self.press("b", "MINE")
        return live

    def unsigned_transfer(self):
        self.choose("PG_WORKS", 0, "WORKS")
        self.choose(*ALL_CASH, page="CONFIRM")
        assert (self.u("code"), self.u("arg")) == (E["ACT_WITHDRAW"], 0x80), self.dump()

    def capture_scene(self, name, page):
        self.check(page)
        menu = self.s["_menu_state"] + MENU_LIVE
        image = self.p.screen.image
        assert image.size == (160, 144) and len(image.getcolors(160 * 144)) > 3
        image.save(self.out / f"{name}.png")
        depth = self.u("depth")
        start = self.s["_album"] + TABLE["Album"]["back"][0]
        state = dict(
            page=page, options=self.options(), lines=self.lines(),
            history=list(self.m[2, start:start + depth * 4:4]) if depth else [],
            offset=self.m[2, menu + 4], detail=self.m[2, menu + 5],
            paint=self.m[2, menu + 6], lcd_sha256=digest(image.convert("RGB").tobytes()),
            **{key: self.u(key) for key in QUOTE_FIELDS},
        )
        self.scenes[name] = dict(frame=self.p.frame_count, **self.position(), screen=state)
        return state

    def position(self):
        hours = self.s["_realm"] + TABLE["Realm"]["hours"][0]
        return dict(house_cash=self.r("cash"), pit_cash=self.state(intro.CASH),
                    turn=self.r("turn"), quarter=self.read("Hours", hours, "quarter"),
                    mine_clock=self.state(intro.CLOCK), ore_sold=self.state(intro.SOLD))

    def freeze(self):
        realm = self.s["_realm"]
        return dict(position=self.position(),
                    realm_sha256=digest(bytes(self.m[2, realm:realm + SIZE["Realm"]])))

    def assert_frozen(self, before, since, held_exit=False):
        after = self.freeze()
        assert before == after, (before, after, self.dump())
        calls = [event["call"] for event in self.effects[since:]]
        assert calls == (["_menu_back_live"] if held_exit else []), (self.effects[since:], self.dump())

    def hold_back(self, label, origin, live, last_lcd=None):
        before, since = self.freeze(), len(self.effects)
        self.send("b", hold=165, settle=HOLD_EXIT - 5)
        assert self.effects[since:] == [], self.effects[since:]
        self.check(origin)
        self.advance(SETTLE)  # Read the settled destination while B is still down.
        assert self.map_position() == live and self.u("depth") == 0, self.dump()
        self.advance(65)  # Release B, then watch for a second Back or a command.
        assert self.map_position() == live and self.u("depth") == 0, self.dump()
        if last_lcd:
            # The map cursor blinks. Compare a full frame at the same
            # cursor phase and keep the entire native image unmasked.
            for _ in range(64):
                if digest(self.p.screen.image.convert("RGB").tobytes()) == last_lcd:
                    break
                self.advance(1)
            else:
                raise AssertionError("Held Back did not restore the last live map LCD within one blink")
        self.capture_scene(label, "WORLD")
        self.assert_frozen(before, since, held_exit=True)


def core_work(game):
    game.press("select", "DESK")
    assert game.u("tab") == 0
    game.press("right", "DESK")
    game.press("right", "DESK")
    assert game.u("tab") == 2


def visit_definition(game, label):
    core_work(game)
    game.choose("PG_WORKS", 0)
    work = game.capture_scene(f"{label}-core-mine-works", "WORKS")
    assert work["history"][-2:] == [E["PG_CONFIRM"], E["PG_DESK"]], work
    game.choose("OP_READ", page="WORKS")
    game.press("down", "WORKS")
    word = game.capture_scene(f"{label}-mine-till-selected", "WORKS")
    op, target = game.options()[game.u("cursor")]
    assert word["detail"] and word["cursor"] > 0 and op == E["PG_MANUAL"], word
    game.press("a", "MANUAL")
    definition = game.capture_scene(f"{label}-mine-till-definition", "MANUAL")
    assert definition["ref"] == target and "Mine till" in definition["lines"], definition
    return word


def read_only(game, live):
    before, since = game.freeze(), len(game.effects)
    game.unsigned_transfer()
    game.focus("OP_ACCEPT")
    review = game.capture_scene("signature-selected", "CONFIRM")
    game.press("right", "CONFIRM")
    game.press("down", "CONFIRM")
    terms = game.capture_scene("quote-terms", "CONFIRM")
    assert terms["tab"] == 1 and terms["cursor"] > 0, terms

    word = visit_definition(game, "read")
    game.press("b", "WORKS")
    assert game.capture_scene("word-restored", "WORKS") == word
    game.press("b", "WORKS")
    game.press("b", "DESK")
    game.press("b", "CONFIRM")
    assert game.capture_scene("terms-restored", "CONFIRM") == terms

    # Changing tabs resets the cursor. Re-select the signature and test
    # exact restoration from Core on the review itself as well.
    game.press("left", "CONFIRM")
    game.focus("OP_ACCEPT")
    assert game.capture_scene("signature-selected-again", "CONFIRM") == review
    core_work(game)
    # A held alongside Back cannot sign the restored transfer, even
    # when focus returns to its signature button.
    game.press("a+b", "CONFIRM", hold=45)
    assert game.capture_scene("signature-selection-restored", "CONFIRM") == review
    game.assert_frozen(before, since)

    visit_definition(game, "exit")
    last_map = game.scenes["last-live-map"]["screen"]["lcd_sha256"]
    game.hold_back("nested-hold", "MANUAL", live, last_map)


def run_shift(game, live):
    game.unsigned_transfer()
    game.focus("OP_ACCEPT")
    old = game.capture_scene("old-signature", "CONFIRM")
    baseline, since = game.freeze(), len(game.effects)
    core_work(game)
    game.choose("PG_SHIFT", 0, "SHIFT")
    game.choose(*RUN_ONE_SHIFT, page="CONFIRM")
    game.assert_frozen(baseline, since)
    assert game.options()[game.u("cursor")][0] == E["OP_ACCEPT"], game.dump()
    game.press("a", "SHIFT")
    game.capture_scene("one-shift-receipt", "SHIFT")
    calls = [event["call"] for event in game.effects[since:]]
    now = game.position()
    assert calls.count("_campaign_act") == calls.count("_campaign_next") == 1, calls
    assert "_campaign_save" not in calls, calls
    assert now["turn"] == baseline["position"]["turn"] + 1, now
    assert now["pit_cash"] != baseline["position"]["pit_cash"], now

    before, since = game.freeze(), len(game.effects)
    game.press("b", "DESK")
    game.press("b")
    works = game.capture_scene("work-order-restored", "WORKS")
    assert works["depth"] == 1 and game.options()[game.u("cursor")] == ALL_CASH, works
    game.assert_frozen(before, since)

    # Keep A down through the review repaint. Opening a fresh quote
    # must never inherit the old signature focus or execute the order.
    game.press("a", "CONFIRM", hold=45)
    fresh = game.capture_scene("fresh-unsigned-quote", "CONFIRM")
    assert (fresh["code"], fresh["arg"]) == (old["code"], old["arg"])
    assert fresh["options"][fresh["cursor"]][0] == E["OP_BACK"], fresh
    assert f'To House     ${now["pit_cash"]}' in fresh["lines"], fresh
    assert f'To House     ${baseline["position"]["pit_cash"]}' not in fresh["lines"], fresh
    game.assert_frozen(before, since)

    game.focus("OP_ACCEPT")
    game.hold_back("unsigned-hold", "CONFIRM", live)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path, help="Hours ROM with an adjacent .noi file")
    parser.add_argument("--out", required=True, type=Path, help="Destination for native LCD captures and report.json")
    parser.add_argument("--view", choices=VIEWS, action="append", help="Run just the named layout(s)")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with Python assertions enabled")
    rom = args.rom.resolve()
    symbols = rom.with_suffix(".noi")
    if not symbols.is_file():
        parser.error("The ROM needs its matching adjacent .noi file")
    source = JOURNAL.read_bytes()
    report = dict(rom_sha256=digest(rom.read_bytes()), symbols_sha256=digest(symbols.read_bytes()),
                  journal=str(JOURNAL.relative_to(ROOT)), journal_sha256=digest(source), routes={})
    for view in args.view or VIEWS:
        for name, route in (("read-only", read_only), ("one-shift", run_shift)):
            path = f"{view}/{name}"
            game = Detour(args.out / path, source, rom)
            result = report["routes"][path] = {}
            try:
                game.boot(view)
                route(game, game.mark_last_live_map())
            except AssertionError as error:
                result["failure"] = str(error) or repr(game.dump())
                game.p.screen.image.save(game.out / "failure.png")
            finally:
                battery = BytesIO()
                game.p.stop(save=True, ram_file=battery)
                result.update(inputs=game.inputs, scenes=game.scenes, calls=game.effects,
                              battery_sha256=digest(battery.getvalue()),
                              battery_unchanged=battery.getvalue() == source)
            result["passed"] = "failure" not in result and result["battery_unchanged"]
            print(f'{"PASS" if result["passed"] else "FAIL"} {path}', flush=True)
    report["passed"] = all(result["passed"] for result in report["routes"].values())
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
