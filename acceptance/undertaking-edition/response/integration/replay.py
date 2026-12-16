#!/usr/bin/env python3
"""ONO-289. Compare one linked-cartridge encounter at both field scales."""

import argparse
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
MINE = ROOT / "mine"
sys.dont_write_bytecode = True
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

import deep_test
from native import (ACTIVE, BYTE_FIELDS, CONTEXT, ENEMY_COUNT, ENEMY_FIELDS, FIELD, INFO,
                    LAYOUT_SIZE, MACHINE_FIELDS, PAUSED, WORD_FIELDS)
from playtest import E, Run, SIZE, TABLE, digest, intro, journal_records

DRILL, TOWER = 2, 3
POST, SCENE = (7, 8), (9, 8)
ATTACK = [8, 8, 1, 6, 6, 3, DRILL]
DESTROYED = 4
WORK, READY, FLASH, RETURN = range(4)
RUNNING, BLOCKED = 1, 2
RESPONSE = 0xDC50
RESPONSE_HITS = 0xDC69
SPEECH = 0xDC70
TICKS = 110
STORY = ("seed", "route", "ending", "victory", "patron", "pact", "crisis", "trial_rules")
CREATURES = ("", "fungus", "vine", "ooze", "bell mite", "flintback", "giant fungus", "giant ooze")
OFFICIAL = ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints/the-cavern-watch.sav"
SURFACE = (5, 14, 1, 2, 3, 4, 6, 7, 9, 12, 13, 15, 17, 18, 19, 0)


def load_lines():
    path = MINE / "campaign/menu/voices-lines.mjs"
    if not path.exists():
        return {}
    data = path.read_text().split("export default", 1)[1].strip().removesuffix(";")
    catalogue = json.loads(data)
    lines = [(group, line) for group, wording in catalogue.items() for line in wording["short"]]
    return dict(enumerate(lines, 1))


class Encounter(deep_test.Deep):
    def __init__(self, out, rom, ram=None, baseline=False):
        Run.__init__(self, out, ram=ram, rom=rom)
        deep_test.ROM = rom
        self.lens = deep_test.Lens(self)
        self.orders = []
        self.baseline = baseline
        self.hours_base = self.s["_realm"] + TABLE["Realm"]["hours"][0]
        self.machine_base = self.sim + 2 * len(WORD_FIELDS) + len(BYTE_FIELDS)
        self.enemy_base = self.sim + LAYOUT_SIZE - ENEMY_COUNT * len(ENEMY_FIELDS)
        self.cells = self.s["_world_terrain_cells"]
        self.readings = {}
        self.lines_by_id = {} if baseline else load_lines()
        self.sample_only = False
        self.last_lcd = None

    def advance(self, frames):
        if not self.sample_only:
            return super().advance(frames)
        for _ in range(frames):
            self.p.tick(1, False, False)
            self.min_sp = min(self.min_sp, self.p.register_file.SP)
            assert self.min_sp >= self.stack_floor and not self.m[self.s["_mine_zoom_failure"]]

    def crew(self):
        base = self.hours_base + TABLE["Hours"]["crew"][0]
        posts = tuple(self.read("HoursCrew", base, "assigned", i) for i in range(3))
        return dict(hands=self.read("HoursCrew", base, "hands"), posts=posts)

    def crew_register(self):
        self.key("select", "DESK")
        self.key("right", "DESK")
        self.key("right", "DESK")
        self.nav("CREWS", 0)

    def configure(self, posts, rank):
        if posts != (DRILL,):
            self.crew_register()
            self.key("right", "CREWS")
            if DRILL not in posts:
                self.act("CREW", 24 + DRILL)
            if TOWER in posts:
                self.act("CREW", TOWER)
            self.key("b", "DESK")
            self.key("b", "MINE")
        assert self.page == "MINE", self.dump()
        if rank:
            science = self.hours_base + TABLE["Hours"]["science"][0]
            self.m[2, science + E["HX_DISCIPLINE"]] = rank
        roster = self.crew()
        assert roster["hands"] == 2 and roster["posts"] == (sum(1 << p for p in posts), 0, 0)
        return roster

    def press(self, button):
        self.buttons.append((self.p.frame_count, button))
        self.p.button(button, delay=4)
        self.advance(6)

    def zoom(self):
        previous = self.lens.view()
        self.buttons.append((self.p.frame_count, "a+b"))
        self.p.button("a", delay=4)
        self.p.button("b", delay=4)
        self.wait(lambda: self.settled_mine() and self.lens.view()["scale"] == 4 - previous["scale"], 240)
        assert self.lens.view()["reticle"] == previous["reticle"]

    def plant(self, index, **values):
        base = self.machine_base + index * len(MACHINE_FIELDS)
        for field, value in values.items():
            self.m[base + MACHINE_FIELDS.index(field)] = value

    def balance(self, field, value):
        address = self.sim + 2 * WORD_FIELDS.index(field)
        self.m[address:address + 2] = value.to_bytes(2, "little")

    def beast(self, index, record):
        address = self.enemy_base + index * len(ENEMY_FIELDS)
        self.m[address:address + len(ENEMY_FIELDS)] = record

    def stage(self, busy, unpaid):
        state = self.lens.snapshot()
        assert state.machine(*POST)["kind"] == 1 and state.machine(*SCENE)["kind"] == 4, state
        assert not any(foe["hp"] for foe in state.enemies), state.enemies
        self.balance("cash", 0 if unpaid else 132)
        self.m[self.sim + 2 * len(WORD_FIELDS) + BYTE_FIELDS.index("debt")] = 48 if unpaid else 0
        self.m[self.s["_payroll_timer"]] = 0 if unpaid else 1
        self.m[self.s["_wave_countdown"]] = 240
        self.plant(0, timer=120)
        self.plant(DRILL, timer=0, hp=12, ore=0)
        self.m[self.cells + 9 * 20 + 7] = 70
        freight = sum(m["ore"] for i, m in enumerate(state.machines) if i != DRILL)
        freight += sum(c["load"] for c in state.carts) + state.lift["load"]
        freight += state.mine["crane_load"] + state.mine["truck_load"]
        assert not unpaid or not freight, freight
        self.balance("extracted", state.mine["sold"] + freight)
        if busy:
            sites = [(x, 4) for x in SURFACE] + [(x, 8) for x in (3, 4, 5, 6)]
            for index, (x, y) in enumerate(sites, start=4):
                self.plant(index, x=x, y=y, kind=4, hp=14, max_hp=14, timer=0,
                           ore=0, powered=0, tier=0, phase=0, connected=0)
                if y == 4:
                    self.m[self.s["_world_surface_buildings"] + x] = 4
                else:
                    self.m[self.cells + 7 * 20 + x] = 0xc0
                    self.m[self.cells + 8 * 20 + x] = 0x8b
            self.m[self.sim + 2 * len(WORD_FIELDS) + BYTE_FIELDS.index("machine_count")] = 24
            self.beast(1, [10, 12, 7, 19, 120, 2, 255])
            self.beast(2, [5, 8, 6, 13, 120, 2, DRILL])

    def speech(self):
        if self.baseline:
            return None
        line, x, y, station = self.m[1, SPEECH:SPEECH + 4]
        if not line:
            return None
        group, words = self.lines_by_id[line]
        return dict(id=line, group=group, words=words, site=[x, y], station=station)

    def sample(self):
        state = self.lens.snapshot()
        pose = 0 if self.baseline else (self.m[1, RESPONSE + DRILL] >> 4) & 7
        phase = RETURN if pose == 4 else pose
        foe = state.enemies[0]
        hits = 0 if self.baseline else self.m[1, RESPONSE_HITS]
        drill, tower = state.machines[DRILL], state.machines[TOWER]
        return dict(frame=self.p.frame_count, tick=state.mine["tick"], phase=phase,
                    drill_hp=drill["hp"], drill_phase=drill["phase"], drill_timer=drill["timer"],
                    drill_ore=drill["ore"], tower_hp=tower["hp"], tower_phase=tower["phase"],
                    foe_hp=foe["hp"], foe_phase=foe["phase"], foe_timer=foe["timer"],
                    foe_target=foe["target"], foe_site=[foe["x"], foe["y"]],
                    cash=state.mine["cash"], ore=state.mine["extracted"], sold=state.mine["sold"],
                    wages=state.mine["wages_paid"], labour=state.mine["labour_service"],
                    power=state.mine["power"], fuel_paid=state.mine["fuel_paid"],
                    freight_hp=state.lift["hp"], speech=self.speech(),
                    response_hits=hits,
                    hit_creatures=[CREATURES[enemy["kind"]] for i, enemy in enumerate(state.enemies)
                                   if hits & (1 << i)])

    def tick_one(self):
        expected = self.state(intro.CLOCK) + 1
        self.tick(expected)
        assert self.state(intro.CLOCK) == expected, (expected, self.lens.view())
        return self.sample()

    def objects_on_lcd(self):
        objects = []
        scanlines = [0] * 144
        raw = self.m[0xfe00:0xfea0]
        for slot in range(40):
            y, x, tile, attr = raw[4 * slot:4 * slot + 4]
            if not 8 < y < 160:
                continue
            y -= 16
            for row in range(max(0, y), min(144, y + 8)):
                scanlines[row] += 1
            if 0 < x < 168:
                objects.append([slot, x - 8, y, tile, attr])
        assert max(scanlines) <= 10 and len(objects) <= 40, (max(scanlines), objects)
        return objects, max(scanlines)

    @staticmethod
    def bubble_objects(objects):
        return [obj for obj in objects if (64 <= obj[3] < 80 and obj[4] == 12)
                or (obj[3] == 80 and obj[4] in (12, 0x4c))]

    @staticmethod
    def field_witness(image, view, objects):
        cell = 8 * view["scale"]
        left = view["reticle"][0] * cell - view["x"]
        top = view["reticle"][1] * cell - view["y"]
        count = 1 if cell == 8 else 4
        corners = [obj[1:3] for obj in objects if obj[0] < count]
        expected = {(left + x, top + y) for x in (0, cell - 8) for y in (0, cell - 8)}
        assert set(map(tuple, corners)) == expected, (view, corners)
        pixels = [sum(image.getpixel((x + u, y + v)) == (232, 248, 240)
                      for u in range(8) for v in range(8)) for x, y in corners]
        assert all(value >= 4 for value in pixels), (view, pixels)
        crops = {}
        for label, (x, y) in (("drill", POST), ("fungus", (8, 8)), ("tower", SCENE)):
            x, y = x * cell - view["x"], y * cell - view["y"]
            if 0 <= x <= 160 - cell and 0 <= y <= 128 - cell:
                crop = image.crop((x, y, x + cell, y + cell))
                crops[label] = sha256(crop.tobytes()).hexdigest()
        return dict(reticle_highlight_pixels=pixels, field_crops=crops)

    def shot(self, name, *, field=True):
        tick = self.state(intro.CLOCK)
        lcd_id = tick, self.m[self.ui + 4:self.ui + 6], self.house(intro.PAGE)
        if self.last_lcd != lcd_id:
            super().advance(1)
            self.last_lcd = lcd_id
        assert self.state(intro.CLOCK) == tick, (name, tick, self.lens.view())
        self.capture(name)
        image = self.p.screen.image.convert("RGB")
        readings = dict(self.sample(), image=f"{name}.png",
                        sha256=digest(self.out / f"{name}.png"))
        if field:
            self.lens.previous = self.lens.snapshot()
            view = self.lens.view()
            assert view["tick"] == tick and view["hud"] == 128 and not view["fallback_reason"]
            assert view["reticle"] == [self.lens.previous.ui[k] for k in ("x", "y")]
            objects, peak = self.objects_on_lcd()
            readings.update(view=view, hud=self.lens.verify_hud(), objects=objects, scanline_peak=peak)
            readings.update(self.field_witness(image, view, objects))
            positions = self.p.screen.tilemap_position_list
            dial_y = [y for y in (4, 72, 104) if all(
                line[2:] == [136, y] for line in positions[y:y + 24])]
            if dial_y and not view["panel"]:
                y, = dial_y
                readings["dial_sha256"] = sha256(image.crop((136, y, 160, y + 24)).tobytes()).hexdigest()
            bubble = [] if self.baseline else self.bubble_objects(objects)
            readings["bubble"] = bubble
            if bubble:
                assert readings["speech"], (name, bubble)
                body = [obj for obj in bubble if obj[3] < 80]
                tail = [obj for obj in bubble if obj[3] >= 80]
                assert body and len(tail) == 1, (name, bubble, readings["speech"])
                speaker = readings["speech"]["station"]
                assigned = self.crew()["posts"]
                assert assigned[speaker // 8] & (1 << (speaker % 8)), (name, readings["speech"], assigned)
                m = self.lens.previous.machines[speaker]
                assert readings["speech"]["site"] == [m["x"], m["y"]]
                _, tail_x, tail_y, _, _ = tail[0]
                cell = 8 * view["scale"]
                left, top = m["x"] * cell - view["x"], m["y"] * cell - view["y"]
                assert left - 8 <= tail_x <= left + cell
                assert top - 10 <= tail_y <= top + cell, (name, tail, top)
                for _, x, y, _, _ in bubble:
                    assert 0 <= x <= 152 and 0 <= y <= 120, (name, bubble)
                    assert all(window_x >= x + 8 or window_y > row
                               for row, (_, _, window_x, window_y) in enumerate(
                                   positions[y:y + 8], y) if window_x >= 0), (name, bubble)
        self.readings[name] = readings
        return readings

    def pause_and_return(self):
        identity = self.lens.view()
        snapshot = self.lens.snapshot()
        state = self.m[self.sim:self.sim + LAYOUT_SIZE]
        calendar = self.r("turn"), self.r("field_timer")
        if self.baseline:
            self.press("start")
            self.wait(lambda: self.m[self.ui + 4] == PAUSED and self.lens.ready()
                      and self.lens.panel_phase() == 4, 180)
            self.shot("orders-suspended", field=False)
        else:
            self.key("start", "GUIDE")
            assert self.u("tab") == 0 and self.find("OP_SAVE", 0) is not None, self.dump()
        assert self.m[self.sim:self.sim + LAYOUT_SIZE] == state
        assert (self.r("turn"), self.r("field_timer")) == calendar
        if not self.baseline:
            self.shot("orders-suspended", field=False)
        self.advance(70)
        assert self.m[self.sim:self.sim + LAYOUT_SIZE] == state
        assert (self.r("turn"), self.r("field_timer")) == calendar
        assert not self.bubble_objects(self.objects_on_lcd()[0])
        if self.baseline:
            self.press("down")
            self.key("a", "GUIDE")
        self.capture("field-journal")
        self.advance(35)
        assert self.m[self.sim:self.sim + LAYOUT_SIZE] == state
        assert (self.r("turn"), self.r("field_timer")) == calendar
        if self.baseline:
            self.press("b")
            self.wait(lambda: self.m[self.ui + 4] == PAUSED and self.lens.ready()
                      and self.lens.panel_phase() == 4, 180)
        self.press("b")
        self.wait(self.settled_mine, 180)
        assert self.m[self.ui + 4:self.ui + 6] == [ACTIVE, FIELD]
        assert self.m[self.sim:self.sim + LAYOUT_SIZE] == state
        assert (self.r("turn"), self.r("field_timer")) == calendar
        restored = self.lens.view()
        for key in ("scale", "reticle", "x", "y"):
            assert restored[key] == identity[key], (key, identity, restored)
        return dict(tick=snapshot.mine["tick"], turn=calendar[0], field_timer=calendar[1],
                    held_frames=70, restored=restored)

    def creature_plate(self):
        self.goto(5, 8)
        specimen = self.lens.snapshot().enemies[2]
        assert specimen["hp"] and specimen["kind"] == 6, specimen
        assert self.pad("a") == CONTEXT
        self.focus("INFO")
        assert self.pad("a") == INFO
        self.focus("GIANT FUNGUS")
        self.key("a", "MANUAL")
        assert self.u("ref") == 227 and self.u("art"), self.dump()
        self.advance(5)
        self.capture("creature-portrait")
        image = self.p.screen.image.convert("RGB").crop((8, 8, 56, 56))
        assert len(image.getcolors()) >= 6
        state = self.m[self.sim:self.sim + LAYOUT_SIZE]
        self.advance(35)
        assert self.m[self.sim:self.sim + LAYOUT_SIZE] == state
        self.press("b")
        self.wait(self.settled_mine, 180)
        assert self.m[self.ui + 5] == INFO
        assert self.pad("b") == CONTEXT
        assert self.pad("b") == FIELD
        assert self.m[self.sim:self.sim + LAYOUT_SIZE] == state
        assert self.lens.view()["reticle"] == [5, 8]
        self.goto(*SCENE)
        return dict(portrait_sha256=sha256(image.tobytes()).hexdigest(), foe=specimen)


def make_journal(rom, out, baseline):
    game = Encounter(out, rom, baseline=baseline)
    try:
        game.launch()
        game.enter()
        game.buy("TURRET", *SCENE)
        game.key("b", "MINE")
        game.crew_register()
        # One idle paid hand keeps the payroll identical across every post layout.
        house_cash = game.s["_realm"] + TABLE["Realm"]["cash"][0]
        game.m[2, house_cash:house_cash + 2] = [16, 0]
        game.act("CREW", 48)
        game.key("b", "DESK")
        game.key("b", "MINE")
        assert game.crew() == {"hands": 2, "posts": (4, 0, 0)}
        game.save("trial-journal")
        turn = game.r("turn")
    finally:
        trace, battery = game.stop()
    records = journal_records(battery)
    assert len(battery) == 8192 and any(record["turn"] == turn for record in records)
    (out / "trial.sav").write_bytes(battery)
    return battery, turn, trace


def run_case(rom, out, battery, turn, name, posts, rank, scale, baseline,
             *, threat=True, busy=False, unpaid=False):
    game = Encounter(out / name, rom, ram=battery, baseline=baseline)
    try:
        game.resume(turn)
        roster = game.configure(posts, rank)
        story = {field: game.r(field) for field in STORY}
        game.enter()
        game.goto(*SCENE)
        if scale == 3:
            game.zoom()
        game.stage(busy, unpaid)
        wages_before = game.sample()["wages"]
        game.sample_only = True
        initial = game.tick_one()
        if not baseline and not busy:
            game.shot("before-contact")
        if threat:
            game.beast(0, ATTACK)
        history = []
        shots = Counter()
        speech = {}
        start = initial
        for step in range(1, TICKS + 1):
            sample = game.tick_one()
            sample["elapsed_ticks"] = sample["tick"] - start["tick"]
            previous = history[-1] if history else start
            history.append(sample)
            for label, signal in (
                ("first-aim", sample["phase"] == READY),
                ("first-response-flash", sample["phase"] == FLASH),
                ("first-plant-impact", sample["drill_hp"] < previous["drill_hp"]),
                ("first-tower-impact", sample["tower_phase"] == 3),
                ("creature-falls", sample["foe_phase"] == DESTROYED),
                ("hand-returns", sample["phase"] == RETURN),
                ("drill-resumes", sample["drill_phase"] == RUNNING and previous["phase"] == RETURN),
            ):
                if signal and shots[label] == 0:
                    game.shot(label)
                    shots[label] += 1
            if sample["speech"]:
                group = sample["speech"]["group"]
                if group not in speech and game.bubble_objects(game.objects_on_lcd()[0]):
                    observed = game.shot(f"voice-{group}")
                    if observed["bubble"]:
                        speech[group] = observed["speech"]["words"]
            if step == 8 and busy:
                game.sample_only = False
                suspended = game.pause_and_return()
                if not baseline:
                    suspended["portrait"] = game.creature_plate()
                game.sample_only = True
        last = history[-1]
        assert game.crew() == roster and {field: game.r(field) for field in STORY} == story
        assert all(v["freight_hp"] == initial["freight_hp"] for v in history), name
        hit_ticks = [r["elapsed_ticks"] for r in history if r["phase"] == FLASH]
        died_at = next((r["elapsed_ticks"] for r in history if r["foe_phase"] == DESTROYED), None)
        ready_frames = [current["frame"] - previous["frame"] for i, (previous, current)
                        in enumerate(zip(history, history[1:]), start=2) if not busy or i != 9]
        return dict(scale=scale, rank=rank, post_layout=roster, initial=initial, final=last,
                    died_at=died_at, hits=hit_ticks, blocked_ticks=sum(r["phase"] != WORK for r in history),
                    drill_damage=initial["drill_hp"] - last["drill_hp"], ore=last["ore"] - initial["ore"],
                    wages=last["wages"] - wages_before,
                    ready_frames=ready_frames, slowest_active_tick=max(ready_frames),
                    captures=game.readings, ledger=history, speech=speech,
                    story=story, suspended=suspended if busy else None,
                    controller=game.buttons, lcd=game.captures, min_sp=hex(game.min_sp))
    finally:
        game.p.stop(save=False)


def official_journey(rom, out, baseline):
    original = OFFICIAL.read_bytes()
    turn = max(record["turn"] for record in journal_records(original))
    game = Encounter(out, rom, ram=original, baseline=baseline)
    try:
        game.resume(turn)
        assert "_menu_poll" in game.s and game.r("where") == 0, game.dump()
        game.capture("official-restored-title")
        roster = game.crew()
        game.enter()
        game.goto(*SCENE)
        game.shot("official-gallery-1x")
        game.zoom()
        game.shot("official-gallery-3x")
        assert game.pad("left") == FIELD and game.lens.view()["reticle"] == [8, 8]
        assert game.pad("right") == FIELD and game.lens.view()["reticle"] == list(SCENE)
        assert game.pad("a") == CONTEXT
        game.focus("INFO")
        assert game.pad("b") == FIELD
        paused = game.pause_and_return()
        assert game.crew() == roster
        return dict(sav_sha256=digest(OFFICIAL), turn=turn, posts=roster, paused=paused,
                    captures=game.readings, lcd=game.captures, pad=game.buttons)
    finally:
        game.p.stop(save=False)
        assert OFFICIAL.read_bytes() == original


def qualify(cases, baseline):
    assert all(run["wages"] == (0 if name.startswith("unpaid") else 16) for name, run in cases.items())
    assert all(not run["hits"] for name, run in cases.items()
               if name.startswith(("quiet", "vacant", "tower", "unpaid")))
    unpaid = cases["unpaid-1x"]
    assert not {"strike", "fire"} & unpaid["speech"].keys()
    assert all(not row["labour"] for row in unpaid["ledger"])
    assert all(run["slowest_active_tick"] <= 24 for run in cases.values()), {
        name: run["slowest_active_tick"] for name, run in cases.items()
    }
    for scale in (1, 3):
        quiet = cases[f"quiet-{scale}x"]
        vacant = cases[f"vacant-{scale}x"]
        tower = cases[f"tower-{scale}x"]
        posted = cases[f"rank-0-{scale}x"]
        trained = cases[f"rank-5-{scale}x"]
        assert quiet["drill_damage"] == 0 and quiet["ore"] > 0, quiet["final"]
        assert vacant["drill_damage"] == 12 and vacant["died_at"] is None, vacant["final"]
        assert tower["died_at"] is not None and tower["drill_damage"] < vacant["drill_damage"], tower["final"]
        if baseline:
            assert posted["drill_damage"] == trained["drill_damage"] == 12
            continue
        assert tower["died_at"] < posted["died_at"] and trained["died_at"] < posted["died_at"]
        assert 0 < trained["drill_damage"] < posted["drill_damage"] < vacant["drill_damage"]
        assert 0 < posted["ore"] < quiet["ore"] and posted["ore"] <= trained["ore"] <= quiet["ore"]
        assert posted["blocked_ticks"] > trained["blocked_ticks"] > 0
        assert "routine_cut" in quiet["speech"], quiet["speech"]
        assert {"fungus", "panic", "after_fight"} <= posted["speech"].keys(), posted["speech"]
        for run in (posted, trained):
            expected = ("before-contact", "first-aim", "first-response-flash",
                        "first-plant-impact", "creature-falls", "drill-resumes")
            frames = [run["captures"][label] for label in expected]
            crops = [frame["field_crops"] for frame in frames]
            assert len({c["drill"] for c in crops[:4]}) == 4, (scale, run["rank"], crops)
            assert crops[1]["fungus"] != crops[2]["fungus"] != crops[3]["fungus"]
            assert len({c["tower"] for c in crops}) == 1, (scale, run["rank"], crops)
            assert any(r["speech"] for r in run["ledger"]) and run["speech"], run["captures"].keys()
            assert run["final"]["drill_hp"] > 0 and run["final"]["foe_phase"] == 0
            for row in run["ledger"]:
                if row["phase"] in (READY, FLASH, RETURN):
                    assert row["drill_phase"] == BLOCKED, row
            for previous, row in zip(run["ledger"], run["ledger"][1:]):
                if row["phase"] != WORK:
                    assert row["drill_timer"] == previous["drill_timer"] and row["ore"] == previous["ore"]
                if row["phase"] == FLASH:
                    assert row["response_hits"] == 1
                    assert row["foe_hp"] == previous["foe_hp"] - 1
                    if row["foe_hp"]:
                        assert row["foe_target"] == previous["foe_target"] == DRILL
    if not baseline:
        for rank in range(6):
            trial = cases[f"rank-{rank}-1x"]
            hits = trial["hits"]
            assert len(hits) == 6, (rank, hits)
            assert all(b - a == 12 - rank for a, b in zip(hits, hits[1:])), (rank, hits)
        for lane in ("quiet", "vacant", "tower", "rank-0", "rank-5"):
            for key in ("hits", "died_at", "blocked_ticks", "drill_damage", "ore", "wages"):
                assert cases[f"{lane}-1x"][key] == cases[f"{lane}-3x"][key], (lane, key)


def annotated(out, cases):
    labels = ("before-contact", "first-aim", "first-response-flash", "first-plant-impact",
              "creature-falls", "hand-returns", "drill-resumes")
    for name in ("quiet-1x", "quiet-3x", "rank-0-1x", "rank-0-3x", "busy-1x", "busy-3x"):
        if name not in cases:
            continue
        captures = cases[name]["captures"]
        entries = [(label, captures[label]) for label in labels if label in captures]
        entries.extend((label, sample) for label, sample in captures.items() if label.startswith("voice-"))
        if not entries:
            continue
        columns, width, height = 3, 340, 352
        rows = (len(entries) + columns - 1) // columns
        sheet = Image.new("RGB", (width * columns, height * rows), "#151718")
        draw = ImageDraw.Draw(sheet)
        for i, (label, entry) in enumerate(entries):
            x, y = i % columns * width + 10, i // columns * height + 9
            frame = Image.open(out / name / entry["image"]).convert("RGB")
            sheet.paste(frame.resize((320, 288), Image.Resampling.NEAREST), (x, y))
            draw.text((x, y + 293), f'{label.replace("-", " ")}  |  Tick {entry["tick"]}',
                      fill="#e8e5d9")
            foe = f'Fungus {entry["foe_hp"]}/6 HP' if entry["foe_phase"] else "Fungus absent"
            draw.text((x, y + 307), f'Drill {entry["drill_hp"]}/12 HP    {foe}    Ore {entry["ore"]}',
                      fill="#d4cbb0")
            spoken = entry["speech"]["words"] if entry["speech"] and entry.get("bubble") else ""
            draw.text((x, y + 321), spoken, fill="#f0d68b")
            if entry.get("hit_creatures"):
                draw.text((x, y + 335), "Hand hit " + ", ".join(entry["hit_creatures"]), fill="#aad6d6")
        sheet.save(out / f"{name}-lcd-sheet.png")


def comparison(out, report):
    lines = [
        "# Mine encounter comparison",
        "",
        f'ROM SHA-256 `{report["rom_sha256"]}`.',
        "",
        "| Case | Kill tick | Drill HP lost | Defence and return ticks | Ore extracted | Wages | Slowest active tick |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, run in report["cases"].items():
        killed = run["died_at"] if run["died_at"] is not None else "None"
        lines.append(f'| {name} | {killed} | {run["drill_damage"]} | {run["blocked_ticks"]} | '
                     f'{run["ore"]} | ${run["wages"]} | {run["slowest_active_tick"]} LCD frames |')
    lines += [
        "",
        "Kill ticks are measured from the first observed trial tick. The busy cases also exercise a pause and the Bestiary.",
        "The tower-only lane assigns the posted hand to the tower, so the empty drill produces no ore.",
        "",
    ]
    (out / "comparison.md").write_text("\n".join(lines))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--baseline", action="store_true",
                        help="Exercise the controls and comparison fixture on the earlier cartridge")
    parser.add_argument("--case", action="append", default=[],
                        help="Run only this profile for diagnostics. Repeat to select several.")
    args = parser.parse_args()
    args.rom = args.rom.resolve()
    assert args.rom.with_suffix(".noi").is_file()
    args.out.mkdir(parents=True, exist_ok=True)
    hashes = dict(rom_sha256=digest(args.rom), symbols_sha256=digest(args.rom.with_suffix(".noi")))
    report = dict(**hashes, pyboy=version("pyboy"), baseline=args.baseline, cases={})
    try:
        battery, turn, creation = make_journal(args.rom, args.out / "fixture", args.baseline)
        report.update(journal_sha256=sha256(battery).hexdigest(), journal_creation=creation)
        for scale in (1, 3):
            profiles = [
                ("quiet", (DRILL,), 0, {"threat": False}),
                ("vacant", (), 0, {}),
                ("tower", (TOWER,), 0, {}),
                ("rank-0", (DRILL,), 0, {}),
                ("rank-5", (DRILL,), 5, {}),
                ("busy", (DRILL, TOWER), 5, {"busy": True}),
            ]
            if scale == 1:
                profiles.extend((f"rank-{rank}", (DRILL,), rank, {}) for rank in range(1, 5))
                profiles.append(("unpaid", (DRILL,), 0, {"unpaid": True}))
            for label, posts, rank, flags in profiles:
                name = f"{label}-{scale}x"
                if args.case and name not in args.case:
                    continue
                result = run_case(args.rom, args.out, battery, turn, name, posts, rank, scale,
                                  args.baseline, **flags)
                report["cases"][name] = result
                print(name, {key: result[key] for key in ("died_at", "hits", "drill_damage", "ore", "wages")},
                      flush=True)
        if args.case:
            assert set(args.case) == set(report["cases"]), args.case
        else:
            report["official_journey"] = official_journey(args.rom, args.out / "cavern-watch", args.baseline)
            qualify(report["cases"], args.baseline)
        annotated(args.out, report["cases"])
        comparison(args.out, report)
        assert hashes == dict(rom_sha256=digest(args.rom), symbols_sha256=digest(args.rom.with_suffix(".noi")))
        report["passed"] = True
        report["qualified"] = not args.case and not args.baseline
    except Exception as error:
        report["passed"] = False
        report["error"] = str(error)
        raise
    finally:
        (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    assert __debug__, "The replay requires Python assertions"
    main()
