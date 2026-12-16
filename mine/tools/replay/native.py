#!/usr/bin/env python3
"""Drive an exact GBDK cartridge with input events and read-only PyBoy probes."""

import argparse
from collections import Counter
from dataclasses import asdict, dataclass
from hashlib import sha256
from importlib.metadata import version
import json
from math import ceil
from pathlib import Path
import re
from struct import unpack_from
import sys

from PIL import Image, ImageDraw
from pyboy import PyBoy

MINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MINE / "tools"))
sys.dont_write_bytecode = True
from fsm_graph import SETTLEMENT, load_definition, read_definition, settlement_projection, trace_matches


WORD_FIELDS = "cash extracted sold revenue fuel_paid wages_paid spent tick seed".split()
BYTE_FIELDS = (
    "debt power demand powered fuel tech wave machine_count steam_service "
    "freight_service labour_service crew truck_load truck_tier truck_timer "
    "truck_away crane_load crane_tier"
).split()
MACHINE_FIELDS = "x y kind hp max_hp timer ore powered tier phase connected".split()
CART_FIELDS = "x y load tier phase timer target".split()
LIFT_FIELDS = "y target load tier phase timer hp max_hp".split()
ENEMY_FIELDS = "x y kind hp timer phase target".split()
UI_FIELDS = "x y scroll selection mode interaction viewport last_reason session".split()
UI_MODE_OFFSET = UI_FIELDS.index("mode")
UI_SESSION_OFFSET = UI_FIELDS.index("session")
ACTIVE, PAUSED, SEED_EDITOR, RESTART_CONFIRM, CODEX, TITLE, TITLE_CODEX = range(1, 8)
FULLSCREEN_MODES = (CODEX, TITLE, TITLE_CODEX)
MAX_MACHINES = 24
CART_COUNT = 4
ENEMY_COUNT = 3
LAYOUT_SIZE = 2 * len(WORD_FIELDS) + len(BYTE_FIELDS) + (
    MAX_MACHINES * len(MACHINE_FIELDS) + CART_COUNT * len(CART_FIELDS)
    + len(LIFT_FIELDS) + ENEMY_COUNT * len(ENEMY_FIELDS)
)
MODELS = (
    "MINE_FSM_FREIGHT", "MINE_FSM_TRUCK", "MINE_FSM_THREAT", "MINE_FSM_DRILL",
    "MINE_FSM_MODE", "MINE_FSM_INTERACTION", "MINE_FSM_VIEWPORT",
    "MINE_FSM_CONSTRUCTION", "MINE_FSM_RESEARCH",
)
TAP_BUDGET = 6
INTERVAL_BUDGET = 24
PAD_BITS = {"right": 1, "left": 2, "up": 4, "down": 8, "a": 16, "b": 32, "select": 64, "start": 128}
PANEL_REVEAL_BUDGET = 12
PANEL_PHASE_BOUNDS = (
    None, (64, 64, 96, 80), (40, 56, 120, 88),
    (24, 48, 136, 96), (8, 40, 152, 104),
)
PANEL_TEXT_X, PANEL_TEXT_Y = 3, 6
PANEL_TEXT_TILES, PANEL_TEXT_ROWS = 15, 6
PANEL_FIRST_TEXT_TILE = 16
PANEL_TILE_MASK = 0x88  # CGB bank 1 and priority over scene objects
PANEL_FOCUS_TILE = 6
HUD_TEXT_SPANS = (((1, 3), (6, 4), (11, 4), (16, 3)),
                  ((1, 3), (5, 4), (10, 4), (15, 4)))
GAUGE_TEXT_SPANS = (((2, 3), (7, 3), (13, 2), (18, 2)),
                    ((1, 4), (8, 2), (13, 2), (17, 3)))
CURSOR_MARKS = (
    (0, 0, (216, 248, 248)), (7, 0, (216, 248, 248)),
    (0, 7, (216, 248, 248)), (7, 7, (216, 248, 248)),
    (1, 1, (144, 184, 224)), (6, 6, (144, 184, 224)),
)
FIELD, CONTEXT, BUILD, TECH, INFO, STATUS, CONFIRM_BUILD, CONFIRM_TECH, CONFIRM_REPAIR, DISPATCH, CONFIRM_SITE = range(11)
BUILD_ACTIONS = (
    "CLEAR", "DRILL", "RAIL", "BOILER", "TURRET", "CRANE", "HEAVY DRILL",
    "ARC TURRET", "FAST CART", "ARMOUR LIFT", "SINK", "TUNNEL", "LAMP",
)
WORLD_WIDTH = 20
WORLD_HEIGHT = 64
SHAFT_X = 10
SURFACE_Y = 4
WORLD_ROWS = {
    "terrain": ("terrain", 64), "buildings": ("building", 5), "ore": ("ore", 4),
    "alternate_ore": ("alternate_ore", 3), "lights": ("light", 4),
}
ROM_BANK_BYTES = 0x4000
GALLERY_TAG_MASK = 0xC0
GALLERY_FLOOR = 0x80
GALLERY_HEADROOM = 0xC0
SHAFT_CELL = 0xC1
SURFACE_CELL = 0xC2
GALLERY_LAMP = 0x20
STRUCTURE_MASK = 0x07
RAIL_MASK = 0x18
# Packed gallery structures map to the public BuildingKind identifiers.
GALLERY_BUILDINGS = (0, 1, 3, 4, 6, 7, 0xFF, 0)


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def symbols(path):
    return {name: int(address, 16) for name, address in re.findall(
        r"^DEF (\S+) 0x([A-Fa-f0-9]+)$", path.read_text(), flags=re.M
    )}


def rom_location(value):
    address = value & 0xFFFF
    require(address < 2 * ROM_BANK_BYTES, f"expected a ROM symbol: {value:#x}")
    bank = (value >> 16 or 1) if address >= ROM_BANK_BYTES else 0
    return bank, address


def p95(values):
    ordered = sorted(values)
    return ordered[ceil(len(ordered) * 0.95) - 1] if ordered else None


def cursor_visible(image, x, y, scroll):
    return all(image.getpixel((x * 8 + dx, (y - scroll) * 8 + dy)) == color
               for dx, dy, color in CURSOR_MARKS)


def packed_floor(cell):
    return (cell & GALLERY_TAG_MASK) == GALLERY_FLOOR


def packed_terrain(cell):
    if cell < GALLERY_FLOOR:
        return 2 if cell else 1
    if cell == SHAFT_CELL:
        return 5
    if cell == SURFACE_CELL:
        return 6
    return 0


def open_rows(topology):
    if "gallery_rows" in topology:
        return topology["gallery_rows"]
    return [row for row in topology["chosen_levels"] if row]


def ore_stock(topology, x, y):
    if "cells" in topology:
        value = topology["cells"][y + 1][x]
        return value if value < GALLERY_FLOOR else 0
    return topology["ore"][topology["chosen_levels"].index(y)][x]


def site_lit(topology, x, y):
    if "cells" not in topology:
        return bool(topology["lights"][topology["chosen_levels"].index(y)][x] & 1)
    row = topology["cells"][y]
    if not packed_floor(row[x]):
        return False
    side = range(0, SHAFT_X) if x < SHAFT_X else range(SHAFT_X + 1, WORLD_WIDTH)
    return any(abs(column - x) <= 2 and packed_floor(row[column]) and row[column] & GALLERY_LAMP
               for column in side)


@dataclass
class Snapshot:
    ui: dict
    mine: dict
    machines: list
    carts: list
    lift: dict
    enemies: list

    def machine(self, x, y):
        return next((machine for machine in self.machines
                     if (machine["x"], machine["y"]) == (x, y)), None)

    def hostiles(self):
        return sum(enemy["hp"] > 0 for enemy in self.enemies)


class Replay:
    def __init__(self, rom, noi, out):
        self.rom, self.noi, self.out = rom, noi, out
        self.out.mkdir(parents=True, exist_ok=True)
        self.labels = symbols(noi)
        self.fullscreen_ui = "_ui_title_init" in self.labels
        self.ui_fields = (*UI_FIELDS, "title_selection") if self.fullscreen_ui else UI_FIELDS
        self.packed_world = "_world_surface_buildings" in self.labels
        self.drill_salvage = "_sim_retire_drill" in self.labels
        self.boy = PyBoy(str(rom), window="null", log_level="ERROR")
        self.boy.set_emulation_speed(0)
        self.frame = 0
        self.held = ""
        self.last_button = ""
        self.previous = None
        self.last_tick_frame = None
        self.continuous_idle = False
        self.steps, self.checkpoints, self.captures = [], [], []
        self.orders = []
        self.intervals, self.button_times = [], []
        self.state_edges = {}
        self.unmapped = []
        self.offsets = set()
        self.camera_updates = []
        self.pending_camera = None
        self.min_stack = 0xFFFF
        self.peak_sprites = [0, 0]
        self.peak_machines = 0
        self.peak_enemies = 0
        self.case = "cold-boot"
        self.menu_focus_tile = None
        self.wait_start = self.labels["_vsync"]
        self.wait_end = self.labels[".remove_VBL"]
        self.frame_settled = self.labels.get("_mine_frame_settled")
        self.pad_sample = self.labels.get("_mine_pad_sample")
        self.ambient_busy = self.labels.get("_mine_ambient_busy")
        self.panel_rows_pending = self.labels.get("_mine_panel_rows_pending")
        self.floating_panel = "_mine_panel_phase" in self.labels
        self.field_guide = self.fullscreen_ui or "_ui_menu_icon" in self.labels
        self.framed_hud = "_mine_hud_icons" in self.labels
        self.order_funds = "_sim_credit_available" in self.labels
        self.hud_text_spans = GAUGE_TEXT_SPANS if self.framed_hud else HUD_TEXT_SPANS
        if self.floating_panel:
            font = self.rom_span("_mine_panel_font", 95 * 6)
            self.panel_glyphs = {tuple(font[index:index + 6]): chr(32 + index // 6)
                                 for index in range(0, len(font), 6)}
            require(len(self.panel_glyphs) == 95, "two compact glyphs use the same pixel pattern")
        else:
            glyph_base = self.labels["_mine_bg_tiles"]
            glyph_end = self.labels["_mine_bg_palettes"]
            self.glyph_start = (glyph_end - glyph_base) // 16 - 50
            self.glyphs = self.rom_span("_mine_glyphs", 50).decode("ascii")
            require(self.glyph_start >= 1 and self.glyphs.startswith(" 0123456789ABC"),
                    "same-build glyph symbols did not describe the expected font")
        self.previous_panel_phase = 0
        definition_path = MINE / "src/fsm.def"
        definition = read_definition(definition_path)
        self.definition_sha = sha256(definition.encode("utf-8")).hexdigest()
        self.model = load_definition(definition)
        self.defence_model = self.packed_world and "MINE_FSM_DEFENCE" in self.model.machines
        self.edge_table = {}
        for machine, source, edge in self.model.transitions():
            before = machine.states[source].value
            after = machine.states[edge.target].value
            record = (machine.value, before, machine.events[edge.event], after, edge.id)
            self.edge_table.setdefault((machine.id, before, after), []).append(record)

    def read(self, label, size):
        address = self.labels[label]
        if (address & 0xFFFF) < 2 * ROM_BANK_BYTES:
            bank, pc = rom_location(address)
            return self.boy.memory[bank, pc:pc + size]
        return self.boy.memory[address:address + size]

    def rom_span(self, label, count):
        bank, address = rom_location(self.labels[label])
        start = bank * ROM_BANK_BYTES + address % ROM_BANK_BYTES
        return self.rom.read_bytes()[start:start + count]

    def topology(self):
        def rows(name, count):
            cells = bytes(self.read(f"_world_{name}_cells", count * WORLD_WIDTH))
            return [list(cells[start:start + WORLD_WIDTH])
                    for start in range(0, len(cells), WORLD_WIDTH)]

        if self.packed_world:
            cells = rows("terrain", WORLD_HEIGHT)
            return {
                "shaft_bottom": self.read("_world_shaft_depth", 1)[0],
                "gallery_rows": [y for y, row in enumerate(cells) if any(map(packed_floor, row))],
                "cells": cells,
                "terrain": [[packed_terrain(cell) for cell in row] for row in cells],
                "surface_buildings": list(self.read("_world_surface_buildings", WORLD_WIDTH)),
            }
        return {
            "shaft_bottom": self.read("_world_shaft_depth", 1)[0],
            "chosen_levels": list(self.read("_world_chosen_levels", 4)),
            **{key: rows(name, count) for key, (name, count) in WORLD_ROWS.items()},
        }

    def topology_identity(self):
        return sha256(json.dumps(self.topology(), separators=(",", ":")).encode()).hexdigest()

    def snapshot(self):
        data = self.read("_mine_sim", LAYOUT_SIZE + (2 + MAX_MACHINES if self.drill_salvage else 0))
        ui = dict(zip(self.ui_fields, self.read("_ui", len(self.ui_fields))))
        ledger = dict(zip(WORD_FIELDS, unpack_from("<" + "H" * len(WORD_FIELDS), bytes(data))))
        ledger.update(zip(BYTE_FIELDS, data[2 * len(WORD_FIELDS):]))
        require(ledger["machine_count"] <= MAX_MACHINES, "wrong machine count from ROM symbols")
        offset = 2 * len(WORD_FIELDS) + len(BYTE_FIELDS)

        def group(fields, count):
            nonlocal offset
            records = []
            for _ in range(count):
                end = offset + len(fields)
                records.append(dict(zip(fields, data[offset:end])))
                offset = end
            return records

        machines = group(MACHINE_FIELDS, MAX_MACHINES)[:ledger["machine_count"]]
        carts = group(CART_FIELDS, CART_COUNT)
        lift, = group(LIFT_FIELDS, 1)
        enemies = group(ENEMY_FIELDS, ENEMY_COUNT)
        if self.drill_salvage:
            ledger["salvage"], = unpack_from("<H", bytes(data), offset)
            offset += 2
            for machine, basis in zip(machines, data[offset:offset + MAX_MACHINES]):
                machine["drill_basis"] = basis
            offset += MAX_MACHINES
        require(offset == len(data), "ROM state layout did not match the inspector")
        return Snapshot(ui, ledger, machines, carts, lift, enemies)

    def oam(self):
        memory = self.boy.memory[0xFE00:0xFEA0]
        objects = []
        scanlines = [0] * 144
        for index in range(40):
            y, x, tile, flags = memory[index * 4:index * 4 + 4]
            if not (0 < y < 160 and 0 < x < 168):
                continue
            objects.append([index, x - 8, y - 16, tile, flags])
            for line in range(max(0, y - 16), min(144, y - 8)):
                scanlines[line] += 1
        return objects, max(scanlines)

    def compare(self, machine, before, after, instance="", edge_id=None):
        if before == after and edge_id is None:
            return
        choices = self.edge_table.get((machine, before, after), [])
        if edge_id is not None:
            choices = [record for record in choices if record[4] == edge_id]
        if len(choices) > 1 and machine == "MINE_FSM_INTERACTION":
            events = self.model.machines[machine].events
            names = {
                "a": ("MINE_INTERACTION_RETURN_SURFACE", "MINE_INTERACTION_SUCCESS"),
                "b": ("MINE_INTERACTION_BACK",),
                "select": ("MINE_INTERACTION_EXIT", "MINE_INTERACTION_OPEN_DISPATCH"),
            }.get(self.last_button, ())
            mapped = [record for record in choices if record[2] in {events.get(name) for name in names}]
            if mapped:
                choices = mapped
        if len(choices) != 1:
            self.unmapped.append({
                "machine": machine, "from": before, "to": after,
                "frame": self.frame, "instance": instance,
                "options": [record[4] for record in choices],
            })
            return
        record, = choices
        detail = self.state_edges.setdefault(record, {
            "count": 0, "first_frame": self.frame, "first_instance": instance,
            "case": self.case,
        })
        detail["count"] += 1

    def observe(self, state):
        prior = self.previous
        ui, mine = state.ui, state.mine
        self.previous = state
        if ui["mode"] == 1 and ui["interaction"] == FIELD:
            self.offsets.add(ui["scroll"])
        if prior is None or ui["scroll"] != prior.ui["scroll"]:
            require(self.pending_camera is None, "camera target replaced before reaching video hardware")
            self.pending_camera = {
                "case": self.case, "offset": ui["scroll"], "render_settled_frame": self.frame,
            }
        if prior is None:
            self.compare(MODELS[4], 0, ui["mode"], "power-on")
        if prior and ui["session"] != prior.ui["session"]:
            require(ui["mode"] == ACTIVE and prior.ui["mode"] in (RESTART_CONFIRM, TITLE),
                    "session started outside New Game or restart confirmation")
            if prior.ui["mode"] == TITLE:
                self.compare(MODELS[4], TITLE, ACTIVE, "new game")
            else:
                # The restart and initialization both complete within one settle.
                self.compare(MODELS[4], RESTART_CONFIRM, 0, "confirmed seed restart (composite)")
                self.compare(MODELS[4], 0, ACTIVE, "confirmed seed restart (composite)")
            self.continuous_idle = False
            self.last_tick_frame = None
        elif prior:
            for key, model in (("mode", 4), ("interaction", 5), ("viewport", 6)):
                self.compare(MODELS[model], prior.ui[key], ui[key])
            if prior.ui["scroll"] != ui["scroll"] and prior.ui["viewport"] == ui["viewport"] == 1:
                self.compare(MODELS[6], 1, 1, edge_id="viewport_scroll_middle")
            if prior.ui["scroll"] != ui["scroll"] and prior.ui["viewport"] == ui["viewport"] == 2:
                self.compare(MODELS[6], 2, 2, edge_id="viewport_bottom_reframe")
            self.compare(MODELS[8], prior.mine["tech"], mine["tech"])
            self.compare(MODELS[1], prior.mine["truck_away"], mine["truck_away"])
            self.compare(MODELS[0], prior.lift["phase"], state.lift["phase"], "lift")
            for index, (left, right) in enumerate(zip(prior.carts, state.carts)):
                self.compare(MODELS[0], left["phase"], right["phase"], f"cart {index}")
            for index, (left, right) in enumerate(zip(prior.enemies, state.enemies)):
                self.compare(MODELS[2], left["phase"], right["phase"], f"threat slot {index}")
            old_machines = {(unit["x"], unit["y"], unit["kind"]): unit for unit in prior.machines}
            for right in state.machines:
                left = old_machines.get((right["x"], right["y"], right["kind"]))
                if left and right["kind"] in (1, 6):
                    self.compare(MODELS[3], left["phase"], right["phase"],
                                 f'drill {right["x"]},{right["y"]}')
                if self.defence_model and left and right["kind"] in (4, 7):
                    self.compare("MINE_FSM_DEFENCE", left["phase"], right["phase"],
                                 f'defence {right["x"]},{right["y"]}')
            if mine["tick"] != prior.mine["tick"]:
                require(mine["tick"] == prior.mine["tick"] + 1, "missed a simulation update")
                if self.continuous_idle and self.last_tick_frame is not None:
                    interval = self.frame - self.last_tick_frame
                    self.intervals.append({
                        "case": self.case, "tick": mine["tick"], "frames": interval,
                        "scroll": ui["scroll"], "machines": mine["machine_count"],
                        "hostiles": state.hostiles(),
                    })
                self.last_tick_frame = self.frame
                self.continuous_idle = not self.held and ui["mode"] == 1 and not ui["interaction"]
        amount = mine["sold"] + mine["crane_load"] + mine["truck_load"] + state.lift["load"]
        amount += sum(cart["load"] for cart in state.carts)
        amount += sum(machine["ore"] for machine in state.machines)
        require(mine["extracted"] == amount, f"unbalanced ore at tick {mine['tick']}")
        starting_cash = 0 if ui["mode"] in (TITLE, TITLE_CODEX) and not ui["session"] else 44
        require(starting_cash + mine["revenue"] + mine.get("salvage", 0)
                == mine["cash"] + mine["spent"] + mine["fuel_paid"] + mine["wages_paid"],
                f"unbalanced accounts at tick {mine['tick']}")
        oam, scanline = self.oam()
        self.peak_sprites = [max(self.peak_sprites[0], len(oam)), max(self.peak_sprites[1], scanline)]
        self.peak_machines = max(self.peak_machines, mine["machine_count"])
        self.peak_enemies = max(self.peak_enemies, state.hostiles())

    def ready(self):
        if self.frame_settled is not None:
            return self.boy.memory[self.frame_settled] == 1
        return (self.wait_start <= self.boy.register_file.PC < self.wait_end
                or (self.ambient_busy is not None and self.boy.memory[self.ambient_busy] == 1))

    def observe_camera(self):
        pending = self.pending_camera
        if pending and self.boy.memory[0xFF42] == (pending["offset"] & 31) * 8:
            self.camera_updates.append({
                **pending, "first_settled_hardware_match_frame": self.frame,
                "settled_frame_delay": self.frame - pending["render_settled_frame"],
            })
            self.pending_camera = None

    def frame_advance(self, render=False):
        require(self.boy.tick(1, render, False), "PyBoy stopped")
        self.frame += 1
        if self.frame_settled is not None:
            self.observe_camera()
        registers = self.boy.register_file
        if self.floating_panel and (self.previous or self.ready()):
            phase = self.panel_phase()
            self.compare("MINE_FSM_PANEL", self.previous_panel_phase, phase)
            self.previous_panel_phase = phase
        if self.frame >= 65 and registers.SP >= 0xC000:
            self.min_stack = min(self.min_stack, registers.SP)
        if self.ready():
            mode = self.boy.memory[self.labels["_ui"] + UI_MODE_OFFSET]
            session = self.boy.memory[self.labels["_ui"] + UI_SESSION_OFFSET]
            if session or (self.fullscreen_ui and mode in (TITLE, TITLE_CODEX)):
                self.observe(self.snapshot())
                self.observe_camera()

    def button(self, button, action):
        if button == self.held:
            return
        if self.steps:
            self.steps[-1]["frames"] = self.frame - self.steps[-1]["frame"]
        if self.held:
            self.boy.button_release(self.held)
        if button:
            self.boy.button_press(button)
            self.last_button = button
            self.continuous_idle = False
        self.held = button
        self.steps.append({"frame": self.frame, "held": [button] if button else [], "action": action})

    def pad_matches(self, buttons):
        if self.pad_sample is None:
            return True
        held = (buttons,) if isinstance(buttons, str) and buttons else buttons
        return self.boy.memory[self.pad_sample] == sum(PAD_BITS[key] for key in held)

    def settle(self, limit=160):
        # During the VBlank wait and idle art update, UI and simulation WRAM
        # describe one settled game state. Live reads during sim_tick can mix two.
        for _ in range(limit):
            self.frame_advance()
            if self.ready() and self.previous and self.pad_matches(self.held):
                return self.previous
        raise AssertionError(f"game did not settle at emulator frame {self.frame}")

    def enter_field(self):
        """Start a cold New Game with the pad when the ROM boots to a title."""
        state = self.settle()
        if self.fullscreen_ui:
            require(state.ui["mode"] == TITLE and state.ui["title_selection"] == 0
                    and state.ui["session"] == 0, "cold title did not focus New Game")
            state = self.tap("a", "start New Game from the cold title")
        require(state.ui["mode"] == ACTIVE and state.ui["session"] == 1,
                "cold start did not enter the first active session")
        return state

    def tap(self, button, label=None, measure=False, on_settle=None):
        require(self.ready() and not self.held, f"pad tap issued amid unfinished update: {label}")
        before_image = None
        before_panel = None
        if measure:
            for _ in range(2):
                self.frame_advance(render=True)
            while not self.ready():
                self.frame_advance(render=True)
            before_image = self.pixel_hash()
            if self.floating_panel:
                before_panel = self.pixel_hash(PANEL_PHASE_BOUNDS[-1])
        state = self.previous
        before = self.frame
        samples = []
        panel_samples = []
        field_samples = []
        measure_cursor = (self.fullscreen_ui and measure and button in ("up", "down", "left", "right")
                          and state.ui["mode"] == ACTIVE and state.ui["interaction"] == FIELD)
        self.button(button, label or f"press {button.upper()}")

        def advance_sample():
            self.frame_advance(render=measure)
            if measure:
                samples.append(self.pixel_hash())
                if self.floating_panel:
                    panel_samples.append(self.pixel_hash(PANEL_PHASE_BOUNDS[-1]))
                if measure_cursor:
                    field_samples.append((self.boy.screen.image.convert("RGB"), self.boy.memory[0xFF42]))

        advance_sample()
        sampled = self.pad_sample is None
        if sampled:
            advance_sample()
        for _ in range(160):
            if not sampled and self.pad_matches(button):
                sampled = True
                self.button("", "release sampled " + (label or button))
            if sampled and self.ready():
                break
            advance_sample()
        else:
            raise AssertionError(f"action did not settle: {label or button}")
        result = self.previous
        if on_settle:
            on_settle()
        settled = self.frame - before
        self.button("", "release")
        advance_sample()
        if measure:
            advance_sample()
        while not self.ready() or not self.pad_matches(""):
            advance_sample()
        self.settle_panel(advance_sample)
        if measure:
            after_image = samples[-1]
            stable_after = None
            first_change = None
            if before_image != after_image:
                first_change = next(index for index, sample in enumerate(samples, 1) if sample != before_image)
                stable_after = max(
                    (index for index, sample in enumerate(samples, 1) if sample != after_image),
                    default=0,
                ) + 1
            group = "field"
            if state.ui["mode"] == 4 and result.ui["session"] != state.ui["session"]:
                group = "shift replacement"
            elif (state.ui["mode"] != 1 or result.ui["mode"] != 1 or
                  state.ui["interaction"] or result.ui["interaction"]):
                group = "panel"
            kind = group
            if group == "panel":
                was_menu = state.ui["mode"] != 1 or bool(state.ui["interaction"])
                is_menu = result.ui["mode"] != 1 or bool(result.ui["interaction"])
                if not was_menu:
                    kind = "opening"
                elif not is_menu:
                    kind = "closing"
                elif button in ("up", "down") and state.ui["selection"] != result.ui["selection"]:
                    kind = "focus"
                else:
                    kind = "redraw"
            panel_change = None
            if before_panel is not None and before_panel != panel_samples[-1]:
                panel_change = next(index for index, sample in enumerate(panel_samples, 1)
                                    if sample != before_panel)
            timing = {
                "case": self.case, "action": label, "button": button,
                "group": group, "kind": kind,
                "start_frame": before, "post_action_vsync_wait_frames": settled,
                "tick": state.mine["tick"], "scroll": state.ui["scroll"],
                "machines": state.mine["machine_count"], "hostiles": state.hostiles(),
                "first_pixel_change_frames": first_change,
                "first_panel_pixel_change_frames": panel_change,
                "first_complete_matching_frame": stable_after,
                "complete_frame_within_budget": None if stable_after is None else stable_after <= TAP_BUDGET,
            }
            if measure_cursor:
                before_cursor = tuple(state.ui[key] for key in ("x", "y", "scroll"))
                after_cursor = tuple(result.ui[key] for key in ("x", "y", "scroll"))
                previous_scroll = (state.ui["scroll"] % 32) * 8
                destination_scroll = (result.ui["scroll"] % 32) * 8
                timing["first_field_response_frames"] = next(
                    (index for index, (image, scroll) in enumerate(field_samples, 1)
                     if before_cursor != after_cursor and scroll == destination_scroll
                     and cursor_visible(image, *after_cursor)
                     and (scroll != previous_scroll or not cursor_visible(image, *before_cursor))), None,
                )
            self.button_times.append(timing)
        return result

    def pixel_hash(self, bounds=None):
        image = self.boy.screen.image
        return sha256((image.crop(bounds) if bounds else image).tobytes()).hexdigest()

    def panel_phase(self):
        return self.read("_mine_panel_phase", 1)[0] if self.floating_panel else 0

    def fullscreen(self, mode):
        return self.fullscreen_ui and mode in FULLSCREEN_MODES

    def settle_panel(self, advance):
        if not self.floating_panel:
            return
        ui = self.previous.ui
        expected = 4 if not self.fullscreen(ui["mode"]) and (
            ui["interaction"] != FIELD or ui["mode"] != ACTIVE) else 0
        for _ in range(PANEL_REVEAL_BUDGET + 1):
            rows = self.boy.memory[self.panel_rows_pending] if self.panel_rows_pending is not None else 0
            if self.ready() and self.panel_phase() == expected and not rows:
                return
            advance()
        raise AssertionError(f"panel did not reach phase {expected} at emulator frame {self.frame}")

    def follow(self, axis, coordinate):
        require(axis in ("x", "y"), "invalid movement axis")
        if self.previous.ui[axis] == coordinate:
            return
        forward = self.previous.ui[axis] < coordinate
        button = ("right" if forward else "left") if axis == "x" else ("down" if forward else "up")
        before = self.frame
        self.button(button, f"hold {button.upper()} to {axis.upper()} {coordinate}")
        for _ in range(700):
            self.frame_advance()
            if self.previous.ui[axis] == coordinate:
                self.button("", "release at destination")
                self.settle()
                require(self.previous.ui[axis] == coordinate, "cursor overshot destination")
                return
        raise AssertionError(f"{button} from frame {before} never reached {axis}={coordinate}")

    def advance(self, condition, limit, label):
        for _ in range(limit):
            if condition(self.previous):
                return self.previous
            self.frame_advance()
        raise AssertionError(f"{label} timed out, tick {self.previous.mine['tick']}, frame {self.frame}")

    def until_tick(self, tick):
        return self.advance(lambda state: state.mine["tick"] >= tick, 30 * max(1, tick - self.previous.mine["tick"]),
                            f"tick {tick}")

    def wait_frames(self, frames):
        for _ in range(frames):
            self.frame_advance()
        return self.settle()

    def read_window(self, row):
        start = 0x9C00 + row * 32
        tiles = self.boy.memory[start:start + 20]
        return "".join(
            self.glyphs[tile - self.glyph_start] if self.glyph_start <= tile < self.glyph_start + 50
            else " " for tile in tiles
        ).strip()

    def panel_map(self, x, y, count=1, bank=0):
        row = (self.boy.memory[0xFF42] // 8 + y) & 31
        start = 0x9800 + row * 32 + x
        return self.boy.memory[bank, start:start + count]

    def compact_tile(self, tile, bank=1):
        start = 0x9000 + (tile if tile < 128 else tile - 256) * 16
        return self.boy.memory[bank, start:start + 16]

    def decode_compact_tile(self, tile, red_till=False, cut_ink=False):
        pattern = self.compact_tile(tile)
        if red_till:
            mask = 0xf0 if tile == 130 else 0xff
            ink_rows = [~pattern[offset] & pattern[offset + 1] & mask
                        for offset in range(2, 14, 2)]
        elif cut_ink:
            ink_rows = [~(pattern[offset] | pattern[offset + 1]) & 0xff
                        for offset in range(2, 14, 2)]
        else:
            ink_rows = [pattern[offset] & pattern[offset + 1] for offset in range(2, 14, 2)]
        characters = []
        for shift in (4, 0):
            glyph = tuple((byte >> shift) & 0xF for byte in ink_rows)
            require(glyph in self.panel_glyphs, f"unknown compact glyph on tile {tile}: {glyph}")
            characters.append(self.panel_glyphs[glyph])
        return "".join(characters)

    def hud_span(self, row, x, count, bank=0):
        # The Hours dial uses the first three Window rows on updated ROMs.
        has_dial = "_shift_dial_draw" in self.labels or "_shift_dial_pit_update" in self.labels
        meter_row = row + (3 if has_dial else 0)
        if "_hud_cash_lens" in self.labels:
            scale = self.boy.memory[self.labels["_mine_zoom_telemetry"] + 1]
            if scale == 3:
                meter_row += 4
        start = 0x9C00 + meter_row * 32 + x
        return self.boy.memory[bank, start:start + count]

    def read_hud(self):
        result = []
        red = False
        if "_hud_cash_lens" in self.labels:
            sim = self.labels["_mine_sim"]
            memory = self.boy.memory
            cash = int.from_bytes(bytes(memory[sim:sim + 2]), "little")
            expense = memory[sim + 18] + memory[self.labels["_hours_field_pay"]]
            red = cash < expense
        for row, spans in enumerate(self.hud_text_spans):
            cells = []
            for x, count in spans:
                tiles = self.hud_span(row, x, count)
                attrs = self.hud_span(row, x, count, bank=1)
                require(all(attr & 8 for attr in attrs), "HUD text is missing its compact tile bank")
                cells.append("".join(self.decode_compact_tile(tile, red and row == 0 and x == 2)
                                     for tile in tiles).strip())
            result.append(cells)
        return result

    def verify_hud(self):
        text = self.read_hud()
        state = self.previous
        ledger = state.mine
        threats = sum(enemy["kind"] != 0 for enemy in state.enemies)
        if self.framed_hud:
            expected = [
                [str(ledger["cash"]), str(ledger["extracted"]), str(ledger["crew"]), str(threats)],
                [f'{ledger["power"]}/{ledger["demand"]}', str(ledger["fuel"]),
                 str(state.ui["y"]), f'{ledger["truck_load"]}/8'],
            ]
            for x, active in ((1, ledger["debt"]), (16, threats)):
                tile, palette = (62, 5) if active else (61, 7)
                if x == 1 and "_hud_cash_lens" in self.labels:
                    tile, palette = 114, 15
                require(self.hud_span(0, x, 1) == [tile] and self.hud_span(0, x, 1, bank=1) == [palette],
                        f"HUD warning at column {x} does not agree with the cartridge state")
        else:
            expected = [
                [f'{ledger["cash"]:05}', f'ORE {min(ledger["extracted"], 999):03}',
                 f'CREW {min(ledger["crew"], 99):02}', f"FOES {threats}"],
                [f'{min(ledger["power"], 99):02}/{min(ledger["demand"], 99):02}',
                 f'FUEL {min(ledger["fuel"], 99):02}', f'DEPTH {state.ui["y"]:02}',
                 f'LOAD {min(ledger["truck_load"], 99):02}'],
            ]
        require(text == expected, f"compact HUD text does not match the cartridge state: {text} != {expected}")
        return text

    def read_menu(self, row, trim=True):
        if not self.floating_panel:
            return self.read_window(row)
        y = PANEL_TEXT_Y + row
        tiles = self.panel_map(PANEL_TEXT_X, y, PANEL_TEXT_TILES)
        attributes = self.panel_map(PANEL_TEXT_X, y, PANEL_TEXT_TILES, bank=1)
        require(all(attr & PANEL_TILE_MASK == PANEL_TILE_MASK for attr in attributes),
                f"panel text row {row} missing priority or pattern bank")
        cut_ink = ("_field_panel_focus_text" in self.labels and
                   self.panel_map(PANEL_TEXT_X - 1, y) == [PANEL_FOCUS_TILE])
        text = "".join(self.decode_compact_tile(tile, cut_ink=cut_ink) if tile >= PANEL_FIRST_TEXT_TILE else "  "
                       for tile in tiles)
        return text.strip() if trim else text

    def focused_menu_rows(self):
        if self.floating_panel:
            return [row for row in range(1, 5)
                    if self.panel_map(2, PANEL_TEXT_Y + row) == [PANEL_FOCUS_TILE]]
        return [row for row in range(1, 5)
                if self.boy.memory[0x9C00 + row * 32] == self.menu_focus_tile]

    def screen(self, name, title):
        self.frame_advance(render=True)
        self.frame_advance(render=True)
        while not self.ready():
            self.frame_advance(render=True)
        native = self.boy.screen.image.convert("RGB")
        require(native.size == (160, 144), f"unexpected native dimensions {native.size}")
        require(len(native.getcolors(256) or []) > 3, "native capture is blank or missing palette")
        path = self.out / f"{name}.png"
        native.save(path)
        oam, scanline = self.oam()
        mine, ui = self.previous.mine, self.previous.ui
        capture = {
            "file": path.name, "sha256": digest(path), "title": title, "frame": self.frame,
            "tick": mine["tick"], "case": self.case, "camera": ui["scroll"],
            "SCY": self.boy.memory[0xFF42], "WY": self.boy.memory[0xFF4A],
            "WX": self.boy.memory[0xFF4B], "sprites": oam, "peak_scanline_sprites": scanline,
        }
        if ui["mode"] == 1:
            require(capture["SCY"] == (ui["scroll"] % 32) * 8 and capture["WX"] == 7,
                    f"incorrect hardware camera or window coordinate in {name}")
            cursor_y = (ui["y"] - ui["scroll"]) * 8
            covered = False
            if self.floating_panel:
                cursor_x = ui["x"] * 8
                x0, y0, x1, y1 = PANEL_PHASE_BOUNDS[-1]
                covered = bool(ui["interaction"] and x0 <= cursor_x < x1 and y0 <= cursor_y < y1)
                capture["selected_cell_inside_panel"] = covered
                capture["reticle_pixels_visible"] = cursor_visible(native, ui["x"], ui["y"], ui["scroll"])
                if not covered:
                    require(capture["reticle_pixels_visible"], f"visible reticle pixels missing in {name}")
            if not covered:
                require(oam and oam[0][:3] == [0, ui["x"] * 8, cursor_y] and cursor_y + 8 <= capture["WY"],
                        f"focused cell is covered or missing in {name}")
        if self.fullscreen(ui["mode"]):
            capture["panel_phase"] = self.panel_phase()
            require(capture["WY"] == 0 and capture["WX"] == 7 and capture["panel_phase"] == 0,
                    f"full-screen window did not cover the LCD in {name}")
        elif self.floating_panel:
            capture["panel_phase"] = self.panel_phase()
            require(capture["WY"] == 128 and capture["WX"] == 7, f"fixed HUD moved in {name}")
            capture["hud_text"] = self.verify_hud()
            if capture["panel_phase"] == 4:
                capture["menu_text"] = self.menu_text()
        if (self.floating_panel or not ui["interaction"]) and ui["mode"] == 1:
            require(capture["WY"] == 128, f"incorrect HUD placement in {name}")
            if self.floating_panel:
                capture["hud_depth"] = int(capture["hud_text"][1][2].removeprefix("DEPTH "))
            else:
                hud = self.boy.memory[0x9C00 + 32 + 12:0x9C00 + 32 + 14]
                capture["hud_depth"] = int("".join(self.glyphs[tile - self.glyph_start] for tile in hud))
            require(capture["hud_depth"] == ui["y"], "fixed HUD shows the wrong cursor depth")
        self.captures.append(capture)
        return capture

    def check(self, name, topology=False, **details):
        checkpoint = {"name": name, "frame": self.frame, "case": self.case, **asdict(self.previous), **details}
        if topology:
            checkpoint["topology_sha256"] = self.topology_identity()
        self.checkpoints.append(checkpoint)
        print(f"{name}: frame {self.frame}, tick {self.previous.mine['tick']}")

    def menu_text(self):
        return [self.read_menu(row) for row in range(PANEL_TEXT_ROWS if self.floating_panel else 16)]

    def choose(self, name, choices=7):
        require(self.floating_panel or self.menu_focus_tile is not None, "menu focus marker is unknown")
        for _ in range(choices):
            marked = self.focused_menu_rows()
            require(len(marked) == 1, f"overlay did not draw one focused option: {self.menu_text()}")
            row, = marked
            label = self.read_menu(row).lstrip(">+*!- ")
            if re.match(rf"^{re.escape(name)}(?: {{2,}}| +[+$0-9]|$)", label):
                return
            self.tap("down", f"move menu selection toward {name}", measure=True)
        raise AssertionError(f"{name} missing at cursor {self.previous.ui}: {self.menu_text()}")

    def open_panel(self, button, interaction, label, focus=0):
        state = self.tap(button, label, measure=True)
        require(state.ui["interaction"] == interaction, f"{label} opened the wrong panel")
        require(state.ui["selection"] == focus, f"{label} did not restore its expected focus")
        if not self.floating_panel and self.menu_focus_tile is None:
            self.menu_focus_tile = self.boy.memory[0x9C00 + (focus + 1) * 32]
            require(self.menu_focus_tile != self.boy.memory[0x9C00], "panel focus and title have identical markers")
        require(self.focused_menu_rows() == [focus + 1], f"{label} did not draw its primary action as focused")
        return state

    def activate(self, name, expected):
        self.choose(name)
        state = self.tap("a", f"open {name.lower()}", measure=True)
        require(state.ui["interaction"] == expected, f"{name} opened the wrong panel")
        return state

    def inspect(self):
        self.open_panel("a", CONTEXT, "open site actions")
        return self.activate("INFO", INFO)

    def close_menus(self):
        current = self.previous.ui["interaction"]
        if current == FIELD:
            return
        if current != DISPATCH:
            focus = int(current in (TECH, CONFIRM_TECH))
            self.open_panel("select", DISPATCH, "open mine office from the current panel", focus=focus)
        state = self.tap("select", "close mine office to field", measure=True)
        require(state.ui["interaction"] == FIELD, "Select did not return to field")

    def return_surface(self):
        self.open_panel("select", DISPATCH, "open dispatch for return to surface")
        self.activate("SURFACE", FIELD)
        require(tuple(self.previous.ui[key] for key in ("x", "y", "scroll")) == (10, 4, 0),
                "surface order did not return the camera and cursor")

    def quote(self, name, price):
        title, line = self.read_menu(0), self.read_menu(1, trim=False)
        label = name
        if name == "BOILER" and "_sim_boiler_rating" in self.labels:
            label = "SHELTERED BOILER 8 STEAM" if self.previous.ui["y"] == SURFACE_Y else "EXPOSED BOILER 10 STEAM"
        require(title == "PLACE ORDER?" and re.fullmatch(rf"{re.escape(label)} +\$?{price}", line),
                f"confirmation did not quote {name} at {price}: {(title, line)}")

    def build(self, choice, price=None, refusal=None, cancel=False, image=None, cancel_with_office=False):
        name = BUILD_ACTIONS[choice]
        self.open_panel("a", CONTEXT, f"open site actions for {name.lower()}")
        parent = CONTEXT
        labels = self.menu_text()[:5]
        if any(re.match(rf"^[>+*! -]*{re.escape(name)}(?: +[$0-9]|$)", line) for line in labels[1:]):
            self.choose(name, choices=4)
        else:
            self.activate("BUILD", BUILD)
            self.choose(name)
            parent = BUILD
        x, y = (self.previous.ui[key] for key in ("x", "y"))
        before = self.previous
        world = self.topology()
        result = self.tap("a", f"review {name.lower()} at {x},{y}", measure=True)
        record = {"action": name, "x": x, "y": y, "tick": before.mine["tick"], "frame": self.frame}
        if refusal:
            reason, words = refusal
            require(result.ui["interaction"] == parent and result.ui["last_reason"] == reason
                    and any(words in line for line in self.menu_text()[:8]),
                    f"unexpected {name} refusal: {result.ui}, {self.menu_text()}")
            self.no_order_effect(before, world, "refusal")
            edge = "menu_build_unavailable" if parent == BUILD else "menu_site_unavailable"
            self.compare(MODELS[5], parent, parent, edge_id=edge)
            self.orders.append({**record, "result": "refused", "charge": 0, "reason": words})
            if image:
                self.screen(*image)
            self.close_menus()
            return
        expected = CONFIRM_SITE if parent == CONTEXT else CONFIRM_BUILD
        require(result.ui["interaction"] == expected, f"confirmation missing for {name}: {self.menu_text()}")
        self.no_order_effect(before, world, "review")
        self.quote(name, price)
        if self.packed_world and choice == 11:
            require(self.read_menu(3) == f"TWO HIGH / DEPTH {y}",
                    f"tunnel confirmation did not expose the exact cut depth: {self.menu_text()}")
        if (self.floating_panel and not self.packed_world and choice == 11 and y in (20, 24)
                and not world["chosen_levels"][1]):
            alternate = 44 - y
            require(self.read_menu(3) == f"LANDING {y} / CLOSES DEPTH {alternate}",
                    f"first excavation did not explain the locked landing: {self.menu_text()}")
        if image:
            self.screen(*image)
        if cancel:
            if cancel_with_office:
                self.open_panel("select", DISPATCH, f"leave {name.lower()} quote for mine office")
            else:
                result = self.tap("b", f"cancel {name.lower()}", measure=True)
                require(result.ui["interaction"] == parent, "cancel did not return to the originating menu")
            self.no_order_effect(before, world, "cancel")
            self.orders.append({**record, "result": "cancelled", "charge": 0, "quoted": price,
                                "button": "select" if cancel_with_office else "b"})
            self.close_menus()
            return
        committed = []
        result = self.tap("a", f"commit {name.lower()} at {x},{y}", measure=True,
                          on_settle=lambda: committed.append(self.topology()))
        # A long redraw can carry the first post-order sample into the next
        # operating tick. Reconcile that tick's receipts and running costs.
        income = sum(result.mine.get(key, 0) - before.mine.get(key, 0) for key in ("revenue", "salvage"))
        operating = sum(result.mine[key] - before.mine[key] for key in ("fuel_paid", "wages_paid"))
        require(result.ui["interaction"] == FIELD and result.mine["spent"] == before.mine["spent"] + price
                and result.mine["cash"] == before.mine["cash"] + income - operating - price,
                f"{name} did not commit at its listed price {price}: interaction {result.ui['interaction']}, "
                f"cash {before.mine['cash']} to {result.mine['cash']}, spent {before.mine['spent']} to "
                f"{result.mine['spent']}, tick {before.mine['tick']} to {result.mine['tick']}")
        self.orders.append({**record, "result": "built", "charge": price, "commit_frame": self.frame})
        self.verify_construction(choice, x, y, world, committed[0], before, result)
        self.compare(MODELS[7], 0, 1, "paid placement and inspected site", edge_id="construction_commit")

    def verify_construction(self, choice, x, y, before, after, prior, state):
        if self.packed_world:
            self.verify_packed_construction(choice, x, y, before, after, prior, state)
            return
        terrain_delta = {
            (column, row) for row, old in enumerate(before["terrain"])
            for column, terrain in enumerate(old) if terrain != after["terrain"][row][column]
        }
        if choice == 10:
            depth = after["shaft_bottom"]
            require(depth == before["shaft_bottom"] + 4 and terrain_delta == {
                (10, row) for row in range(depth - 3, depth + 1)
            } and all(after["terrain"][row][10] == 5 for row in range(depth - 3, depth + 1)),
                    f"shaft order changed unexpected cells: {terrain_delta}")
        elif choice == 11:
            require(terrain_delta == {(x, y), (x, y - 1)}
                    and after["terrain"][y][x] == after["terrain"][y - 1][x] == 0
                    and after["shaft_bottom"] == before["shaft_bottom"]
                    and after["buildings"] == before["buildings"],
                    f"tunnel order changed unexpected cells: {terrain_delta}")
        else:
            require(not terrain_delta, f"equipment at {(x, y)} changed terrain: {terrain_delta}")
            band = 4 if y == 4 else after["chosen_levels"].index(y)
            if choice == 12:
                fixtures = [(column, level) for level, row in enumerate(before["lights"])
                            for column, light in enumerate(row)
                            if (light ^ after["lights"][level][column]) & 2]
                require(fixtures == [(x, band)] and after["lights"][band][x] & 2
                        and after["buildings"] == before["buildings"],
                        f"lamp at {(x, y)} did not preserve underlying equipment")
            else:
                require(after["buildings"][band][x] == choice,
                        f"equipment of kind {choice} missing at {(x, y)}")

    def verify_packed_construction(self, choice, x, y, before, after, prior, state):
        updated = {
            (column, row) for row, old in enumerate(before["cells"])
            for column, value in enumerate(old) if value != after["cells"][row][column]
        }
        drill_stock = {(unit["x"], unit["y"] + 1) for unit in prior.machines if unit["kind"] in (1, 6)}
        extracted = 0
        for column, row in updated & drill_stock:
            old, new = before["cells"][row][column], after["cells"][row][column]
            if 0 <= new < old < GALLERY_FLOOR:
                extracted += old - new
                updated.remove((column, row))
        require(extracted == state.mine["extracted"] - prior.mine["extracted"],
                "live stock debit did not match the extraction ledger at the order boundary")
        surface_updates = {column for column, value in enumerate(before["surface_buildings"])
                           if value != after["surface_buildings"][column]}
        if choice == 10:
            bottom = before["shaft_bottom"] + 4
            shaft = {(SHAFT_X, row) for row in range(bottom - 3, bottom + 1)}
            require(after["shaft_bottom"] == bottom and updated == shaft and not surface_updates
                    and all(after["cells"][row][column] == SHAFT_CELL for column, row in shaft),
                    f"shaft order changed unexpected cells: {updated}")
            return
        require(before["shaft_bottom"] == after["shaft_bottom"], "order unexpectedly extended the shaft")
        previous = before["cells"][y][x]
        current = after["cells"][y][x]
        if choice == 11:
            require(updated == {(x, y), (x, y - 1)} and not surface_updates and current == GALLERY_FLOOR
                    and after["cells"][y - 1][x] == GALLERY_HEADROOM,
                    f"tunnel order changed unexpected cells: {updated}")
        elif y == SURFACE_Y:
            require(not updated and surface_updates == {x} and after["surface_buildings"][x] == choice,
                    f"surface equipment order changed unexpected sites: {surface_updates}")
        elif choice == 12:
            require(updated == {(x, y)} and not surface_updates and current == previous | GALLERY_LAMP,
                    f"lamp at {(x, y)} failed to preserve the pad")
        elif choice in (2, 8):
            rail = 0x08 if choice == 2 else 0x10
            require(updated == {(x, y)} and not surface_updates and current == (previous & ~RAIL_MASK) | rail,
                    f"rail at {(x, y)} failed to preserve the pad")
        else:
            expected = {(x, y)}
            if choice == 7:
                capacitor = x - 1 if x < SHAFT_X else x + 1
                expected.add((capacitor, y))
                old = before["cells"][y][capacitor]
                new = after["cells"][y][capacitor]
                require(packed_floor(new) and new & STRUCTURE_MASK == 6
                        and old & ~STRUCTURE_MASK == new & ~STRUCTURE_MASK,
                        "arc capacitor did not preserve its trackbed and lamp")
            require(updated == expected and not surface_updates and packed_floor(current)
                    and GALLERY_BUILDINGS[current & STRUCTURE_MASK] == choice
                    and previous & ~STRUCTURE_MASK == current & ~STRUCTURE_MASK,
                    f"equipment at {(x, y)} changed unexpected cells: {updated}")

    def no_order_effect(self, prior, topology, action):
        require((asdict(prior) | {"ui": {}}) == (asdict(self.previous) | {"ui": {}})
                and self.topology() == topology, f"{action} changed world, equipment or accounts")

    def research(self, choice, bit=None, price=None, refusal=False, image=None):
        self.open_panel("select", DISPATCH, "open dispatch for technology")
        self.activate("RESEARCH", TECH)
        name = ("HAULAGE", "EXTRACTION", "ARMOUR", "GUNNERY")[choice]
        self.choose(name, choices=4)
        before = self.previous.mine.copy()
        result = self.tap("a", f"review {name.lower()} research", measure=True)
        if refusal:
            require(result.ui["interaction"] == TECH and result.ui["last_reason"] == 3 and result.mine == before,
                    "locked research bypassed its prerequisites")
            self.compare(MODELS[5], TECH, TECH, edge_id="menu_research_unavailable")
        else:
            require(result.ui["interaction"] == CONFIRM_TECH,
                    f"{name} was not offered with cash {before['cash']}: {self.menu_text()}")
            self.quote(name, price)
            if image:
                self.screen(*image)
            result = self.tap("a", f"commit {name.lower()} research", measure=True)
            require(result.ui["interaction"] == TECH and result.mine["tech"] == before["tech"] | bit
                    and result.mine["spent"] == before["spent"] + price and result.mine["cash"] == before["cash"] - price,
                    f"{name} did not commit at its listed price")
        self.close_menus()

    def repair(self, x, y):
        self.follow("x", x)
        self.follow("y", y)
        self.open_panel("a", CONTEXT, "open damaged machine actions")
        self.activate("REPAIR", CONFIRM_REPAIR)
        before = self.previous.machine(x, y)
        require(before and 0 <= before["hp"] < before["max_hp"], "repair fixture was undamaged")
        spent = self.previous.mine["spent"]
        price = 2 + (before["max_hp"] - before["hp"]) // 2
        self.quote("REPAIR", price)
        result = self.tap("a", "confirm repair", measure=True)
        restored = result.machine(x, y)
        require(result.ui["interaction"] == FIELD and restored["hp"] == restored["max_hp"]
                and restored["ore"] == before["ore"] and result.mine["spent"] == spent + price,
                "repair lost cargo, used the wrong cost or failed to restore condition")
        return restored

    def save(self, failure, contact_sheet=True):
        if self.steps:
            self.steps[-1]["frames"] = self.frame - self.steps[-1]["frame"]
        rom = self.rom.read_bytes()
        interval_groups = {}
        for row in self.intervals:
            key = row["case"]
            interval_groups.setdefault(key, []).append(row["frames"])
        cadence = {
            key: {"count": len(values), "p95": p95(values), "max": max(values),
                  "histogram": dict(sorted(Counter(values).items()))}
            for key, values in interval_groups.items()
        }
        completed_taps = [row["first_complete_matching_frame"] for row in self.button_times
                          if row["first_complete_matching_frame"] is not None]
        results = {
            "rom": {"file": self.rom.name, "sha256": digest(self.rom), "noi_sha256": digest(self.noi),
                    "bytes": len(rom), "title": rom[0x134:0x143].rstrip(b"\0").decode("ascii"),
                    "cgb_flag": rom[0x143], "cartridge_type": rom[0x147],
                    "rom_size_code": rom[0x148], "ram_size_code": rom[0x149],
                    "header_checksum": rom[0x14D], "global_checksum": rom[0x14E:0x150].hex()},
            "environment": {"pyboy": version("pyboy"), "python": sys.version.split()[0], "window": "null",
                            "input": "PyBoy button_press/button_release only", "memory_writes": 0,
                            "modeled_state_source": "read-only exact build .noi symbols and live WRAM"},
            "frames": self.frame, "first_failure": failure,
            "camera_offsets_observed": sorted(self.offsets), "captures": self.captures,
            "camera_register_updates": self.camera_updates,
            "checkpoints": self.checkpoints, "construction_orders": self.orders,
            "input_trace": self.steps,
            "model": {"definition_sha256": self.definition_sha, "observed": [
                {"machine": record[0], "source_state": record[1], "event": record[2],
                 "target_state": record[3], "edge": record[4], **detail}
                for record, detail in self.state_edges.items()
            ], "sampled_unmapped": self.unmapped},
            "performance": {
                "budgets": {"sprites_per_frame": 40, "sprites_per_scanline": 10,
                            "active_interval_p95_frames": INTERVAL_BUDGET, "pad_to_visible_frames": TAP_BUDGET},
                "observed": {"peak_oam_sprites": self.peak_sprites[0], "peak_scanline_sprites": self.peak_sprites[1],
                             "peak_machines": self.peak_machines, "peak_live_threats": self.peak_enemies,
                             "lowest_sampled_stack_pointer": hex(self.min_stack),
                             "active_interval_by_case": cadence,
                             "oam_budgets_pass": self.peak_sprites[0] <= 40 and self.peak_sprites[1] <= 10,
                             "active_interval_p95_pass": all(group["p95"] <= INTERVAL_BUDGET for group in cadence.values()),
                             "visual_timing": {
                                 "metric": "First rendered frame in the sustained sequence matching the final complete native image",
                                 "sampled_taps": len(self.button_times), "visible_taps": len(completed_taps),
                                 "p95_frames": p95(completed_taps),
                                 "max_frames": max(completed_taps, default=None),
                                 "over_budget": sum(frames > TAP_BUDGET for frames in completed_taps),
                             }},
                "pad_taps": self.button_times,
                "native_intervals": self.intervals,
            },
        }
        manifest = {"schema_version": 1, "definition_sha256": self.definition_sha, **asdict(self.model)}
        if "_settlement_stage" in self.labels:
            manifest["presentation"] = {
                "settlement": settlement_projection(SETTLEMENT.read_text(encoding="utf-8"))
            }
        manifest_path = self.out / "transition-manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
        if self.packed_world:
            results["model"]["manifest_sha256"] = digest(manifest_path)
        (self.out / "native-replay.json").write_text(json.dumps(results, indent=2) + "\n")
        lines = [" ".join(map(str, record)) for record in self.state_edges]
        if lines:
            report = "\n".join(lines) + "\n"
            trace_matches(self.model, report)
            (self.out / "observed-model.trace").write_text(report)
        if contact_sheet:
            self.contact_sheet()

    def contact_sheet(self):
        if not self.captures:
            return
        columns, width, height = 3, 340, 331
        rows = ceil(len(self.captures) / columns)
        page = Image.new("RGB", (columns * width, rows * height), "#212526")
        label = ImageDraw.Draw(page)
        for index, capture in enumerate(self.captures):
            x, y = (index % columns) * width + 10, (index // columns) * height + 10
            with Image.open(self.out / capture["file"]) as original:
                page.paste(original.resize((320, 288), Image.Resampling.NEAREST), (x, y))
            label.text((x, y + 291), capture["title"], fill="#f8efe0")
            label.text((x, y + 307),
                       f'Frame {capture["frame"]}  |  Tick {capture["tick"]}  |  Offset {capture["camera"]}',
                       fill="#a2b4ab")
        page.save(self.out / "native-contact-sheet.png")


def starter_sale(replay, showcase=True):
    milestones = (
        ("starter drill buffer", lambda state: state.machine(7, 8)["ore"] > 0),
        ("loaded starter cart", lambda state: state.carts[0]["load"] == 6 and state.carts[0]["x"] != 10),
        ("ascending starter lift", lambda state: state.lift["load"] == 6 and state.lift["y"] > 4),
        ("starter crane transfer", lambda state: state.mine["crane_load"] > 0),
        ("docked starter truck", lambda state: state.mine["truck_load"] == 6 and not state.mine["truck_away"]),
    )
    for name, condition in milestones:
        state = replay.advance(condition, 2500, name)
        require(state.mine["sold"] == state.mine["revenue"] == 0, f"credited cash before {name}")
        if showcase:
            replay.check(name)
    state = replay.advance(lambda state: state.mine["sold"] > 0, 1000, "first sale")
    require(state.mine["sold"] == 6 and state.mine["revenue"] == 30
            and state.mine["truck_away"] == 1 and state.mine["truck_load"] == 0,
            "starter shipment was not six units for $30 on departure")
    replay.check("first physical shipment paid on departure")
    if showcase:
        replay.open_panel("select", DISPATCH, "open mine office")
        replay.screen("02a-mine-office", "Mine Office at the same cursor as the lift")
        replay.activate("ECONOMY", STATUS)
        if replay.floating_panel:
            require(replay.read_menu(0).startswith("MINE STATUS"), "mine office did not open the status page")
            replay.tap("right", "open accounts page", measure=True)
            require(replay.read_menu(0).startswith("ACCOUNTS") and "SOLD 6" in replay.read_menu(1)
                    and "ORE SALES $30" in replay.read_menu(2), "first sale missing from accounts page")
        else:
            replay.tap("right", "open production page", measure=True)
            require(replay.read_menu(0).startswith("PRODUCTION") and replay.read_menu(2) == "SOLD 6",
                    "first sale missing from production page")
            replay.tap("right", "open accounts page", measure=True)
            require(replay.read_menu(0).startswith("ACCOUNTS")
                    and " ".join(replay.read_menu(1).split()) in ("SALES 30", "SALES $30"),
                    "first sale missing from accounts page")
        replay.screen("02-first-sale-accounts", "Accounts after the starter sale")
        replay.close_menus()


def starter(replay):
    state = replay.enter_field()
    require(state.mine["seed"] == 0x51A7 and state.mine["cash"] == 44 and state.ui["session"] == 1,
            "wrong power-on state")
    world = replay.topology()
    require(world["shaft_bottom"] == 8 and open_rows(world) == [8]
            and world["terrain"][8][11:13] == [1, 1] and site_lit(world, 8, 8),
            "power-on mine lacks its closed east face or its lit starter workings")
    replay.case = "starter economy at offset zero"
    replay.check("power-on mine", topology=True)
    replay.screen("00-start-surface", "Power-on surface, seed 51A7")
    moved = replay.tap("right", "cursor moves one cell at surface", measure=True)
    require(moved.ui["x"] == 11, "right did not move the cursor exactly one cell")
    replay.tap("left", "cursor returns to shaft", measure=True)
    replay.inspect()
    require(replay.read_menu(0).startswith("LIFT") and replay.read_menu(3).startswith("HP "),
            "starting lift cannot be inspected")
    state = replay.previous
    replay.wait_frames(32)
    require(replay.previous == state, "simulation advanced with a site panel open")
    replay.screen("01-lift-info", "Contextual information at the surface lift")
    replay.close_menus()
    starter_sale(replay)
    return world


def shallow_shipment(replay):
    drill_slot = next(index for index, machine in enumerate(replay.previous.machines)
                      if (machine["x"], machine["y"]) == (12, 8))
    extracted = replay.advance(lambda state: state.machine(12, 8)["ore"] > 0, 2500, "east drill first ore")
    require(extracted.machine(12, 8)["tier"] == 1, "east starter-grade seam reported the wrong grade")
    replay.check("player-built east drill extracted ore", topology=True)
    loaded = replay.advance(lambda state: state.carts[0]["target"] == drill_slot
                            and state.carts[0]["load"] > 0 and state.carts[0]["x"] == 11,
                            3000, "cart loaded from east drill on new rail")
    batch = loaded.carts[0]["load"]
    require(batch == 6 and loaded.carts[0]["phase"] == 3, "east cart did not leave with six units")
    replay.check("cart loaded six from the east drill on the new rail")
    replay.screen("10-new-route-cart", "New rail carries ore from the east drill")
    transfer = replay.advance(lambda state: state.carts[0]["target"] == drill_slot
                              and state.carts[0]["load"] == 0 and state.lift["load"] == batch
                              and state.lift["y"] == 8 and state.lift["phase"] == 3,
                              1700, "east cart transfers its six units to the lift")
    replay.check("new route's batch transferred from cart to lift")
    previous_sales = transfer.mine["sold"]
    previous_revenue = transfer.mine["revenue"]
    units_ahead = transfer.mine["crane_load"] + transfer.mine["truck_load"]
    settled = replay.advance(lambda state: state.lift["load"] == 0, 1800, "east freight reaches the crane")
    require(settled.lift["y"] == 4 and settled.mine["crane_tier"] == 1 and settled.mine["crane_load"] > 0,
            "east lift batch disappeared without reaching the crane")
    replay.check("new route's batch transferred from lift to crane", queued_units_ahead=units_ahead)
    state = replay.advance(lambda state: state.mine["sold"] >= previous_sales + units_ahead + batch,
                           2500, "truck sale includes the east batch")
    require(state.mine["truck_away"] and state.mine["truck_load"] == 0
            and state.mine["revenue"] - previous_revenue == 5 * (state.mine["sold"] - previous_sales),
            "the new route's batch did not sell at the starter grade")
    replay.check("new route ore sold by truck departure", new_route_units=batch, queued_units_ahead=units_ahead)


def build_east(replay):
    replay.case = "paid expansion of the east starter gallery"
    replay.follow("y", 8)
    replay.screen("03-shaft-before", "The starter shaft ends at depth 8")
    replay.open_panel("a", CONTEXT, "show orders at the starter shaft tip")
    require(replay.read_menu(0).startswith("SHAFT TIP"), "shaft context used the wrong heading")
    replay.screen("03a-shaft-orders", "Contextual SINK order and price at the shaft tip")
    replay.close_menus()
    replay.build(10, price=8, cancel=True, image=("04-sink-confirmation", "Sink quote before cancellation"))
    replay.build(10, price=8)
    replay.screen("05-shaft-after", "Four new shaft cells at depths 9 through 12")
    replay.follow("x", 11)
    replay.screen("06-gallery-before", "East gallery before any excavation")
    replay.open_panel("a", CONTEXT, "show orders at the sealed east face")
    require(replay.read_menu(0).startswith("DIG FACE"), "east focus was not a dig face")
    replay.screen("06a-dig-face-orders", "The east rock face offers a TUNNEL order")
    replay.close_menus()
    replay.build(11, price=2, cancel=True, cancel_with_office=True)
    replay.build(11, price=2, image=("07-tunnel-confirmation", "Tunnel quote at the new east face"))
    replay.build(2, refusal=(15, "NEEDS A LAMP"), image=("08-unlit-rail-denial", "Rail denied on the unlit pad"))
    replay.follow("x", 12)
    replay.build(11, price=2)
    replay.follow("x", 11)
    replay.build(12, price=3)
    require(site_lit(replay.topology(), 12, 8), "east drill pad falls outside lamp reach")
    replay.follow("x", 12)
    replay.build(1, refusal=(10, "NEEDS ROUTE"))
    replay.follow("x", 11)
    replay.build(2, price=4)
    replay.follow("x", 12)
    replay.build(1, price=12)
    machine = replay.previous.machine(12, 8)
    require(machine and machine["kind"] == 1 and machine["connected"], "east drill not connected to the shaft")
    replay.check("paid east gallery connected with lamp, rail and drill", topology=True)
    replay.screen("09-gallery-after", "East tunnel lit and connected to the new drill")
    replay.open_panel("a", CONTEXT, "show orders on the working drill")
    require(replay.read_menu(0).startswith("DRILL") and replay.read_menu(1).startswith("HEAVY DRILL"),
            "working drill did not offer its upgrade")
    replay.screen("09a-working-drill-orders", "Working drill foregrounds its upgrade")
    replay.close_menus()
    shallow_shipment(replay)


def research_and_defence(replay):
    replay.case = "research and defence of the new route"
    replay.research(2, refusal=True)
    replay.advance(lambda state: state.mine["cash"] >= 44, 3200, "haulage funding")
    replay.research(0, bit=4, price=18, image=("11-research-approval", "Haulage research confirmation"))
    replay.check("sales funded haulage research")
    replay.advance(lambda state: state.machine(12, 8)["hp"] < 12 and state.hostiles(),
                   11000, "enemy damages the new drill")
    replay.check("enemy damaged the east drill")
    replay.screen("12-attack-new-drill", "An enemy attacks the newly built eastern drill")
    replay.open_panel("a", CONTEXT, "show orders on the damaged drill")
    require(replay.read_menu(1).startswith("REPAIR"), "damaged drill did not prioritise repair")
    replay.screen("12a-damaged-drill-orders", "Damaged drill foregrounds REPAIR")
    replay.close_menus()
    replay.follow("x", 13)
    replay.build(11, price=3)
    replay.build(4, price=16)
    def firing(state):
        turret = state.machine(13, 8)
        firing = turret["phase"] == 2 if replay.defence_model else turret["timer"] != 0
        return turret["powered"] and firing and state.hostiles()

    replay.advance(firing, 850, "powered turret fires at a live threat")
    replay.check("new turret fired on a live threat")
    replay.screen("13-turret-firing", "Powered turret fires in the expanded gallery")
    replay.advance(lambda state: state.hostiles() == 0, 1200, "turret defeats the active wave")
    replay.repair(12, 8)
    replay.check("new turret cleared the wave and drill was repaired")
    replay.screen("14-repaired-drill", "Expanded gallery after combat and repair")


def replay_same_seed(replay, world, capture=False):
    replay.case = "repeat seed through the pad"
    prior = replay.tap("start", "pause shift", measure=True)
    prior_world = replay.topology()
    require(prior.ui["mode"] == 2 and replay.read_menu(0) == "SHIFT PAUSED", "start did not pause")
    replay.tap("down")
    state = replay.tap("a", "enter seed editor", measure=True)
    require(state.ui["mode"] == 3 and not replay.read_menu(1).startswith("SEED 51A7"),
            "new shift did not offer a fresh seed")
    replay.tap("select", "copy the active seed", measure=True)
    require(replay.read_menu(1).startswith("SEED 51A7"), "pad did not copy the current seed")
    state = replay.tap("a", "review restart", measure=True)
    require(state.ui["mode"] == 4 and state.mine == prior.mine,
            f"review changed the live shift: mode {state.ui['mode']}, tick {prior.mine['tick']} to "
            f"{state.mine['tick']}, differing fields {sorted(key for key in prior.mine if prior.mine[key] != state.mine[key])}")
    if capture:
        replay.tap("b", "cancel restart review", measure=True)
        require(replay.previous.ui["mode"] == 3, "B did not return to the seed editor")
        replay.no_order_effect(prior, prior_world, "restart review cancellation")
        replay.tap("a", "return to restart review", measure=True)
        replay.screen("15-repeat-seed-review", "Repeat the same seed through the pad")
    state = replay.tap("a", "confirm restart", measure=True)
    require(state.ui["mode"] == 1 and state.mine["seed"] == 0x51A7 and state.mine["cash"] == 44
            and state.mine["revenue"] == state.mine["spent"] == state.mine["tick"] == 0
            and state.ui["session"] == prior.ui["session"] + 1 and replay.topology() == world,
            "replaying the seed did not reproduce the original geology and starting infrastructure")
    replay.check("same seed reproduced the original world", topology=True)
    timing = replay.button_times[-1]
    settled = timing["start_frame"] + timing["post_action_vsync_wait_frames"]
    replay.until_tick(1)
    require(replay.frame - settled >= 15, "replacement shift inherited the old partial simulation interval")


def choose_landing(replay, landing, side):
    replay.case = f"settle the first deeper station at {landing}"
    starter_sale(replay, showcase=False)
    if landing == 24:
        replay.advance(lambda state: state.mine["cash"] >= 70, 2200,
                       "another starter sale funds the deeper station")
    for depth in range(8, landing, 4):
        replay.follow("y", depth)
        replay.build(10, price=8 + (depth - 8) // 4)
    replay.follow("y", landing)
    replay.follow("x", side)
    require(open_rows(replay.topology()) == [8], "sinking alone opened an unexcavated gallery")
    if landing == 20:
        replay.screen("16-station-face-before", "Rock before choosing the depth-20 station")
    replay.build(11, price=2 + (landing - 8) // 8)
    state = replay.previous
    world = replay.topology()
    require(open_rows(world) == [8, landing] and world["terrain"][landing][side] == 0,
            "first tunnel did not open the chosen working")
    if not replay.packed_world:
        require(state.carts[1]["y"] == landing, "first tunnel did not retarget its cart")
    replay.check(f"paid choice opened station at depth {landing}", topology=True)
    replay.follow("y", landing + 4)
    replay.screen(f"{17 if landing == 20 else 18}-station-depth-{landing}",
                  f"Seed 51A7 developed at depth {landing}")
    return world


def bottom_camera(replay):
    replay.case = "scroll bound and dispatch at bottom"
    replay.follow("y", 63)
    require(replay.previous.ui["scroll"] == 48, "bottom viewport missing")
    replay.tap("down", "test bottom movement clamp")
    require(replay.previous.ui["y"] == 63, "cursor passed bottom bound")
    replay.screen("19-bottom-limit", "Bottom viewport and fixed HUD")
    replay.open_panel("a", CONTEXT, "open site actions at bottom")
    if replay.floating_panel:
        require(replay.previous.ui["scroll"] == 48, "opening the panel shifted the bottom field")
    else:
        require(replay.previous.ui["scroll"] > 48, "bottom panel did not retain the focused cell")
    replay.screen("20-bottom-overlay", "Context panel keeps the bottom cell visible")
    replay.close_menus()
    require(replay.previous.ui["scroll"] == 48, "closing the panel did not restore field scroll")
    replay.return_surface()
    replay.screen("21-return-to-surface", "Dispatch returns the cursor and camera to the surface")
    require(replay.offsets == set(range(49)), "held scroll missed a field camera offset")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=MINE / "build/ono-sendai-mine.gbc")
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--out", type=Path, default=MINE / "build/playtest/integration")
    args = parser.parse_args()
    require(digest(args.rom) == args.expected_sha256, "ROM SHA-256 differs from accepted replay input")
    replay = Replay(args.rom, args.rom.with_suffix(".noi"), args.out)
    failure = None
    try:
        world = starter(replay)
        build_east(replay)
        research_and_defence(replay)
        replay_same_seed(replay, world, capture=True)
        upper = choose_landing(replay, 20, 9)
        replay_same_seed(replay, world)
        lower = choose_landing(replay, 24, 11)
        require(upper["terrain"][20][9] == lower["terrain"][24][11] == 0
                and upper["terrain"][24][11] == lower["terrain"][20][9] == 1,
                "identical seeds did not produce the two distinct player-built landings")
        bottom_camera(replay)
    except AssertionError as error:
        failure = str(error)
        raise
    finally:
        replay.save(failure)
        replay.boy.stop(save=False)


if __name__ == "__main__":
    main()
