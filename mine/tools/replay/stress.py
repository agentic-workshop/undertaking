#!/usr/bin/env python3
"""Measure the exact mine cartridge under a paid, pad-built stress workload."""

import argparse
from collections import Counter
from dataclasses import asdict
from importlib.metadata import version
from io import BytesIO
import json
from pathlib import Path

from native import MINE, Replay, digest, p95, require

FIXED_BANK_END = 0xD000
MAX_OBJECTS = 40
MAX_OBJECTS_PER_SCANLINE = 10
TICK_BUDGET = 24
INPUT_BUDGET = 6
INPUT_PHASES = 24
CURSOR_MARKS = (
    (0, 0, (216, 248, 248)), (7, 0, (216, 248, 248)),
    (0, 7, (216, 248, 248)), (7, 7, (216, 248, 248)),
    (1, 1, (144, 184, 224)), (6, 6, (144, 184, 224)),
)
POWERED_DEFENCE = (4, 7)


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
    return state.lift["hp"] and state.lift["load"] and state.lift["phase"] == 3


def full_workload(state):
    return (
        state.ui["scroll"] == 48 and state.mine["machine_count"] == 24
        and state.hostiles() == 3 and bool(powered_defence(state)) and bool(active_cargo(state))
    )


def cursor_visible(image, x, y, scroll):
    return all(image.getpixel((x * 8 + dx, (y - scroll) * 8 + dy)) == color
               for dx, dy, color in CURSOR_MARKS)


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
        self.vram_mode3_frames = []
        self.stack_probe_active = False
        self.workload_checkpoint = None
        self.gameplay_trace = None
        self.speed_register = None

    def tap(self, button, label=None, measure=False):
        # Keep pad scheduling independent of the functional replay's video probes.
        require(self.ready() and not self.held, "pad event queued before the previous action settled")
        self.button(button, label or f"press {button.upper()}")
        self.frame_advance()
        result = self.settle()
        self.button("", "release")
        self.settle()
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
        routine = self.rom.read_bytes()[start:start + 68]
        pattern = bytes.fromhex("f0 41 e6 02 20 fa 7b 02 23")
        require(routine.count(pattern) == 1, "unexpected GBDK map write sequence")
        self.vram_write_pc = start + routine.index(pattern) + 7
        self.hook(self.vram_write_pc, self.observe_vram_write)

        prefixes = ("_sim_", "_world_", "_ui_", "_hal_", "_mine_fsm_")
        names = ("_render_frame", "_set_bkg_tiles", "_set_win_tiles", "_memcmp")
        addresses = {address for name, address in self.labels.items()
                     if name.startswith(prefixes) or name in names}
        for address in sorted(addresses):
            self.hook(address, self.observe_call_stack)

    def hook(self, address, callback):
        self.boy.hook_register(address // 0x4000, address, callback, None)

    def observe_call_stack(self, _):
        if self.stack_probe_active:
            self.stack_call_floor = min(self.stack_call_floor, self.boy.register_file.SP)
            self.stack_call_samples += 1

    def observe_vram_write(self, _):
        if not self.stack_probe_active:
            return
        registers = self.boy.register_file
        target = (registers.B << 8) | registers.C
        require(0x9800 <= target < 0xA000, f"map write outside native map range: {target:#x}")
        require(self.boy.memory[0xFF40] & 0x80, "stress workload unexpectedly disabled LCD")
        mode = self.boy.memory[0xFF41] & 3
        self.vram_modes[mode] += 1
        self.observe_call_stack(None)
        if mode == 3:
            self.vram_mode3_frames.append(self.frame + 1)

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
        require(image.size == (160, 144), "wrong native LCD size")
        path = self.out / file
        image.save(path)
        return {"file": file, "sha256": digest(path), "frame": self.frame, **self.readings()}

    def readings(self):
        state = self.previous
        count, scanline = self.oam_counts()
        return {
            "tick": state.mine["tick"], "offset": state.ui["scroll"],
            "scroll_y_register": self.boy.memory[0xFF42],
            "machine_count": state.mine["machine_count"],
            "hostile_hp": [enemy["hp"] for enemy in state.enemies],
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

    def move(self, x, y):
        if y == 4 and self.previous.ui["scroll"]:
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

    def record_budget(self, action):
        self.economy.append({"action": action, "frame": self.frame, **self.previous.mine})

    def order(self, x, y, kind, price):
        self.move(x, y)
        self.build(kind, price=price)
        self.record_budget(f"build {kind} at ({x},{y})")

    def fund(self, cost):
        while self.previous.mine["cash"] < cost + 26 or self.previous.mine["debt"]:
            state = self.previous
            require(state.mine["tick"] < 2600, f"funding timed out for {cost}")
            for x, y, low_hp in ((12, 56, 5), (12, 8, 2)):
                machine = state.machine(x, y)
                if machine and machine["hp"] <= low_hp and state.mine["cash"] >= 8:
                    self.repair(x, y)
                    self.record_budget(f"repair ({x},{y})")
                    break
            else:
                self.until_tick(state.mine["tick"] + 6)


def paid_setup(replay):
    replay.tap("start", "pause to select seed 0002")
    replay.tap("down")
    replay.tap("a", "open seed editor")
    for digit, (button, taps) in enumerate((("down", 5), ("down", 1), ("up", 6), ("down", 5))):
        if digit:
            replay.tap("right")
        for _ in range(taps):
            replay.tap(button)
    require(replay.read_window(1) == "SEED 0002", "seed was not entered through the pad")
    replay.tap("a", "review shift replacement")
    state = replay.tap("a", "confirm shift seed 0002")
    require(state.mine["seed"] == 2 and state.mine["spent"] == 0 and state.ui["session"] == 2,
            "pad restart did not produce a fresh seed 0002 shift")
    replay.until_tick(109)
    replay.fund(24)
    replay.research(1, bit=1, price=24)
    replay.record_budget("purchase extraction")
    replay.fund(28)
    replay.order(11, 56, 2, 4)
    replay.order(12, 56, 6, 24)
    replay.fund(16)
    replay.order(11, 8, 2, 4)
    replay.order(12, 8, 1, 12)
    replay.fund(16)
    replay.order(9, 24, 2, 4)
    replay.order(8, 24, 1, 12)
    replay.fund(16)
    replay.order(15, 8, 4, 16)
    replay.fund(22)
    replay.order(7, 4, 3, 22)
    replay.fund(40)
    for x in range(11, 15):
        replay.order(x, 40, 2, 4)
    replay.order(15, 40, 6, 24)
    replay.fund(34)
    replay.research(0, bit=4, price=18)
    replay.record_budget("purchase haulage")
    replay.fund(60)
    replay.research(2, bit=8, price=34)
    replay.record_budget("purchase armour")
    replay.order(10, 4, 9, 26)
    replay.fund(16 * 15)
    for x in (0, 1, 2, 3, 4, 5, 6, 12):
        replay.order(x, 4, 4, 16)
    replay.follow("y", 63)
    replay.follow("y", 56)
    deep = replay.previous.machine(12, 56)
    if deep["hp"] < deep["max_hp"]:
        replay.repair(12, 56)
        replay.record_budget("restore deep drill before gallery expansion")
    for x in (2, 3, 4, 5, 17, 18):
        replay.order(x, 56, 4, 16)
    deep = replay.previous.machine(12, 56)
    if deep["hp"] < 6:
        replay.repair(12, 56)
        replay.record_budget("restore deep drill before final emplacement")
    replay.order(9, 56, 4, 16)
    state = replay.previous
    require(state.mine["machine_count"] == 24 and state.ui["scroll"] == 48, "paid build missed stress cap")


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
    vram_modes = dict(sorted(replay.vram_modes.items()))
    report = {
        "rom": {"path": replay.rom.name, "sha256": digest(replay.rom),
                "noi_sha256": digest(replay.noi), "bytes": replay.rom.stat().st_size},
        "pyboy": version("pyboy"),
        "key1_register": hex(replay.speed_register),
        "method": {
            "setup": "Cold boot and public pad events only. WRAM reads use same-build symbols.",
            "cadence": "LCD frames between consecutive tick changes observed inside the cartridge VBlank wait.",
            "latency": "Unmodified in-memory checkpoint from the real run. Sweep 24 successive LCD phase offsets and match six cursor pixels at destination while checking that the old cursor has disappeared.",
            "oam": "Hardware OAM sampled per LCD frame. Sprite scanline selection counted by Y extent.",
            "stack": "Frame-end CPU SP plus PyBoy code-hook samples. The measured floor is an observed high-water mark.",
            "vram": "Read LCD mode at GBDK map writer's LD (BC),A after its STAT poll, including CGB tile and attribute map writes.",
        },
        "workload": replay.workload_checkpoint,
        "captures": captures,
        "budgets": {"steady_p95_frames": TICK_BUDGET, "input_frames": INPUT_BUDGET,
                    "sprites": MAX_OBJECTS, "sprites_per_scanline": MAX_OBJECTS_PER_SCANLINE},
        "verdicts": {
            "paid_simultaneous_workload": bool(strict),
            "steady_p95": all(stat["samples"] and stat["p95_lcd_frames"] <= TICK_BUDGET
                              for stat in cadence.values()),
            "visible_pad_latency": hits_valid,
            "sprites": peak_oam <= MAX_OBJECTS and peak_line <= MAX_OBJECTS_PER_SCANLINE,
            "work_ram": static_end < FIXED_BANK_END < min_observed_sp <= stack_top,
            "sampled_map_writes": bool(replay.vram_modes) and not replay.vram_mode3_frames,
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
                            "mode_3_frames": replay.vram_mode3_frames},
    }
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
    parser.add_argument("--out", type=Path, default=MINE.parent / "acceptance/mine-v1/stress")
    options = parser.parse_args()
    require(digest(options.rom) == options.expected_sha256, "ROM SHA-256 differs from stress candidate")
    replay = Stress(options.rom, options.out)
    symbols_sha256 = digest(replay.noi)
    try:
        replay.settle()
        replay.register_breakpoints()
        replay.speed_register = replay.boy.memory[0xFF4D]
        replay.until_tick(54)
        replay.stack_probe_active = True
        surface = replay.capture("surface.png")
        replay.branch_input("starter_surface")
        replay.cadence("starter_surface", 50)
        replay.stack_probe_active = False

        paid_setup(replay)
        replay.advance(full_workload, 3500, "24 machines, 3 hostiles, powered defence and loaded returning lift")
        replay.stack_probe_active = True
        bottom = replay.capture("bottom-full-workload.png")
        require(bottom["full_workload"] and bottom["max_scanline_sprites"] == MAX_OBJECTS_PER_SCANLINE,
                f"native screenshot missed crowded full workload: {bottom}")
        replay.workload_checkpoint = {"frame": replay.frame, **asdict(replay.previous)}
        replay.branch_input("bottom_full_simultaneous", require_full=True)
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
