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
from fsm_graph import load_definition, trace_matches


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


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def symbols(path):
    return {name: int(address, 16) for name, address in re.findall(
        r"^DEF (\S+) 0x([A-Fa-f0-9]+)$", path.read_text(), flags=re.M
    )}


def p95(values):
    ordered = sorted(values)
    return ordered[ceil(len(ordered) * 0.95) - 1] if ordered else None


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
        self.boy = PyBoy(str(rom), window="null", log_level="ERROR")
        self.boy.set_emulation_speed(0)
        self.frame = 0
        self.held = ""
        self.last_button = ""
        self.previous = None
        self.last_tick_frame = None
        self.continuous_idle = False
        self.steps, self.checkpoints, self.captures = [], [], []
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
        self.allow_legacy_restart = False
        self.wait_start = self.labels["_vsync"]
        self.wait_end = self.labels[".remove_VBL"]
        glyph_base = self.labels["_mine_bg_tiles"]
        glyph_end = self.labels["_mine_bg_palettes"]
        self.glyph_start = (glyph_end - glyph_base) // 16 - 50
        self.glyphs = bytes(self.read("_mine_glyphs", 50)).decode("ascii")
        require(self.glyph_start >= 1 and self.glyphs.startswith(" 0123456789ABC"),
                "same-build glyph symbols did not describe the expected font")
        definition_path = MINE / "src/fsm.def"
        self.definition_sha = digest(definition_path)
        self.model = load_definition(definition_path.read_text())
        self.edge_table = {}
        for machine, source, edge in self.model.transitions():
            before = machine.states[source].value
            after = machine.states[edge.target].value
            record = (machine.value, before, machine.events[edge.event], after, edge.id)
            self.edge_table.setdefault((machine.id, before, after), []).append(record)

    def read(self, label, size):
        address = self.labels[label]
        return self.boy.memory[address:address + size]

    def snapshot(self):
        data = self.read("_mine_sim", LAYOUT_SIZE)
        ui = dict(zip(UI_FIELDS, self.read("_ui", len(UI_FIELDS))))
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
        if len(choices) > 1 and machine == "MINE_FSM_INTERACTION" and before == 1:
            name = "menu_surface" if self.last_button == "a" else "menu_close"
            choices = [record for record in choices if record[4] == name]
        if len(choices) > 1 and machine == "MINE_FSM_INTERACTION" and (before, after) == (7, 3):
            name = "menu_research_commit" if self.last_button == "a" else "menu_back_research_confirm"
            choices = [record for record in choices if record[4] == name]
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
        self.offsets.add(ui["scroll"])
        if prior is None or ui["scroll"] != prior.ui["scroll"]:
            require(self.pending_camera is None, "camera target replaced before reaching video hardware")
            self.pending_camera = {
                "case": self.case, "offset": ui["scroll"], "render_settled_frame": self.frame,
            }
        if self.pending_camera and self.boy.memory[0xFF42] == (ui["scroll"] & 31) * 8:
            self.camera_updates.append({
                **self.pending_camera, "first_settled_hardware_match_frame": self.frame,
                "settled_frame_delay": self.frame - self.pending_camera["render_settled_frame"],
            })
            self.pending_camera = None
        if prior is None:
            self.compare(MODELS[4], 0, ui["mode"], "power-on")
        if prior and ui["session"] != prior.ui["session"]:
            # Both edges complete within one frame settle. Restart is confirmed
            # by the incremented native session and fully reset inspected state.
            require(prior.ui["mode"] == 4 and ui["mode"] == 1,
                    "shift replacement bypassed restart confirmation")
            self.compare(MODELS[4], 4, 0, "confirmed seed restart (composite)")
            self.compare(MODELS[4], 0, 1, "confirmed seed restart (composite)")
            self.continuous_idle = False
            self.last_tick_frame = None
        elif prior:
            for key, model in (("mode", 4), ("interaction", 5), ("viewport", 6)):
                self.compare(MODELS[model], prior.ui[key], ui[key])
            if prior.ui["scroll"] != ui["scroll"] and prior.ui["viewport"] == ui["viewport"] == 1:
                self.compare(MODELS[6], 1, 1, edge_id="viewport_scroll_middle")
            self.compare(MODELS[8], prior.mine["tech"], mine["tech"])
            self.compare(MODELS[1], prior.mine["truck_away"], mine["truck_away"])
            self.compare(MODELS[0], prior.lift["phase"], state.lift["phase"], "lift")
            for index, (left, right) in enumerate(zip(prior.carts, state.carts)):
                self.compare(MODELS[0], left["phase"], right["phase"], f"cart {index}")
            for index, (left, right) in enumerate(zip(prior.enemies, state.enemies)):
                self.compare(MODELS[2], left["phase"], right["phase"], f"threat slot {index}")
            for left, right in zip(prior.machines, state.machines):
                if left["kind"] == right["kind"] and right["kind"] in (1, 6):
                    self.compare(MODELS[3], left["phase"], right["phase"],
                                 f'drill {right["x"]},{right["y"]}')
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
        require(44 + mine["revenue"] == mine["cash"] + mine["spent"] + mine["fuel_paid"] + mine["wages_paid"],
                f"unbalanced accounts at tick {mine['tick']}")
        oam, scanline = self.oam()
        self.peak_sprites = [max(self.peak_sprites[0], len(oam)), max(self.peak_sprites[1], scanline)]
        self.peak_machines = max(self.peak_machines, mine["machine_count"])
        self.peak_enemies = max(self.peak_enemies, state.hostiles())

    def ready(self):
        return self.wait_start <= self.boy.register_file.PC < self.wait_end

    def frame_advance(self, render=False):
        require(self.boy.tick(1, render, False), "PyBoy stopped")
        self.frame += 1
        registers = self.boy.register_file
        if self.frame >= 65 and registers.SP >= 0xC000:
            self.min_stack = min(self.min_stack, registers.SP)
        if self.ready() and self.boy.memory[self.labels["_ui"] + 8]:
            self.observe(self.snapshot())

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

    def settle(self, limit=160):
        # A settled observation is taken only once game code is back inside its
        # VBlank wait. Live WRAM reads during sim_tick can mix two states.
        for _ in range(limit):
            self.frame_advance()
            if self.ready() and self.previous:
                return self.previous
        raise AssertionError(f"game did not settle at emulator frame {self.frame}")

    def tap(self, button, label=None, measure=False):
        require(self.ready() and not self.held, f"pad tap issued amid unfinished update: {label}")
        before_image = None
        if measure:
            for _ in range(2):
                self.frame_advance(render=True)
            while not self.ready():
                self.frame_advance(render=True)
            before_image = self.pixel_hash()
        state = self.previous
        before = self.frame
        samples = []
        self.button(button, label or f"press {button.upper()}")

        def advance_sample():
            self.frame_advance(render=measure)
            if measure:
                samples.append(self.pixel_hash())

        advance_sample()
        for _ in range(160):
            advance_sample()
            if self.ready():
                break
        else:
            raise AssertionError(f"action did not settle: {label or button}")
        result = self.previous
        settled = self.frame - before
        self.button("", "release")
        advance_sample()
        if measure:
            advance_sample()
        while not self.ready():
            advance_sample()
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
            self.button_times.append({
                "case": self.case, "action": label, "button": button,
                "start_frame": before, "post_action_vsync_wait_frames": settled,
                "tick": state.mine["tick"], "scroll": state.ui["scroll"],
                "machines": state.mine["machine_count"], "hostiles": state.hostiles(),
                "first_pixel_change_frames": first_change,
                "first_complete_matching_frame": stable_after,
                "complete_frame_within_budget": None if stable_after is None else stable_after <= TAP_BUDGET,
            })
        return result

    def pixel_hash(self):
        return sha256(self.boy.screen.image.tobytes()).hexdigest()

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
        if not ui["interaction"] and ui["mode"] == 1:
            require(capture["SCY"] == (ui["scroll"] % 32) * 8 and capture["WY"] == 128 and capture["WX"] == 7,
                    f"incorrect hardware camera or HUD placement in {name}")
            hud = self.boy.memory[0x9C00 + 32 + 12:0x9C00 + 32 + 14]
            capture["hud_depth"] = int("".join(self.glyphs[tile - self.glyph_start] for tile in hud))
            require(capture["hud_depth"] == ui["y"], "fixed HUD shows the wrong cursor depth")
        self.captures.append(capture)
        return capture

    def check(self, name):
        self.checkpoints.append({"name": name, "frame": self.frame, "case": self.case, **asdict(self.previous)})
        print(f"{name}: frame {self.frame}, tick {self.previous.mine['tick']}")

    def context(self, option, expected, select=False):
        self.tap("select" if select else "a", "open context menu", measure=True)
        for _ in range(option - (4 if select else 0)):
            self.tap("down")
        result = self.tap("a", f"activate context item {option}", measure=True)
        require(result.ui["interaction"] == expected, f"context item {option} chose wrong interaction")

    def close_menus(self):
        while self.previous.ui["interaction"]:
            self.tap("b", "back", measure=True)

    def return_surface(self):
        self.context(5, 0)
        require(tuple(self.previous.ui[key] for key in ("x", "y", "scroll")) == (10, 4, 0),
                "surface order did not return the camera and cursor")

    def build(self, choice, price=None, refusal=None, cancel=False, image=None):
        self.context(1, 2)
        for _ in range(choice - 1):
            self.tap("down")
        before = self.previous.mine.copy()
        result = self.tap("a", f"review build kind {choice}", measure=True)
        if refusal:
            reason, words = refusal
            require(result.ui["interaction"] == 2 and result.ui["last_reason"] == reason and words in self.read_window(10),
                    f"unexpected construction refusal: {result.ui}, {self.read_window(10)!r}")
            require(before == result.mine, "refusal changed simulation ledger")
            self.compare(MODELS[5], 2, 2, edge_id="menu_build_unavailable")
            if image:
                self.screen(*image)
            self.close_menus()
            return
        require(result.ui["interaction"] == 6 and self.read_window(0) == "CONFIRM ORDER",
                "build confirmation missing")
        if image:
            self.screen(*image)
        if cancel:
            result = self.tap("b", "cancel construction", measure=True)
            require(result.ui["interaction"] == 2 and before == result.mine, "cancel committed construction")
            self.close_menus()
            return
        result = self.tap("a", f"commit build kind {choice}", measure=True)
        require(result.ui["interaction"] == 0 and result.mine["spent"] == before["spent"] + price,
                f"construction {choice} did not commit at its listed price")
        self.compare(MODELS[7], 0, 1, "paid placement and inspected site", edge_id="construction_commit")

    def research(self, choice, bit=None, price=None, refusal=False, image=None):
        self.context(2, 3)
        for _ in range(choice):
            self.tap("down")
        before = self.previous.mine.copy()
        result = self.tap("a", f"review research index {choice}", measure=True)
        if refusal:
            require(result.ui["interaction"] == 3 and result.ui["last_reason"] == 3 and result.mine == before,
                    "locked research bypassed its prerequisites")
            self.compare(MODELS[5], 3, 3, edge_id="menu_research_unavailable")
        else:
            require(result.ui["interaction"] == 7 and self.read_window(0) == "CONFIRM ORDER",
                    f"research {choice} was not offered with cash {before['cash']}")
            if image:
                self.screen(*image)
            result = self.tap("a", f"commit research index {choice}", measure=True)
            require(result.ui["interaction"] == 3 and result.mine["tech"] == before["tech"] | bit
                    and result.mine["spent"] == before["spent"] + price, f"research {choice} did not commit")
        self.close_menus()

    def repair(self, x, y):
        self.follow("x", x)
        self.follow("y", y)
        self.context(3, 8)
        before = self.previous.machine(x, y)
        require(0 <= before["hp"] < before["max_hp"], "repair fixture was undamaged")
        result = self.tap("a", "confirm repair", measure=True)
        restored = result.machine(x, y)
        require(restored["hp"] == restored["max_hp"] and restored["ore"] == before["ore"],
                "repair lost cargo or failed to restore condition")
        return restored

    def save(self, failure):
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
            "checkpoints": self.checkpoints,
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
        (self.out / "native-replay.json").write_text(json.dumps(results, indent=2) + "\n")
        lines = [" ".join(map(str, record)) for record in self.state_edges]
        if lines:
            report = "\n".join(lines) + "\n"
            trace_matches(self.model, report)
            (self.out / "observed-model.trace").write_text(report)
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


def shipment(replay):
    milestones = (
        ("drill buffer", lambda state: state.machine(7, 8)["ore"] > 0),
        ("journey in loaded cart", lambda state: state.carts[0]["load"] == 6 and state.carts[0]["x"] != 10),
        ("ascending loaded lift", lambda state: state.lift["load"] == 6 and state.lift["y"] > 4),
        ("crane transfer", lambda state: state.mine["crane_load"] > 0),
        ("docked truck load", lambda state: state.mine["truck_load"] == 6 and state.mine["truck_away"] == 0),
    )
    for name, condition in milestones:
        state = replay.advance(condition, 2500, name)
        require(state.mine["sold"] == state.mine["revenue"] == 0, f"credited cash before {name}")
        replay.check(name)
        if name == "journey in loaded cart":
            replay.screen("02-loaded-gallery", "Loaded cart in the first gallery")
        if name == "crane transfer":
            replay.screen("03-crane-transfer", "Ore visible at the headframe crane")
        if name == "docked truck load":
            replay.screen("04-loaded-truck", "Six units in the docked surface truck")
    state = replay.advance(lambda state: state.mine["sold"] > 0, 1000, "first sale")
    require(state.mine["tick"] == 109 and state.mine["sold"] == 6 and state.mine["revenue"] == 30
            and state.mine["cash"] == 62 and state.mine["fuel_paid"] == 8 and state.mine["wages_paid"] == 4
            and state.mine["truck_away"] == 1 and state.mine["truck_load"] == 0, "incorrect starter shipment")
    replay.check("first physical shipment paid on departure")
    replay.context(4, 5, select=True)
    require(replay.read_window(0) == "MINE STATUS" and replay.read_window(3) == "ORE SOLD 6"
            and replay.read_window(4) == "SALES 30" and replay.read_window(5) == "WAGES PAID 4"
            and replay.read_window(7) == "COAL SPEND 8", "payout or operating costs missing from status")
    replay.screen("05-sale-ledger", "Mine status records the sale and operating costs")
    replay.close_menus()


def starter(replay):
    state = replay.settle()
    require(state.mine["seed"] == 0x51A7 and state.mine["cash"] == 44 and state.ui["session"] == 1,
            "wrong power-on state")
    replay.case = "starter economy at offset zero"
    replay.check("power-on mine")
    replay.screen("00-start-surface", "Power-on surface, seed 51A7")
    moved = replay.tap("right", "cursor moves one cell at surface", measure=True)
    require(moved.ui["x"] == 11, "right did not move the cursor exactly one cell")
    replay.tap("left", "cursor returns to shaft", measure=True)
    replay.context(0, 4)
    require(replay.read_window(0) == "SITE INSPECTION" and replay.read_window(3) == "LIFT",
            "starting shaft cannot be inspected")
    replay.screen("01-inspect-shaft", "Pad-only shaft inspection")
    replay.close_menus()
    replay.build(2, refusal=(4, "SHAFT RESERVED"))
    replay.follow("x", 11)
    replay.follow("y", 8)
    replay.build(2, cancel=True)
    shipment(replay)
    replay.case = "bottom viewport under maximum threats"
    replay.follow("y", 63)
    require(replay.previous.ui["scroll"] == 48, "bottom viewport missing")
    replay.tap("down", "test bottom movement clamp")
    require(replay.previous.ui["y"] == 63, "cursor passed bottom bound")
    replay.screen("06-bottom-limit", "Bottom viewport and fixed HUD")
    replay.advance(lambda state: any(enemy["kind"] and enemy["y"] >= 48 for enemy in state.enemies),
                   4000, "first visible threat at bottom")
    replay.screen("07-first-deep-threat", "First threat enters the deepest shaft")
    replay.advance(lambda state: state.hostiles() == ENEMY_COUNT, 11000, "three live threat slots")
    replay.check("all three threat slots live")
    replay.screen("08-three-hostile-state", "HUD reports three live threats at offset 48")
    if not replay.allow_legacy_restart:
        before = replay.previous.ui["x"]
        moved = replay.tap("right", "cursor moves with three threat slots at offset 48", measure=True)
        require(moved.ui["x"] == before + 1 and moved.ui["scroll"] == 48 and moved.hostiles() == 3,
                "stressed cursor response did not preserve the viewport and threat workload")
    replay.return_surface()
    replay.screen("09-return-surface", "Pad menu returns offset 48 to 0")
    require(replay.offsets == set(range(49)), "held scroll missed native camera offsets")


def seed_two(replay):
    prior = replay.previous
    replay.case = "pad-controlled shift replacement"
    state = replay.tap("start", "pause shift", measure=True)
    require(state.ui["mode"] == 2 and replay.read_window(0) == "SHIFT PAUSED", "start did not pause")
    replay.tap("down")
    state = replay.tap("a", "enter seed editor", measure=True)
    require(state.ui["mode"] == 3, "seed editor did not open")
    for digit, letters in enumerate(("ddddd", "d", "uuuuuu", "ddddd")):
        if digit:
            replay.tap("right")
        for letter in letters:
            replay.tap("down" if letter == "d" else "up")
    require(replay.read_window(1) == "SEED 0002", "pad seed edit yielded the wrong value")
    state = replay.tap("a", "review restart", measure=True)
    require(state.ui["mode"] == 4 and state.mine["seed"] == prior.mine["seed"], "preview changed live seed")
    replay.tap("b", "cancel restart review", measure=True)
    require(replay.previous.ui["mode"] == 3 and replay.previous.mine["tick"] == state.mine["tick"],
            "restart cancellation did not preserve existing shift")
    replay.tap("a", "return to restart review", measure=True)
    replay.screen("10-seed-review", "Seed 0002 entered and reviewed with the pad")
    state = replay.tap("a", "confirm restart", measure=True)
    require(state.ui["mode"] == 1 and state.mine["seed"] == 2
            and state.mine["cash"] + state.mine["fuel_paid"] == 44 and state.mine["revenue"] == 0
            and state.mine["spent"] == 0 and state.ui["session"] == 2, "confirmed seed did not reset the mine")
    replay.check("new seeded shift")
    if not replay.allow_legacy_restart:
        require(state.mine["tick"] == 0, "first simulation tick ran during the seed replacement frame")
        timing = replay.button_times[-1]
        settled = timing["start_frame"] + timing["post_action_vsync_wait_frames"]
        replay.until_tick(1)
        require(replay.frame - settled >= 15, "replacement shift inherited the old partial simulation interval")
        replay.check("first update after full fresh-shift interval")


def deep_sale(replay, frames=5700):
    old = replay.previous.mine
    state = replay.advance(lambda s: s.mine["revenue"] - old["revenue"] >
                           5 * (s.mine["sold"] - old["sold"]), frames, "grade-three sale")
    require(state.mine["truck_away"] == 1 and state.mine["truck_load"] == 0 and
            (state.mine["revenue"] - old["revenue"]) - 5 * (state.mine["sold"] - old["sold"]) == 42,
            "deep sale did not record six grade-three units")


def deep_replay(replay):
    replay.case = "deep freight and failure recovery"
    replay.follow("x", 12)
    replay.follow("y", 56)
    replay.context(0, 4)
    require(replay.read_window(4) == "ORE GRADE 3", "expected grade-three seam at (12,56)")
    replay.close_menus()
    replay.build(6, refusal=(3, "NEEDS EXTRACTION"), image=("11-research-lock", "Locked drill order leaves the site unchanged"))
    replay.research(3, refusal=True)
    replay.until_tick(109)
    replay.research(1, bit=1, price=24)
    replay.check("first sale funded extraction research")
    replay.build(6, refusal=(10, "NEEDS ROUTE"))
    replay.follow("x", 11)
    replay.advance(lambda state: state.mine["cash"] >= 52, 1800, "sale funds rail and drill")
    replay.build(2, price=4)
    replay.context(0, 4)
    require(replay.read_window(3) == "RAIL", "committed rail missing at deep site")
    replay.close_menus()
    replay.follow("x", 12)
    replay.build(6, price=24, image=("12-heavy-drill-confirm", "Pad confirmation for the heavy drill"))
    depth = replay.previous.machine(12, 56)
    require(depth["kind"] == 6 and depth["tier"] == 3 and depth["connected"], "heavy drill missing from deep route")
    replay.check("advanced drill installed on a connected grade-three seam")
    replay.advance(lambda state: state.machine(12, 56)["hp"] < 18, 5000, "wave damages deep drill")
    require(replay.previous.hostiles(), "damage seen without a live threat")
    replay.check("first wave damaged advanced drill")
    replay.screen("13-attack-heavy-drill", "Threat attacks the deep heavy drill")
    replay.repair(12, 56)
    replay.advance(lambda state: (state.machine(12, 56)["hp"] == 0 and state.machine(12, 56)["phase"] == 4),
                   4500, "deep drill disabled")
    require(replay.previous.machine(12, 56)["ore"] + replay.previous.carts[3]["load"] + replay.previous.lift["load"],
            "disabled deep drill has no remaining cargo")
    replay.check("deep drill disabled with ore in route")
    replay.screen("14-disabled-drill", "Disabled drill and live cargo remain in the route")
    replay.repair(12, 56)
    deep_sale(replay)
    replay.check("repaired route delivered grade-three ore")

    replay.case = "deep defence and freight at bottom"
    replay.follow("y", 63)
    replay.follow("y", 56)
    replay.follow("x", 9)
    replay.advance(lambda state: state.mine["wave"] >= 3 and state.hostiles() >= 2 and state.mine["cash"] >= 94,
                   5800, "third wave with defence funding")
    replay.research(3, bit=2, price=32)
    replay.build(4, price=16)
    replay.build(7, price=22)
    state = replay.previous
    require(state.machine(9, 56)["kind"] == 7 and state.hostiles() >= 2, "arc was absent or built after wave")
    replay.check("arc installed against a live wave")
    replay.screen("15-arc-and-wave", "Arc emplacement faces the active deep wave")
    protected_hp = state.machine(12, 56)["hp"]
    if not replay.allow_legacy_restart:
        replay.advance(lambda sample: sample.machine(9, 56)["powered"] and sample.machine(9, 56)["timer"],
                       600, "powered arc firing")
        replay.check("powered arc fired during the live wave")
        replay.screen("15b-powered-arc", "Powered arc fires at the deep invasion")
    replay.advance(lambda sample: sample.hostiles() == 0, 1000, "arc clears the wave")
    require(replay.previous.machine(12, 56)["hp"] == protected_hp and protected_hp,
            "defended drill lost further condition")
    replay.check("arc cleared the wave and protected the advanced drill")
    replay.screen("16-defended-deep-route", "Defended route after the wave clears")
    replay.repair(12, 56)
    deep_sale(replay)
    replay.check("defended deep route completed another grade-three sale")

    replay.case = "second research route"
    replay.advance(lambda state: state.mine["cash"] >= 76, 6000, "haulage and armour cash")
    replay.research(0, bit=4, price=18)
    replay.research(2, bit=8, price=34, image=("17-armour-research", "Haulage enables the armour research order"))
    require(replay.previous.mine["tech"] == 15, "research tree did not reach all four nodes")
    replay.check("both branches completed")
    replay.return_surface()
    replay.advance(lambda state: state.mine["cash"] >= 50, 5500, "armoured lift cash")
    replay.build(9, price=26)
    require(replay.previous.lift["max_hp"] == 32, "armoured lift capacity unchanged")
    replay.check("armoured lift installed")
    replay.screen("18-armoured-lift", "Armoured lift installed at the surface")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=MINE / "build/ono-sendai-mine.gbc")
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--allow-legacy-restart", action="store_true",
                        help="reproduce the baseline before the shift-clock fix")
    parser.add_argument("--out", type=Path, default=MINE.parent / "acceptance/mine-v1/integration")
    args = parser.parse_args()
    require(digest(args.rom) == args.expected_sha256, "ROM SHA-256 differs from accepted replay input")
    replay = Replay(args.rom, args.rom.with_suffix(".noi"), args.out)
    replay.allow_legacy_restart = args.allow_legacy_restart
    failure = None
    try:
        starter(replay)
        seed_two(replay)
        deep_replay(replay)
    except AssertionError as error:
        failure = str(error)
        raise
    finally:
        replay.save(failure)
        replay.boy.stop(save=False)


if __name__ == "__main__":
    main()
