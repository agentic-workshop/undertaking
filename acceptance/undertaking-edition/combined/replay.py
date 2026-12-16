#!/usr/bin/env python3
"""Replay a drill strike, living attacker lookup, and risky repair on one cartridge."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
from runpy import run_path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ACCEPTANCE = HERE.parents[1]
NAVIGATION = ACCEPTANCE / "undertaking-navigation"
sys.path.insert(0, str(NAVIGATION / "clock"))
from replay import DialRun, E, intro, switch, wait_tick
from native import (
    ACTIVE, BYTE_FIELDS, CONFIRM_REPAIR, CONTEXT, ENEMY_COUNT, ENEMY_FIELDS, FIELD, INFO,
    LAYOUT_SIZE, MACHINE_FIELDS, MAX_MACHINES, WORD_FIELDS,
)

capture_cells = run_path(str(ACCEPTANCE / "undertaking-hours/crowding/replay.py"))["capture"]
PLANT_REFERENCE = NAVIGATION / "combined/markers.json"
DRILL = (7, 8)
ATTACKER = (8, 8)
DRILL_SLOT = 2
FUNGUS = 1
FUNGUS_REFERENCE = 222
WINDUP_TICKS = 3
ATTACKING = 3
PHASES = {"impact": "drill-impact", "chips": "drill-fragments", "offline": "drill-offline"}


class Replay(DialRun):
    def __init__(self, out, rom):
        super().__init__(out, rom)
        self.records = {}

    def account(self):
        state = self.lens.snapshot().mine
        return dict(house_cash=self.r("cash"), **{
            key: state[key] for key in ("cash", "debt", "spent", "wages_paid", "sold")
        })

    def drill(self):
        state = self.lens.snapshot().machines[DRILL_SLOT]
        assert (state["x"], state["y"]) == DRILL and state["kind"] == 1, state
        return state

    def attacker(self):
        return self.lens.snapshot().enemies[0]

    def identity(self):
        view = self.lens.view()
        return dict(pit=self.r("active"), site=view["reticle"], scale=view["scale"],
                    origin=[view["x"], view["y"]])

    def frozen(self):
        return dict(clock=self.clock(), field_timer=self.r("field_timer"),
                    tick=self.state(intro.CLOCK), payroll_timer=self.payroll_timer,
                    simulation_sha256=sha256(bytes(
                        self.m[self.sim:self.sim + LAYOUT_SIZE + 2 + MAX_MACHINES]
                    )).hexdigest(),
                    drill_hp=self.drill()["hp"], attacker=self.attacker(), account=self.account())

    def lcd(self, name, **fields):
        image = self.p.screen.image.convert("RGB")
        image.save(self.out / f"{name}.png")
        self.records[name] = dict(frame=self.p.frame_count, **fields, image=f"{name}.png",
                                  lcd_sha256=sha256(image.tobytes()).hexdigest())

    @property
    def payroll_timer(self):
        return self.m[self.s["_payroll_timer"]]

    @property
    def warning(self):
        return self.m[self.s["_ui_cash_warning"]]

    def plant(self, name, reference, phase=None):
        frame, cells = capture_cells(self, name, [DRILL])
        cell = cells[DRILL]
        seen = {(attr & 7, pattern.hex()) for _, attr, pattern in cell["tiles"]}
        matches = {key for key, patterns in reference.items() if patterns <= seen}
        assert matches == ({phase} if phase else set()), (name, matches, frame["cells"])
        self.records[name] = dict(signal=phase, identity=self.identity(), **self.frozen(),
                                  drill=self.drill(), cells=frame["cells"], image=frame["image"],
                                  image_sha256=frame["image_sha256"], peak_scanline=frame["peak_scanline"])
        return self.records[name]

    def fixture(self):
        # Stage one documented combat windup and a near-payroll till. The ROM
        # resolves the strike, all clock progression, and every transaction.
        assert all(not enemy["kind"] for enemy in self.lens.snapshot().enemies)
        price = 2 + self.drill()["max_hp"] // 2
        pay = self.m[self.s["_hours_field_pay"]]
        assert pay and self.account()["debt"] == 0
        self.m[self.sim:self.sim + 2] = list((price + pay).to_bytes(2, "little"))
        self.m[self.sim + 2 * len(WORD_FIELDS) + BYTE_FIELDS.index("debt")] = 1
        self.m[self.s["_repairs_owed"]] = 1
        self.m[self.s["_payroll_timer"]] = 18
        self.m[self.sim + 2 * len(WORD_FIELDS) + len(BYTE_FIELDS)
               + DRILL_SLOT * len(MACHINE_FIELDS) + MACHINE_FIELDS.index("hp")] = 2
        enemy = self.sim + LAYOUT_SIZE - ENEMY_COUNT * len(ENEMY_FIELDS)
        self.m[enemy:enemy + len(ENEMY_FIELDS)] = [
            *ATTACKER, FUNGUS, 6, WINDUP_TICKS, ATTACKING, DRILL_SLOT
        ]
        return dict(repair_price=price, next_payroll=pay, **self.frozen())

    def tick_next(self):
        start = self.p.frame_count
        target = self.state(intro.CLOCK) + 1
        self.tick(target)
        assert self.state(intro.CLOCK) == target
        return self.p.frame_count - start

    def inspect(self):
        self.focus("INFO")
        self.press("a")
        self.wait(lambda: (self.page == "MANUAL" and (self.settled() or self.tip()))
                  or (self.m[self.ui + 5] == INFO and self.settled_mine()), 180)
        if self.page != "MANUAL":
            self.focus("FUNGUS")
            self.press("a")
            self.wait(lambda: self.page == "MANUAL" and (self.settled() or self.tip()), 180)
        if self.tip():
            self.key("a", "MANUAL")
        self.advance(5)
        assert self.u("ref") == FUNGUS_REFERENCE and self.u("art") != 0, self.dump()
        lines = [line for line in self.lines() if line]
        health = self.attacker()["hp"]
        assert any(line.endswith(f"Health {health}/6") for line in lines), lines
        plate = self.p.screen.image.convert("RGB").crop((8, 8, 56, 56))
        assert len(plate.getcolors()) >= 6, "The living fungus card lost its illustrated plate"
        self.lcd("attacker-card", **self.frozen(), text=lines, article_ref=self.u("ref"),
                 plate_sha256=sha256(plate.tobytes()).hexdigest())

    def close_creature_card(self, frozen):
        self.press("b")
        self.wait(self.settled_mine, 180)
        assert self.m[self.ui + 4:self.ui + 6] == [ACTIVE, INFO], self.lens.snapshot().ui
        assert self.frozen() == frozen
        assert self.pad("b") == CONTEXT and self.frozen() == frozen
        row, = self.lens.focused_menu_rows()
        assert self.lens.read_menu(row).lstrip(">+*!- ").startswith("INFO")
        assert self.pad("b") == FIELD and self.frozen() == frozen

    def read_stats(self, frozen):
        # The card first points at a word in the field note. Up must reach
        # both numbers on the illustrated plate. Exercise the link and its
        # return while the real drill strike remains on the paused field.
        assert self.u("cursor") == 2 and self.u("leaf") == 0, self.dump()
        for pos, word, title in ((1, "hit", "Hit strength"), (0, "health", "Health")):
            self.key("up", "MANUAL")
            self.advance(8)
            assert self.u("cursor") == pos and self.u("row", pos) == pos + 3, self.dump()
            op, target = self.options()[pos]
            assert op == E["PG_MANUAL"], self.dump()
            self.lcd(word + "-selected", cursor=pos, article_ref=self.u("ref"))
            self.key("a", "MANUAL")
            self.advance(8)
            assert self.u("ref") == target and title in self.lines(), self.lines()
            self.lcd(word + "-definition", article_ref=target, text=self.lines())
            assert self.frozen() == frozen
            self.key("b", "MANUAL")
            self.advance(8)
            assert (self.u("ref"), self.u("cursor"), self.u("leaf")) == (
                FUNGUS_REFERENCE, pos, 0), self.dump()
            assert self.options()[pos] == (op, target)
            assert self.frozen() == frozen
            self.lcd(word + "-return", cursor=pos, article_ref=self.u("ref"))
            assert self.records[word + "-return"]["lcd_sha256"] == (
                self.records[word + "-selected"]["lcd_sha256"]), self.dump()

    def quote(self, name, price, pay):
        assert self.pad("a") == CONFIRM_REPAIR
        rows = self.lens.menu_text()
        assert self.warning == 1 and self.lens.focused_menu_rows() == [3], (
            self.warning, self.frozen(), rows, self.lens.focused_menu_rows())
        assert rows == ["UNPAID CREWS CAN STOP WORK", f"PRICE ${price}  CASH AFTER ${pay}",
                        f"EXPENSE ${pay + 1}  SHORT $1", "CANCEL PURCHASE", "SPEND ANYWAY",
                        "U/D CHOOSE  A OK  B BACK"], rows
        self.lcd(name, **self.frozen(), rows=rows, focus=self.lens.focused_menu_rows())


def plant_patterns(scale):
    layout = json.loads(PLANT_REFERENCE.read_text())["lenses"][str(scale)]
    result = {}
    for state, name in PHASES.items():
        bg = layout[name]
        if scale == 3:
            # The recorded cartridge's six transient tiles and two persistent
            # badges replace only part of the 3x plant cell.
            bg = [bg[i] for i in ((1, 4) if state == "offline" else range(6))]
        result[state] = {(attr & 7, pattern) for _, attr, pattern in bg}
    return result


def scenario(game, scale):
    game.cold_opening()
    game.take_command()
    if scale == 3:
        switch(game, scale)
    game.goto(*ATTACKER)
    # Leave the next House bell and ore sale outside the controlled sequence.
    wait_tick(game, 16)
    patterns = plant_patterns(scale)
    healthy = game.plant("working-before", patterns)
    fixture = game.fixture()
    cadence = [game.tick_next() for _ in range(WINDUP_TICKS)]
    impact = game.plant("impact", patterns, "impact")
    assert impact["drill_hp"] == 0 and impact["attacker"]["hp"] == fixture["attacker"]["hp"]
    assert impact["attacker"]["kind"] == FUNGUS and impact["attacker"]["phase"] != ATTACKING

    assert game.pad("a") == CONTEXT
    frozen = game.frozen()
    assert frozen == {key: impact[key] for key in frozen}, (impact, frozen)
    started = game.p.frame_count
    game.inspect()
    card_frames = game.p.frame_count - started
    game.advance(70)
    assert game.frozen() == frozen
    game.read_stats(frozen)
    started = game.p.frame_count
    game.close_creature_card(frozen)
    assert game.identity() == impact["identity"] and game.frozen() == frozen
    assert game.m[game.ui + 4:game.ui + 6] == [ACTIVE, FIELD]
    returned = game.plant("back-to-impact", patterns, "impact")
    assert returned["image_sha256"] == impact["image_sha256"]
    back_frames = game.p.frame_count - started

    cadence.extend(game.tick_next() for _ in range(2))
    game.plant("fragments", patterns, "chips")
    cadence.extend(game.tick_next() for _ in range(2))
    game.plant("drill-offline", patterns, "offline")
    assert game.pad("left") == FIELD
    before_move = game.identity()
    start = game.p.frame_count
    assert game.pad("left") == FIELD and game.identity()["site"] == [6, DRILL[1]]
    move = dict(frames=game.p.frame_count - start, before=before_move, after=game.identity())
    if scale == 3:
        assert move["before"]["origin"] != move["after"]["origin"], move
    game.plant("after-adjacent-move", patterns, "offline")
    assert game.pad("right") == FIELD and game.identity()["site"] == list(DRILL)
    assert game.pad("a") == CONTEXT
    game.focus("REPAIR")
    price, pay = fixture["repair_price"], fixture["next_payroll"]
    before = game.frozen()
    game.quote("payroll-warning", price, pay)
    assert game.pad("a") == CONTEXT and game.warning == 0
    assert game.frozen() == before
    game.lcd("cancelled-repair", **before, rows=game.lens.menu_text())
    game.focus("REPAIR")

    game.quote("review-again", price, pay)
    assert game.pad("down") == CONFIRM_REPAIR and game.warning == 2
    assert game.pad("b") == CONTEXT and game.warning == 0 and game.frozen() == before
    game.focus("REPAIR")

    game.quote("review-after-back", price, pay)
    assert game.pad("down") == CONFIRM_REPAIR and game.warning == 2
    game.advance(2)
    game.wait(game.settled_mine, 180)
    assert game.lens.focused_menu_rows() == [4] and game.frozen() == before, (
        game.lens.focused_menu_rows(), game.frozen(), before)
    game.lcd("spend-anyway", **before, rows=game.lens.menu_text(), focus=[4])
    assert game.pad("a") == FIELD and game.warning == 0
    signed = game.account()
    assert signed == dict(before["account"], cash=pay, spent=before["account"]["spent"] + price)
    assert game.drill()["hp"] == game.drill()["max_hp"]

    assert game.pad("right") == FIELD and game.identity()["site"] == list(ATTACKER)
    repaired = game.plant("repaired", patterns)
    assert repaired["drill_hp"] == healthy["drill_hp"]
    assert all(repaired["identity"][key] == healthy["identity"][key]
               for key in ("pit", "site", "scale"))
    # The drill face occupies the upper two tile rows in detail. Moving
    # freight and floor animation can change the lower row.
    for i in range(1 if scale == 1 else 6):
        _, old_attr, old_pattern = healthy["cells"]["7,8"]["bg"][i]
        _, new_attr, new_pattern = repaired["cells"]["7,8"]["bg"][i]
        assert (old_attr & 7, old_pattern) == (new_attr & 7, new_pattern), (
            i, healthy["cells"], repaired["cells"])
    game.wait(lambda: game.account()["wages_paid"] == signed["wages_paid"] + pay
              and game.settled_mine(), 600)
    assert game.account() == dict(signed, cash=0, wages_paid=signed["wages_paid"] + pay)
    assert game.payroll_timer == 96
    paid = game.plant("payroll-paid", patterns)
    assert paid["drill_hp"] == healthy["drill_hp"] and paid["drill"]["powered"]
    return dict(fixture=fixture, field_step_frames=cadence, adjacent_move=move,
                card_open_frames=card_frames, card_hold_frames=70, card_back_frames=back_frames,
                observations=game.records, pad=game.buttons)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    rom = args.rom.resolve()
    runs = {}
    for scale in (1, 3):
        game = Replay(args.out / f"{scale}x", rom)
        try:
            runs[str(scale)] = scenario(game, scale)
        finally:
            game.p.stop(save=False)
    report = dict(verdict="pass", rom_sha256=sha256(rom.read_bytes()).hexdigest(),
                  symbols_sha256=sha256(rom.with_suffix(".noi").read_bytes()).hexdigest(),
                  pyboy=version("pyboy"), lenses=runs)
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
