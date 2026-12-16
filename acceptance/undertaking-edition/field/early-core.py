#!/usr/bin/env python3
"""Check field navigation directly after the opening repair and before Inez's handoff."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
from unittest.mock import patch


OPENING = run_path(str(Path(__file__).resolve().parents[1] / "opening" / "replay.py"))
from deep_test import Lens
from native import (ACTIVE, PAUSED, FIELD, CONTEXT, INFO, WORD_FIELDS, BYTE_FIELDS,
                    MAX_MACHINES, MACHINE_FIELDS, CART_COUNT, CART_FIELDS,
                    LIFT_FIELDS, ENEMY_COUNT, ENEMY_FIELDS)
from playtest import TABLE

Opening = OPENING["Opening"]
E, intro = OPENING["E"], OPENING["intro"]
INIT_LESSON = OPENING["HOUSE"]
LESSON = OPENING["LESSON"]
ENEMIES_OFFSET = (2 * len(WORD_FIELDS) + len(BYTE_FIELDS)
                  + MAX_MACHINES * len(MACHINE_FIELDS)
                  + CART_COUNT * len(CART_FIELDS) + len(LIFT_FIELDS))
VINE_KIND, VINE_REF, VINE_HP, VINE_MAX_HP = 2, 223, 3, 5
ART_CHECK = (Path(__file__).resolve().parents[2] / "undertaking-navigation" /
             "creatures" / "art-check.json")


class Repaired(Exception):
    pass


class Probe(Opening):
    def __init__(self, out, rom):
        super().__init__(out, ram=bytes(8192), rom=rom)
        with patch("deep_test.ROM", rom):
            self.lens = Lens(self)

    def capture(self, name):
        super().capture(name)
        if name == "fitting-quote":
            self.before_repair = BytesIO()
            self.p.save_state(self.before_repair)
        if name == "repaired-lift":
            raise Repaired

    def field(self):
        self.wait(lambda: self.house(intro.PAGE) == intro.FIELD
                  and self.m[self.s["_mine_frame_settled"]], 220)
        request = self.s["_mine_zoom_request"]
        return dict(reticle=self.m[self.ui:self.ui + 2],
                    lens=self.m[request], origin=[8 * v for v in self.m[request + 1:request + 3]],
                    pit=self.r("active"), selection=self.m[self.ui + 3],
                    session=self.m[self.ui + 8], mode=self.m[self.ui + 4],
                    interaction=self.m[self.ui + 5])

    def show(self, button, page):
        self.pad(button)
        self.wait(lambda: self.settled() and self.page in (page, "HOURS_REVIEW"), 220)
        for _ in range(5):
            if self.page != "HOURS_REVIEW" or page == "HOURS_REVIEW":
                break
            self.pad("b")
            self.wait(lambda: self.settled() and self.page in (page, "HOURS_REVIEW"), 220)
        assert self.page == page, self.dump()

    def picture(self, name):
        self.advance(3)
        self.capture(name)

    def quarter(self):
        return self.read("Hours", self.s["_realm"] + TABLE["Realm"]["hours"][0], "quarter")

    def panel(self, mode, interaction):
        phase = 4 if mode == PAUSED or interaction != FIELD else 0
        self.wait(lambda: self.house(intro.PAGE) == intro.FIELD
                  and self.m[self.ui + 4:self.ui + 6] == [mode, interaction]
                  and self.lens.ready() and self.lens.pad_matches("")
                  and self.lens.panel_phase() == phase
                  and not self.m[self.s["_mine_panel_rows_pending"]], 220)

    def focus_panel(self, label, mode, interaction):
        for _ in range(8):
            row, = self.lens.focused_menu_rows()
            text = self.lens.read_menu(row)
            if text == label or text.startswith(f"{label}  "):
                return
            self.pad("down")
            self.panel(mode, interaction)
        raise AssertionError((label, self.lens.menu_text()))

    def seed_vine(self, field):
        # Use the repaired lift as the shared target so INFO offers a named choice.
        address = self.sim + ENEMIES_OFFSET
        kind_offset = ENEMY_FIELDS.index("kind")
        assert not any(self.m[address + slot * len(ENEMY_FIELDS) + kind_offset]
                       for slot in range(ENEMY_COUNT)), "The repaired-lift fixture already has a creature"
        # Keep the creature entering while the live field handles the pad inputs.
        record = [*field["reticle"], VINE_KIND, VINE_HP, 100, 1, 254]
        self.m[address:address + len(ENEMY_FIELDS)] = record
        return address

    def detail(self):
        for button in ("a", "b"):
            self.buttons.append((self.p.frame_count, button))
            self.p.button(button, delay=4)
        self.advance(5)
        assert self.field()["lens"] == 3


def unchanged(a, b):
    return all(a[key] == b[key] for key in a if key != "tick")


def try_core(run, name, sign=None):
    field = run.field()
    assert run.house(intro.CONDITION) == 4 and run.r("ready") and not run.r("shown")
    before = run.accounts()
    run.show("select", "DESK")
    assert "Core" in run.lines() and run.u("flags") == field["pit"] + 1
    assert not run.r("shown") and unchanged(run.accounts(), before)
    quarter = run.quarter()
    run.picture(f"{name}-core")

    if sign is not None:
        run.tab(2)
        run.highlight("PG_WORKS", field["pit"])
        run.show("a", "WORKS")
        run.highlight(E["OP_REVIEW"] + E["ACT_WITHDRAW"], field["pit"])
        run.show("a", "CONFIRM")
        assert unchanged(run.accounts(), before) and not run.r("shown")
        run.picture(f"{name}-quote")
        if sign:
            run.highlight("OP_ACCEPT")
            run.show("a", "WORKS")
            assert run.quarter() == quarter + 1
            run.picture(f"{name}-posted")
        else:
            run.show("b", "WORKS")
            assert unchanged(run.accounts(), before)
            assert run.quarter() == quarter
            run.show("b", "DESK")

    signed = run.accounts()
    transfer = signed["house_cash"] - before["house_cash"]
    if sign:
        assert transfer > 0 and signed["mine_cash"] == before["mine_cash"] - transfer
        assert signed["mine_orders"] == before["mine_orders"]
    else:
        assert unchanged(signed, before)

    if sign:
        run.p.button("b", delay=40)
        run.advance(44)
    else:
        run.pad("b", 4)
    assert run.field() == field
    assert unchanged(run.accounts(), signed) and not run.r("shown")
    run.picture(f"{name}-live")

    run.pad("b")
    run.reader(LESSON, INIT_LESSON, 0)
    run.picture(f"{name}-your-house")
    run.key("b", "INTRO")
    assert run.r("shown") == 1 and unchanged(run.accounts(), signed)
    run.pick("OP_HERE", target="MINE")
    assert run.r("where") == field["pit"] and unchanged(run.accounts(), signed)
    return dict(field=field, before=before, after=signed, transfer=transfer,
                signed_quarter=run.quarter(),
                intro_after_return=True)


def try_journal(run, field, name):
    run.show("start", "GUIDE")
    before_journal = run.accounts(), run.r("field_timer")
    run.picture(f"{name}-journal")
    run.advance(64)
    assert (run.accounts(), run.r("field_timer")) == before_journal and not run.r("shown")
    run.pad("b")
    run.panel(ACTIVE, FIELD)
    assert run.field() == field and not run.r("shown")
    assert unchanged(run.accounts(), before_journal[0])
    run.picture(f"{name}-journal-return")
    return dict(return_field=field, accounts=before_journal[0], field_timer=before_journal[1])


def try_vine_card(run, field, name, portrait):
    address = run.seed_vine(field)
    run.pad("a")
    run.panel(ACTIVE, CONTEXT)
    run.focus_panel("INFO", ACTIVE, CONTEXT)
    run.pad("a")
    run.panel(ACTIVE, INFO)
    rows = run.lens.menu_text()
    label = f"VINE  HP {VINE_HP}"
    assert "GROUND AND PLANT" in rows and label in rows, rows
    run.focus_panel(label, ACTIVE, INFO)
    inspect = run.field()
    run.picture(f"{name}-inspect-target")
    before_card = run.accounts(), run.r("field_timer")
    vine = run.m[address:address + len(ENEMY_FIELDS)]
    run.show("a", "MANUAL")
    lines = run.lines()
    health = f"Health {VINE_HP}/{VINE_MAX_HP}"
    assert run.u("ref") == VINE_REF and run.u("art"), run.dump()
    assert "BESTIARY" in lines and "Vine" in lines and any(health in line for line in lines), run.dump()
    run.picture(f"{name}-vine-card")
    plate = run.p.screen.image.convert("RGB").crop((8, 8, 56, 56))
    # Match the independently decoded CGB portrait using its 5-bit colors.
    rgb = bytes((channel & 0xf8) | (channel >> 5) for channel in plate.tobytes())
    assert sha256(rgb).hexdigest() == portrait, "Wrong Vine picture on the LCD"
    run.advance(64)
    assert (run.accounts(), run.r("field_timer")) == before_card and not run.r("shown")
    assert run.m[address:address + len(ENEMY_FIELDS)] == vine
    run.pad("b")
    run.panel(ACTIVE, INFO)
    assert run.field() == inspect
    row, = run.lens.focused_menu_rows()
    assert run.lens.read_menu(row) == label
    run.p.button("b", delay=40)
    run.panel(ACTIVE, FIELD)
    assert run.field() == field and not run.r("shown")
    assert run.m[address:address + 4] == [*field["reticle"], VINE_KIND, VINE_HP]
    assert unchanged(run.accounts(), before_card[0])
    run.picture(f"{name}-card-return")
    return dict(inspected_rows=rows, creature_ref=VINE_REF, health=VINE_HP,
                max_health=VINE_MAX_HP, plate_lcd_sha256=sha256(plate.tobytes()).hexdigest(),
                accounts=before_card[0], field_timer=before_card[1])


def try_field_guides(run, portrait):
    field = run.field()
    name = f"pre-inez-{field['lens']}x"
    assert run.house(intro.CONDITION) == 4 and run.r("ready") and not run.r("shown")
    card = try_vine_card(run, field, name, portrait)
    journal = try_journal(run, field, name)

    run.pad("b")
    run.reader(LESSON, INIT_LESSON, 0)
    run.picture(f"{name}-your-house")
    run.key("b", "INTRO")
    assert run.r("shown") == 1 and "INEZ SHAW" in run.lines(), run.dump()
    run.picture(f"{name}-inez")
    run.pick("OP_HERE", target="MINE")
    run.pad("b")
    run.panel(ACTIVE, FIELD)
    run.key("b", "MINE")
    assert run.r("shown") == 1 and run.r("where") == field["pit"]

    return dict(field=field, journal=journal, creature=card,
                first_visit="INTRO", next_visit=run.page)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rom = args.rom.resolve()
    run = Probe(args.out, rom)
    try:
        try:
            OPENING["guided"](run)
        except Repaired:
            pass
        else:
            raise AssertionError("Opening replay missed the repaired lift")
        base = BytesIO()
        run.p.save_state(base)
        run.p.load_state(BytesIO(run.before_repair.getvalue()))
        assert run.house(intro.CONDITION) != 4 and run.m[run.sim + intro.LIFT_HP] == 0
        before = run.accounts()
        field = run.field()
        for button, page in (("select", "DESK"), ("start", "GUIDE")):
            run.pad(button)
            run.reader(E[f"PG_{page}"], 0)
            assert all(op not in (E["OP_SAVE"], E["OP_LOAD"]) for op, _ in run.options())
            run.picture(f"before-repair-{page.lower()}")
            run.advance(64)
            assert run.accounts() == before
            run.p.button("b", delay=42)
            run.advance(46)
            assert run.field() == field and run.accounts() == before
        results = {}
        for name, sign in (("browse", None), ("cancel", False), ("sign", True)):
            run.p.load_state(BytesIO(base.getvalue()))
            results[name] = try_core(run, name, sign)
        run.p.load_state(BytesIO(base.getvalue()))
        run.detail()
        results["browse_detail"] = try_core(run, "browse-detail", None)
        portrait = next(entry["decoded_sha256"]
                        for entry in json.loads(ART_CHECK.read_text())["portraits"]
                        if entry["name"] == "Vine" and entry["form"] == ("Reliquary", "Chasm")[
                            (run.lens.snapshot().mine["seed"] >> 3) & 1])
        guides = {}
        for lens in (1, 3):
            run.p.load_state(BytesIO(base.getvalue()))
            if lens == 3:
                run.detail()
            guides[str(lens)] = try_field_guides(run, portrait)
        record = dict(rom_sha256=OPENING["digest"](rom), pre_repair_read_only_detours=True,
                      cases=results, pre_inez_field_guides=guides)
        (args.out / "observations.json").write_text(json.dumps(record, indent=2) + "\n")
    finally:
        run.p.stop(save=False)


if __name__ == "__main__":
    main()
