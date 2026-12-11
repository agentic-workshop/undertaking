#!/usr/bin/env python3
"""Measure the exact mine cartridge under a paid, pad-built stress workload."""

import argparse
from collections import Counter
from dataclasses import asdict
from importlib.metadata import version
from io import BytesIO
import json
from pathlib import Path

from PIL import ImageChops

from native import (BUILD_ACTIONS, CONTEXT, FIELD, MINE, PANEL_PHASE_BOUNDS,
                    PANEL_REVEAL_BUDGET, Replay, cursor_visible, digest, p95, require,
                    open_rows, ore_stock, rom_location)

FIXED_BANK_END = 0xD000
MAX_OBJECTS = 40
MAX_OBJECTS_PER_SCANLINE = 10
TICK_BUDGET = 24
INPUT_BUDGET = 6
INPUT_PHASES = 24
SURFACE_Y = 4
SHAFT_X = 10
BOTTOM_Y = 56
BOTTOM_SCROLL = 48
CASH_RESERVE = 24
FUNDING_TICK_LIMIT = 6000
STRESS_SEED = 2
DRILL, RAIL, BOILER, TURRET = 1, 2, 3, 4
HEAVY_DRILL, ARMOURED_LIFT = 6, 9
SINK, TUNNEL, LAMP = 10, 11, 12
POWERED_DEFENCE = (4, 7)
LIFT_POWER = 1


def profile(values):
    return {
        "samples": len(values),
        "p95_lcd_frames": p95(values),
        "max_lcd_frames": max(values, default=None),
        "histogram": dict(sorted(Counter(values).items())),
    }


def powered_defence(state):
    return [machine for machine in state.machines
            if machine["kind"] in POWERED_DEFENCE and machine["hp"] and machine["powered"]]


def active_cargo(state):
    return bool(state.mine["powered"] & LIFT_POWER and state.lift["hp"]
                and state.lift["load"] and state.lift["phase"] == 3)


def full_workload(state):
    return (
        state.ui["scroll"] == BOTTOM_SCROLL and state.mine["machine_count"] == 24
        and state.hostiles() == 3 and any(unit["y"] == BOTTOM_Y for unit in powered_defence(state))
        and active_cargo(state) and any(cart["load"] for cart in state.carts)
    )


class Stress(Replay):
    def __init__(self, rom, out):
        super().__init__(rom, rom.with_suffix(".noi"), out)
        self.economy = []
        self.raw_intervals = {}
        self.raw_frames = {}
        self.input_cases = {}
        self.stack_floor = self.labels[".STACK"]
        self.stack_samples = 0
        self.stack_call_floor = self.stack_floor
        self.stack_call_samples = 0
        self.vram_modes = Counter()
        self.direct_panel_map_writes = 0
        self.vram_mode3_frames = []
        self.invalid_map_targets = []
        self.pattern_modes = Counter()
        self.pattern_mode3_frames = []
        self.invalid_pattern_targets = []
        self.stack_probe_active = False
        self.workload_checkpoint = None
        self.gameplay_trace = None
        self.speed_register = None
        self.breakpoints = []

    def tap(self, button, label=None, measure=False, on_settle=None):
        # Keep pad scheduling independent of the functional replay's video probes.
        require(self.ready() and not self.held, "pad event queued before the previous action settled")
        self.button(button, label or f"press {button.upper()}")
        result = self.settle()
        if on_settle:
            on_settle()
        self.button("", "release")
        self.settle()
        self.settle_panel(self.frame_advance)
        return result

    def frame_advance(self, render=False):
        super().frame_advance(render)
        if self.stack_probe_active:
            self.sample_stack()

    def sample_stack(self):
        sp = self.boy.register_file.SP
        self.stack_floor = min(self.stack_floor, sp)
        self.stack_samples += 1

    def register_breakpoints(self):
        # Locate the GBDK VRAM map write at the LD (BC),A following its STAT poll.
        # Map uploads use this same instruction for BG tiles, window tiles and
        # both CGB attribute planes. Startup tile/palette transfers run LCD-off.
        start = self.labels[".set_xy_tt"]
        routine = self.rom_span(".set_xy_tt", 68)
        pattern = bytes.fromhex("f0 41 e6 02 20 fa 7b 02 23")
        require(routine.count(pattern) == 1, "unexpected GBDK map write sequence")
        self.vram_write_pc = start + routine.index(pattern) + 7
        self.hook(self.vram_write_pc, self.observe_vram_write)
        self.panel_write_pc = None
        if "_paint_panel_bytes" in self.labels:
            start = self.labels["_paint_panel_bytes"]
            routine = self.rom_span("_paint_panel_bytes", 32)
            pattern = bytes.fromhex("f0 41 cb 4f 20 fa 2a 12")
            require(routine.count(pattern) == 1, "unexpected panel map write sequence")
            self.panel_write_pc = start + routine.index(pattern) + 7
            self.hook(self.panel_write_pc, self.observe_panel_write)

        if self.floating_panel:
            start = self.labels["_set_bkg_1bpp_data"]
            routine = self.rom_span("_set_bkg_1bpp_data", 96)
            pattern = bytes.fromhex("f0 41 e6 02 20 fa 71 2c 70 23")
            require(routine.count(pattern) == 1, "unexpected GBDK 1bpp tile write sequence")
            first = start + routine.index(pattern) + 6
            self.pattern_write_pcs = (first, first + 2)
            for address in self.pattern_write_pcs:
                self.hook(address, self.observe_pattern_write)
            if self.framed_hud:
                routine = self.rom_span("_set_bkg_data", 68)
                pattern = bytes.fromhex("f0 41 e6 02 20 fa 2a 12 13")
                require(routine.count(pattern) == 1, "unexpected GBDK 2bpp tile write sequence")
                address = self.labels["_set_bkg_data"] + routine.index(pattern) + 7
                self.pattern_write_pcs += (address,)
                self.hook(address, self.observe_color_pattern_write)

        prefixes = ("_sim_", "_world_", "_ui_", "_hal_", "_mine_fsm_")
        names = ("_render_frame", "_set_bkg_tiles", "_set_win_tiles", "_memcmp")
        addresses = {address for name, address in self.labels.items()
                     if (name.startswith(prefixes) or name in names) and (address & 0xFFFF) < 0x8000}
        for address in sorted(addresses):
            self.hook(address, self.observe_call_stack)

    def hook(self, address, callback):
        bank, pc = rom_location(address)
        self.boy.hook_register(bank, pc, callback, None)
        self.breakpoints.append((bank, pc))

    def deregister_breakpoints(self):
        while self.breakpoints:
            bank, pc = self.breakpoints.pop()
            self.boy.hook_deregister(bank, pc)

    def observe_call_stack(self, _):
        if self.stack_probe_active:
            self.stack_call_floor = min(self.stack_call_floor, self.boy.register_file.SP)
            self.stack_call_samples += 1

    def observe_vram_write(self, _):
        registers = self.boy.register_file
        self.sample_map_write((registers.B << 8) | registers.C)

    def observe_panel_write(self, _):
        registers = self.boy.register_file
        self.direct_panel_map_writes += int(self.stack_probe_active)
        self.sample_map_write((registers.D << 8) | registers.E)

    def sample_map_write(self, target):
        if not self.stack_probe_active:
            return
        if not 0x9800 <= target < 0xA000 or not self.boy.memory[0xFF40] & 0x80:
            self.invalid_map_targets.append([self.frame + 1, hex(target)])
        mode = self.boy.memory[0xFF41] & 3
        self.vram_modes[mode] += 1
        self.observe_call_stack(None)
        if mode == 3:
            self.vram_mode3_frames.append(self.frame + 1)

    def observe_pattern_write(self, _):
        self.sample_pattern_write(self.boy.register_file.HL)

    def observe_color_pattern_write(self, _):
        registers = self.boy.register_file
        self.sample_pattern_write((registers.D << 8) | registers.E)

    def sample_pattern_write(self, target):
        if not self.stack_probe_active:
            return
        if not 0x8000 <= target < 0x9800 or not self.boy.memory[0xFF40] & 0x80:
            self.invalid_pattern_targets.append([self.frame + 1, hex(target)])
        mode = self.boy.memory[0xFF41] & 3
        self.pattern_modes[mode] += 1
        self.observe_call_stack(None)
        if mode == 3:
            self.pattern_mode3_frames.append(self.frame + 1)

    def oam_counts(self):
        memory = self.boy.memory[0xFE00:0xFEA0]
        by_line = Counter()
        for oam_y in memory[::4]:
            # Mode 2 selects OBJ slots by Y, including off-screen X.
            by_line.update(range(max(0, oam_y - 16), min(144, oam_y - 8)))
        sprites = sum(8 < y < 160 for y in memory[::4])
        return sprites, max(by_line.values(), default=0)

    def capture(self, file):
        self.frame_advance(render=True)
        while not self.ready():
            self.frame_advance(render=True)
        image = self.boy.screen.image.convert("RGB")
        require(image.size == (160, 144) and len(image.getcolors(256) or []) > 3, "invalid native LCD sample")
        require(self.boy.memory[0xFF42] == (self.previous.ui["scroll"] % 32) * 8
                and self.boy.memory[0xFF4A] == 128 and self.boy.memory[0xFF4B] == 7,
                "native field capture did not present the settled camera and HUD")
        path = self.out / file
        image.save(path)
        capture = {"file": file, "sha256": digest(path), "frame": self.frame, **self.readings()}
        if self.floating_panel:
            capture["hud_text"] = self.verify_hud()
        return capture

    def readings(self):
        state = self.previous
        count, scanline = self.oam_counts()
        offset = state.ui["scroll"]
        return {
            "tick": state.mine["tick"], "offset": offset,
            "scroll_y_register": self.boy.memory[0xFF42],
            "machine_count": state.mine["machine_count"],
            "hostile_hp": [enemy["hp"] for enemy in state.enemies],
            "visible_hostiles": sum(bool(enemy["hp"]) and offset <= enemy["y"] < offset + 16
                                    for enemy in state.enemies),
            "powered_defence": [[unit["x"], unit["y"], unit["timer"]] for unit in powered_defence(state)],
            "cart_loads": [cart["load"] for cart in state.carts],
            "cart_phases": [cart["phase"] for cart in state.carts],
            "lift_y": state.lift["y"], "lift_phase": state.lift["phase"], "lift_load": state.lift["load"],
            "crane_load": state.mine["crane_load"], "truck_load": state.mine["truck_load"],
            "truck_away": state.mine["truck_away"], "cash": state.mine["cash"],
            "full_workload": full_workload(state),
            "sprites": count, "max_scanline_sprites": scanline,
            "stack_pointer_at_sample": hex(self.boy.register_file.SP),
        }

    def cadence(self, name, ticks):
        start = self.previous.mine["tick"]
        previous_tick = start
        last = None
        intervals = self.raw_intervals[name] = []
        frames = self.raw_frames[name] = []
        while self.previous.mine["tick"] < start + ticks:
            self.frame_advance()
            count, scanline = self.oam_counts()
            frames.append([self.frame, count, scanline, self.boy.register_file.SP])
            if self.ready() and self.previous.mine["tick"] != previous_tick:
                current = {"frame": self.frame, **self.readings()}
                require(current["tick"] == previous_tick + 1, "lost settled tick")
                previous_tick = current["tick"]
                if last is not None:
                    current["start_frame"] = last["frame"]
                    current["start_workload_full"] = last["full_workload"]
                    current["elapsed_frames"] = current["frame"] - last["frame"]
                    intervals.append(current)
                last = current

    def branch_input(self, name, require_full=False):
        # PyBoy patches instructions to install execution hooks. Finish each
        # save-state sweep before patching the currently executing ROM banks.
        require(not self.breakpoints, "save-state input sweep requires unpatched ROM banks")
        require(self.ready() and not self.held, "input trial needs a settled pad-free checkpoint")
        checkpoint = BytesIO()
        self.boy.save_state(checkpoint)
        frame = self.frame
        state = self.previous
        x, y, scroll = (state.ui[key] for key in ("x", "y", "scroll"))
        samples = self.input_cases[name] = []
        for phase in range(1, INPUT_PHASES + 1):
            checkpoint.seek(0)
            self.boy.load_state(checkpoint)
            self.frame, self.previous = frame, state
            self.last_tick_frame, self.continuous_idle = None, False
            for _ in range(phase):
                self.frame_advance(render=True)
            before = self.previous
            require(not require_full or full_workload(before), "stress ended before input was injected")
            image = self.boy.screen.image.convert("RGB")
            require(cursor_visible(image, x, y, scroll), "old cursor did not present before input")
            require(not cursor_visible(image, x + 1, y, scroll), "target cursor marker already present")
            press = self.frame
            start_pc = self.boy.register_file.PC
            self.boy.button_press("right")
            visible_at = None
            pixel_samples = []
            for _ in range(16):
                self.frame_advance(render=True)
                image = self.boy.screen.image.convert("RGB")
                old_visible = cursor_visible(image, x, y, scroll)
                new_visible = cursor_visible(image, x + 1, y, scroll)
                pixel_samples.append([self.frame, old_visible, new_visible, bool(self.ready())])
                if new_visible and not old_visible:
                    visible_at = self.frame
                    break
            self.boy.button_release("right")
            self.settle()
            require(self.previous.ui["x"] == x + 1,
                    f"phase {phase} pad press selected {self.previous.ui['x']} instead of {x + 1}")
            samples.append({
                "checkpoint_frame": frame, "frames_from_checkpoint": phase,
                "press_frame": press, "press_pc": f"{start_pc:04x}",
                "visible_frame": visible_at,
                "elapsed_frames": visible_at - press if visible_at else None,
                "old_x": x, "new_x": x + 1, "y": y, "offset": scroll,
                "press_tick": before.mine["tick"], "full_workload": full_workload(before),
                "pixel_samples": pixel_samples,
            })
        checkpoint.seek(0)
        self.boy.load_state(checkpoint)
        self.frame, self.previous = frame, state
        self.last_tick_frame, self.continuous_idle = None, False

    def panel_under_load(self):
        for _ in range(2):
            self.frame_advance(render=True)
        require(self.ready() and full_workload(self.previous), "panel trial missed the full freight workload")
        before, world = self.previous, self.topology()
        baseline = self.boy.screen.image.convert("RGB")
        start = self.frame
        first_visible = None
        samples = []
        self.button("a", "open site panel during full freight workload")
        for _ in range(PANEL_REVEAL_BUDGET):
            self.frame_advance(render=True)
            current = self.boy.screen.image.convert("RGB")
            difference = ImageChops.difference(baseline, current).getbbox()
            samples.append((self.panel_phase(), difference))
            if difference and first_visible is None:
                first_visible = self.frame - start
            if self.ready() and self.previous.ui["interaction"] == CONTEXT and self.held:
                self.button("", "release panel open")
            if self.ready() and self.panel_phase() == 4 and difference == PANEL_PHASE_BOUNDS[-1]:
                break
        else:
            raise AssertionError(f"full-workload panel did not settle within reveal budget: {samples}")
        require(first_visible is not None and first_visible <= INPUT_BUDGET,
                "full-workload panel did not respond within input budget")
        require(all(bounds == PANEL_PHASE_BOUNDS[phase] for phase, bounds in samples[first_visible - 1:]),
                f"full-workload reveal damaged pixels outside its staged bounds: {samples}")
        self.no_order_effect(before, world, "opening panel with freight and threats active")
        visible_frame = self.frame
        opened_path = self.out / "bottom-full-workload-panel.png"
        current.save(opened_path)
        cancel_frame = self.frame
        self.button("b", "cancel site panel under load")
        for _ in range(INPUT_BUDGET):
            self.frame_advance(render=True)
            restored = self.boy.screen.image.convert("RGB")
            if self.ready() and self.previous.ui["interaction"] == FIELD:
                if self.held:
                    self.button("", "release B")
                if ImageChops.difference(baseline, restored).getbbox() is None:
                    break
        else:
            raise AssertionError("B did not restore loaded freight pixels within the input budget")
        self.no_order_effect(before, world, "cancelling panel with freight and threats active")
        restored_path = self.out / "bottom-full-workload-restored.png"
        restored.save(restored_path)
        return {
            "first_visible_lcd_frames": first_visible, "first_complete_lcd_frames": visible_frame - start,
            "field_restored_lcd_frames": self.frame - cancel_frame,
            "tick": before.mine["tick"], "camera": before.ui["scroll"], "outside_pixels_preserved": True,
            "field_pixels_restored": True, "ledger_and_cargo_preserved": True,
            "lcd_phase_samples": samples,
            "captures": [{"file": path.name, "sha256": digest(path)}
                         for path in (opened_path, restored_path)],
        }

    def move(self, x, y):
        if y == SURFACE_Y and self.previous.ui["scroll"]:
            self.return_surface()
        self.follow("x", x)
        self.follow("y", y)

    def follow(self, axis, coordinate):
        initial = self.previous.ui[axis]
        if initial == coordinate:
            return
        negative, positive = ("left", "right") if axis == "x" else ("up", "down")
        button = positive if initial < coordinate else negative
        self.button(button, f"hold {button.upper()} to {axis.upper()} {coordinate}")
        # Each held repeat must pass the native renderer before the next poll.
        limit = 32 * abs(coordinate - initial) + 32
        self.advance(lambda state: state.ui[axis] == coordinate, limit, f"{axis}={coordinate}")
        self.button("", "release at destination")
        self.settle()
        require(self.previous.ui[axis] == coordinate, "held movement passed its destination")

    def record_budget(self, action, **detail):
        self.economy.append({"action": action, **detail, "frame": self.frame, **self.previous.mine})

    def order(self, x, y, kind, price):
        self.move(x, y)
        while not self.can_order(price):
            self.fund(price)
            self.move(x, y)
        self.build(kind, price=price)
        self.record_budget("build", x=x, y=y, kind=kind, price=price)

    def purchase(self, index, bit, price):
        self.fund(price)
        self.research(index, bit=bit, price=price)
        self.record_budget("research", research_index=index, price=price)

    def can_order(self, cost):
        ledger = self.previous.mine
        return ledger["cash"] >= cost + CASH_RESERVE and not ledger["debt"]

    def fund(self, cost):
        while not self.can_order(cost):
            state = self.previous
            require(state.mine["tick"] < FUNDING_TICK_LIMIT,
                    f"funding timed out for {cost} at {self.readings()}")
            if not self.restore_drill():
                self.until_tick(state.mine["tick"] + 6)

    def restore_drill(self):
        if self.previous.mine["cash"] < 12:
            return False
        for x, y in ((12, BOTTOM_Y), (15, 40), (8, 24), (12, 8), (7, 8)):
            machine = self.previous.machine(x, y)
            if not machine or machine["hp"] > 3:
                continue
            topology = self.topology()
            if ore_stock(topology, x, y):
                self.repair(x, y)
                self.record_budget("repair", x=x, y=y)
                return True
        return False

    def descend(self, target):
        bottom = self.topology()["shaft_bottom"]
        while bottom < target:
            self.order(SHAFT_X, bottom, SINK, 8 + (bottom - 8) // 4)
            require(self.topology()["shaft_bottom"] == bottom + 4, f"shaft stopped at depth {bottom}")
            bottom += 4

    def open_gallery(self, y, last, lamp):
        direction = -1 if last < SHAFT_X else 1
        surcharge = (y - 8) // 8
        for x in range(SHAFT_X + direction, last + direction, direction):
            distance = abs(x - SHAFT_X)
            self.order(x, y, TUNNEL, 2 + surcharge + (distance - 1) // 2)
        self.order(lamp, y, LAMP, 3 + surcharge)

    def open_freight_line(self, y, drill_x, lamp_x, heavy=False):
        self.open_gallery(y, drill_x, lamp_x)
        direction = -1 if drill_x < SHAFT_X else 1
        surcharge = (y - 8) // 8
        for x in range(SHAFT_X + direction, drill_x, direction):
            self.order(x, y, RAIL, 4 + surcharge)
        self.order(drill_x, y, HEAVY_DRILL if heavy else DRILL, (24 if heavy else 12) + surcharge)
        machine = self.previous.machine(drill_x, y)
        require(machine and machine["hp"] and machine["connected"],
                f"freight line at ({drill_x},{y}) is not operational")


def choose_seed(replay, seed=STRESS_SEED):
    value = f"{seed:04X}"
    replay.tap("start", f"pause to select seed {value}")
    replay.tap("down")
    replay.tap("a", "open seed editor")
    draft = replay.read_menu(1).removeprefix("SEED ").split()[0]
    require(len(draft) == 4 and all(digit in "0123456789ABCDEF" for digit in draft),
            f"could not read four-digit seed draft: {draft!r}")
    for index, (before, after) in enumerate(zip(draft, value)):
        if index:
            replay.tap("right")
        delta = (int(after, 16) - int(before, 16)) % 16
        button, count = ("up", delta) if delta <= 8 else ("down", 16 - delta)
        for _ in range(count):
            replay.tap(button)
    replay.tap("a", "review shift replacement")
    prior_session = replay.previous.ui["session"]
    state = replay.tap("a", f"confirm shift seed {value}")
    require(state.mine["seed"] == seed and state.mine["spent"] == state.mine["tick"] == 0
            and state.ui["session"] == prior_session + 1,
            f"pad restart did not produce a fresh seed {value} shift")


def paid_setup(replay):
    choose_seed(replay)
    replay.advance(lambda state: state.mine["sold"] > 0, 3600, "first paid consignment")
    replay.record_budget("first paid consignment")
    replay.open_freight_line(8, 12, 12)
    replay.descend(24)
    replay.open_freight_line(24, 8, 8)
    replay.purchase(1, bit=1, price=24)
    replay.order(7, SURFACE_Y, BOILER, 22)
    replay.descend(40)
    replay.open_freight_line(40, 15, 13, heavy=True)
    replay.purchase(0, bit=4, price=18)
    replay.purchase(2, bit=8, price=28 if replay.packed_world else 34)
    replay.order(SHAFT_X, SURFACE_Y, ARMOURED_LIFT, 22 if replay.packed_world else 26)
    replay.descend(BOTTOM_Y)
    replay.open_freight_line(BOTTOM_Y, 12, 12, heavy=True)
    replay.open_gallery(BOTTOM_Y, 9, 9)
    # Surface turrets exercise OAM pressure independently of the bottom freight workload.
    for x in (0, 1, 2, 3, 4, 5, 6, 9, 12, 13):
        replay.order(x, SURFACE_Y, TURRET, 16)
    for x in (14, 15, 17, 18, 19):
        replay.order(x, SURFACE_Y, BOILER, 22)
    replay.order(9, BOTTOM_Y, TURRET, 22)
    replay.follow("y", 63)
    replay.follow("y", BOTTOM_Y)
    state = replay.previous
    require(state.mine["machine_count"] == 24 and state.ui["scroll"] == BOTTOM_SCROLL,
            "paid build missed machinery or camera cap")


def await_full_workload(replay):
    description = "24 machines, 3 hostiles, powered deep defence, loaded cart and returning lift"
    for _ in range(3500):
        if full_workload(replay.previous):
            return
        replay.frame_advance()
    if full_workload(replay.previous):
        return

    # The first wave may disable the deep turret before the lift takes cargo.
    # Restore it once through a funded pad order and repeat the same observation.
    state = replay.settle()
    turret = state.machine(9, BOTTOM_Y)
    require(turret and turret["kind"] == TURRET and turret["hp"] < turret["max_hp"],
            "full workload missed before the deep turret lost condition")
    price = 2 + (turret["max_hp"] - turret["hp"]) // 2
    require(state.mine["cash"] >= price and not state.mine["debt"],
            "deep turret repair was not funded by the shift")
    replay.repair(9, BOTTOM_Y)
    replay.record_budget("repair", x=9, y=BOTTOM_Y, price=price,
                         reason="restore simultaneous stress workload")
    replay.advance(full_workload, 3500, description)


def save_report(replay, captures):
    cadence = {name: profile([row["elapsed_frames"] for row in rows])
               for name, rows in replay.raw_intervals.items()}
    strict = [row for row in replay.raw_intervals["bottom_full_registry"]
              if row["full_workload"] and row["start_workload_full"]]
    cadence["bottom_full_simultaneous"] = profile([row["elapsed_frames"] for row in strict])
    latency = {name: profile([sample["elapsed_frames"] for sample in samples
                              if sample["elapsed_frames"] is not None])
               for name, samples in replay.input_cases.items()}
    hits_valid = all(sample["elapsed_frames"] is not None and sample["elapsed_frames"] <= INPUT_BUDGET
                     for samples in replay.input_cases.values() for sample in samples)
    frames = [row for samples in replay.raw_frames.values() for row in samples]
    stack_top = replay.labels[".STACK"]
    static_end = max(replay.labels[f"s__{area}"] + replay.labels[f"l__{area}"]
                     for area in ("DATA", "BSS", "INITIALIZED"))
    min_frame_sp = min(row[3] for row in frames)
    min_observed_sp = min(replay.stack_floor, replay.stack_call_floor, min_frame_sp)
    peak_oam = max(row[1] for row in frames)
    peak_line = max(row[2] for row in frames)
    surface_peak_line = max(row[2] for row in replay.raw_frames["surface_full_registry"])
    vram_modes = dict(sorted(replay.vram_modes.items()))
    paid_orders = Counter(row["action"] for row in replay.economy)
    build_orders = Counter(BUILD_ACTIONS[row["kind"]] for row in replay.economy if row["action"] == "build")
    report = {
        "rom": {"path": replay.rom.name, "sha256": digest(replay.rom),
                "noi_sha256": digest(replay.noi), "bytes": replay.rom.stat().st_size},
        "pyboy": version("pyboy"),
        "key1_register": hex(replay.speed_register),
        "method": {
            "setup": "Cold boot and public pad events only. Funded orders use consignment revenue. WRAM reads use same-build symbols.",
            "cadence": "LCD frames between consecutive tick changes observed inside the cartridge VBlank wait.",
            "latency": "Unmodified in-memory checkpoint from the real run. Sweep 24 successive LCD phase offsets and match six cursor pixels at destination while checking that the old cursor has disappeared.",
            "oam": "Hardware OAM sampled per LCD frame. Sprite scanline selection counted by Y extent.",
            "stack": "Frame-end CPU SP plus PyBoy code-hook samples. The measured floor is an observed high-water mark.",
            "vram": "Read LCD mode at GBDK map writer's LD (BC),A after its STAT poll, including CGB tile and attribute map writes.",
        },
        "workload": replay.workload_checkpoint,
        "paid_setup_orders": {"construction_by_kind": dict(sorted(build_orders.items())),
                              "research": paid_orders["research"], "repair": paid_orders["repair"]},
        "captures": captures,
        "budgets": {"steady_p95_frames": TICK_BUDGET, "input_frames": INPUT_BUDGET,
                    "sprites": MAX_OBJECTS, "sprites_per_scanline": MAX_OBJECTS_PER_SCANLINE},
        "verdicts": {
            "paid_simultaneous_workload": bool(strict),
            "steady_p95": all(stat["samples"] and stat["p95_lcd_frames"] <= TICK_BUDGET
                              for stat in cadence.values()),
            "visible_pad_latency": hits_valid,
            "sprites": peak_oam <= MAX_OBJECTS and peak_line <= MAX_OBJECTS_PER_SCANLINE,
            "full_scanline_exercised": surface_peak_line == MAX_OBJECTS_PER_SCANLINE,
            "work_ram": static_end < FIXED_BANK_END < min_observed_sp <= stack_top,
            "sampled_map_writes": bool(replay.vram_modes) and not replay.vram_mode3_frames
                                  and (replay.panel_write_pc is None or replay.direct_panel_map_writes > 0)
                                  and not replay.invalid_map_targets,
        },
        "cadence": cadence,
        "latency": latency,
        "oam": {"peak": peak_oam, "peak_per_scanline": peak_line,
                "by_workload": {name: {"peak": max(row[1] for row in samples),
                                       "peak_per_scanline": max(row[2] for row in samples)}
                                for name, samples in replay.raw_frames.items()}},
        "ram": {"shadow_oam_start": hex(replay.labels["_shadow_OAM"]),
                "data_start": hex(replay.labels["s__DATA"]), "static_end_exclusive": hex(static_end),
                "fixed_bank_margin_bytes": FIXED_BANK_END - static_end, "linked_stack_top": hex(stack_top),
                "lowest_sp": hex(min_observed_sp), "lowest_frame_sp": hex(min_frame_sp),
                "lowest_breakpoint_sp": hex(replay.stack_call_floor), "frame_sp_samples": replay.stack_samples,
                "breakpoint_sp_samples": replay.stack_call_samples,
                "stack_bytes_observed": stack_top - min_observed_sp,
                "stack_bank_margin_bytes": min_observed_sp - FIXED_BANK_END},
        "vram_map_writes": {"write_pc": hex(replay.vram_write_pc), "by_lcd_mode": vram_modes,
                            **({"panel_write_pc": hex(replay.panel_write_pc),
                                "direct_panel_map_writes": replay.direct_panel_map_writes}
                               if replay.panel_write_pc is not None else {}),
                            "mode_3_frames": replay.vram_mode3_frames,
                            "invalid_targets": replay.invalid_map_targets},
    }
    if replay.floating_panel:
        report["budgets"]["full_workload_reveal_lcd_frames"] = PANEL_REVEAL_BUDGET
        report["panel_during_full_workload"] = replay.loaded_panel
        report["vram_pattern_writes"] = {
            "write_pcs": [hex(address) for address in replay.pattern_write_pcs],
            "by_lcd_mode": dict(sorted(replay.pattern_modes.items())),
            "mode_3_frames": replay.pattern_mode3_frames, "invalid_targets": replay.invalid_pattern_targets,
        }
        report["verdicts"]["sampled_pattern_writes"] = (
            bool(replay.pattern_modes) and not replay.pattern_mode3_frames and not replay.invalid_pattern_targets
        )
        report["verdicts"]["panel_during_full_workload"] = bool(replay.loaded_panel)
    path = replay.out / "stress-results.json"
    path.write_text(json.dumps(report, indent=2) + "\n")
    evidence = {
        "intervals": replay.raw_intervals, "input_sweeps": replay.input_cases,
        "frames_schema": ["frame", "sprites", "max_scanline_sprites", "stack_pointer"],
        "frames": replay.raw_frames, "setup_pad_timeline": replay.gameplay_trace,
        "economy_checkpoints": replay.economy,
    }
    (replay.out / "stress-raw.json").write_text(json.dumps(evidence, separators=(",", ":")) + "\n")
    print(json.dumps({key: report[key] for key in ("verdicts", "cadence", "latency", "oam", "ram", "vram_map_writes")}, indent=2))
    require(all(report["verdicts"].values()), f"native stress gate failed. See {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=MINE / "build/ono-sendai-mine.gbc")
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--out", type=Path, default=MINE / "build/playtest/stress")
    options = parser.parse_args()
    require(digest(options.rom) == options.expected_sha256, "ROM SHA-256 differs from stress candidate")
    replay = Stress(options.rom, options.out)
    symbols_sha256 = digest(replay.noi)
    try:
        replay.enter_field()
        replay.speed_register = replay.boy.memory[0xFF4D]
        replay.until_tick(54)
        surface = replay.capture("surface.png")
        replay.branch_input("starter_surface")
        replay.register_breakpoints()
        replay.stack_probe_active = True
        replay.cadence("starter_surface", 50)
        replay.stack_probe_active = False
        replay.deregister_breakpoints()

        paid_setup(replay)
        await_full_workload(replay)
        bottom = replay.capture("bottom-full-workload.png")
        require(bottom["full_workload"], f"native screenshot missed simultaneous workload: {bottom}")
        topology = replay.topology()
        require(topology["shaft_bottom"] == BOTTOM_Y and open_rows(topology) == [8, 24, 40, 56],
                "stress did not commission all four nominal freight levels")
        replay.workload_checkpoint = {"frame": replay.frame, **asdict(replay.previous), "topology": topology}
        replay.branch_input("bottom_full_simultaneous", require_full=True)
        replay.register_breakpoints()
        replay.stack_probe_active = True
        if replay.floating_panel:
            replay.loaded_panel = replay.panel_under_load()
        replay.cadence("bottom_full_registry", 64)

        replay.return_surface()
        surface_cap = replay.capture("surface-full-registry.png")
        require(surface_cap["offset"] == 0 and surface_cap["machine_count"] == 24, "surface cap capture missed")
        replay.cadence("surface_full_registry", 40)
        replay.steps[-1]["frames"] = replay.frame - replay.steps[-1]["frame"]
        replay.gameplay_trace = replay.steps
        require(digest(replay.rom) == options.expected_sha256 and digest(replay.noi) == symbols_sha256,
                "candidate or linker symbols changed during the stress run")
        save_report(replay, [surface, bottom, surface_cap])
    finally:
        replay.boy.stop(save=False)


if __name__ == "__main__":
    main()
