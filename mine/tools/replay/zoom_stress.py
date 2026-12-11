#!/usr/bin/env python3
"""Qualify loaded freight, threat and display timing on the exact native zoom ROM."""

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, replace
from importlib.metadata import version
from inspect import getfile
from io import BytesIO
import json
from pathlib import Path
import re
import traceback

from PIL import ImageChops

from animation import lcd_palette
from native import (CONTEXT, FIELD, MINE, PANEL_PHASE_BOUNDS, PANEL_REVEAL_BUDGET, PANEL_TILE_MASK, UI_FIELDS,
                    cursor_visible, digest, open_rows, ore_stock, require, rom_location)
from stress import (BOTTOM_SCROLL, BOTTOM_Y, FIXED_BANK_END, HEAVY_DRILL, INPUT_BUDGET,
                    INPUT_PHASES, MAX_OBJECTS, MAX_OBJECTS_PER_SCANLINE, RAIL, SHAFT_X,
                    SURFACE_Y, TICK_BUDGET, TURRET, full_workload, paid_setup, powered_defence,
                    profile)
from qualify_rom import read_rom_layout
from zoom_pad import ZoomReplay, follow_camera, reticle_lean_matches

FIELD_HEIGHT = 128
FIELD_WIDTH = 160
HUD_PIXEL_BOUNDS = (0, FIELD_HEIGHT, FIELD_WIDTH, 144)
SECOND_DEEP_ROW = 52
# One fewer surface turret leaves room for a second deep freight line at the registry cap.
REPLACED_TURRET_X = 13
DEEP_DEFENCE_X = 9
WORKLOAD_SITE = DEEP_DEFENCE_X, 54
WORKLOAD_SEARCH_FRAMES = 6500
DIAGNOSTIC_FRAMES = 96
INTERACTION_OFFSET = UI_FIELDS.index("interaction")
DIRECTIONS = {"right": (1, 0), "left": (-1, 0), "up": (0, -1), "down": (0, 1)}
PAD_BITS = {"right": 1, "left": 2, "up": 4, "down": 8}


def scene_anchors(state, view):
    # An in-frame logical anchor is evidence of crowding. The sprite pixels are captured separately.
    size = 8 * view.scale
    inset = (size - 8) // 2

    def anchor(kind, slot, x, y):
        left = x * size + inset - view.camera_x
        top = y * size + inset - view.camera_y
        return {"kind": kind, "slot": slot, "site": [x, y], "screen": [left, top],
                "overlaps_field": left < FIELD_WIDTH and top < FIELD_HEIGHT and
                                  left + 8 > 0 and top + 8 > 0}

    sites = [anchor("returning_lift", None, SHAFT_X, state.lift["y"])] if state.lift["load"] else []
    sites += [anchor("loaded_cart", slot, cart["x"], cart["y"])
              for slot, cart in enumerate(state.carts) if cart["load"]]
    sites += [anchor("deep_defence", slot, unit["x"], unit["y"])
              for slot, unit in enumerate(powered_defence(state)) if unit["y"] == BOTTOM_Y]
    sites += [anchor("threat", slot, enemy["x"], enemy["y"])
              for slot, enemy in enumerate(state.enemies) if enemy["hp"]]
    return sites


def workload(state, view):
    sites = scene_anchors(state, view)
    local = [item for item in sites if item["overlaps_field"]]
    kinds = {item["kind"] for item in local}
    occupied = {tuple(item["site"]) for item in local if item["kind"] != "threat"}
    return {"full_workload": full_workload(state),
            "coframed": full_workload(state) and
                        {"returning_lift", "loaded_cart", "deep_defence", "threat"} <= kinds,
            "visible_threat_anchors": [item["slot"] for item in local if item["kind"] == "threat"],
            "overlapping_threat_anchors": [item["slot"] for item in local if item["kind"] == "threat"
                                            and tuple(item["site"]) in occupied],
            "anchors": sites}


class ZoomStress(ZoomReplay):
    def __init__(self, rom, out):
        super().__init__(rom, out)
        self.secondary_drill_x = None
        self.display_frames = {}
        self.relief_min_scanline_slack = None
        self.write_samples = defaultdict(Counter)
        self.write_errors = []
        self.write_ranges = {}
        self.write_pcs = {}
        self.write_lines = defaultdict(Counter)
        self.write_cycle_spans = {}
        self.bg_cache_samples = {}
        self.view_publications = []
        self.peak_committed_overlap_cells = 0

    def order(self, x, y, kind, price):
        if (x, y, kind) == (REPLACED_TURRET_X, SURFACE_Y, TURRET):
            topology = self.topology()
            ore_sites = [(abs(column - SHAFT_X), -ore_stock(topology, column, SECOND_DEEP_ROW), column)
                         for column in range(1, 19) if ore_stock(topology, column, SECOND_DEEP_ROW)]
            require(ore_sites, f"no pad-accessible ore for second deep line at {SECOND_DEEP_ROW}")
            self.secondary_drill_x = min(ore_sites)[2]
            drill_x = self.secondary_drill_x
            self.open_gallery(SECOND_DEEP_ROW, drill_x, drill_x)
            direction = -1 if drill_x < SHAFT_X else 1
            for column in range(SHAFT_X + direction, drill_x + direction, direction):
                super().order(column, SECOND_DEEP_ROW, RAIL, 4 + (SECOND_DEEP_ROW - 8) // 8)
            return
        super().order(x, y, kind, price)
        if (x, y, kind) == (DEEP_DEFENCE_X, BOTTOM_Y, TURRET):
            require(self.secondary_drill_x is not None, "missing deep freight line")
            super().order(self.secondary_drill_x, SECOND_DEEP_ROW, HEAVY_DRILL,
                          24 + (SECOND_DEEP_ROW - 8) // 8)
            self.move(x, y)

    def register_breakpoints(self):
        super().register_breakpoints()
        registered = set(self.breakpoints)
        zoom_entries = {address for name, address in self.labels.items()
                        if name.startswith(("_zoom_", "_render_zoom_", "_hal_zoom_"))
                        and 0 < (address & 0xFFFF) < 0x8000}
        for address in sorted(zoom_entries):
            if rom_location(address) not in registered:
                self.hook(address, self.observe_call_stack)
        # Follow the linked store opcodes, including both planes of noncontiguous VBlank commits.
        direct_map = "_paint_panel_bytes" if self.panel_write_pc is not None else "_paint_bg_bytes"
        hal = self.rom_span(direct_map, 57)
        store = bytes.fromhex("f0 41 cb 4f 20 fa 2a 12")
        offsets = [offset + len(store) - 1 for offset in range(len(hal))
                   if hal.startswith(store, offset)]
        require(len(offsets) == 3, "expected one direct map writer and two VBlank overlap stores")
        self.write_pcs = {
            "hal_map": self.labels[direct_map] + offsets[0],
            "hal_overlap_tile": self.labels[direct_map] + offsets[1],
            "hal_overlap_attribute": self.labels[direct_map] + offsets[2],
        }
        for name, address in self.write_pcs.items():
            if address == self.panel_write_pc:
                continue

            def observe_hal(_, writer=name):
                registers = self.boy.register_file
                if writer == "hal_overlap_tile" and self.stack_probe_active:
                    self.peak_committed_overlap_cells = max(self.peak_committed_overlap_cells, registers.B)
                self.sample_write("map", registers.D << 8 | registers.E, writer)
            self.hook(address, observe_hal)
        if ".fill_rect_wtt" in self.labels:
            fill = self.rom_span(".fill_rect_wtt", 86)
            store = bytes.fromhex("f0 41 e6 02 20 fa 7c 02")
            require(fill.count(store) == 1, "unexpected GBDK fill rect store")
            address = self.labels[".fill_rect_wtt"] + fill.index(store) + len(store) - 1
            self.write_pcs["gbdk_fill_rect"] = address

            def observe_fill(_):
                registers = self.boy.register_file
                self.sample_write("map", registers.B << 8 | registers.C, "gbdk_fill_rect")
            self.hook(address, observe_fill)
        palettes = self.rom_span("_set_bkg_palette", 42)
        store = bytes.fromhex("f0 41 e6 02 20 fa 2a e2 05")
        require(palettes.count(store) == 1, "unexpected GBDK CGB palette store")
        address = self.labels["_set_bkg_palette"] + palettes.index(store) + 7
        self.write_pcs["gbdk_palette"] = address
        self.hook(address, self.sample_palette_write)
        self.write_pcs["gbdk_map"] = self.vram_write_pc
        self.write_pcs["gbdk_patterns"] = self.pattern_write_pcs
        if "_game_observe_view" in self.labels:
            start = self.labels["_game_observe_view"]
            routine = self.rom_span("_game_observe_view", self.labels["_game_boot"] - start)
            instruction = b"\x21" + self.frame_settled.to_bytes(2, "little") + b"\x36\x01"
            require(routine.count(instruction) == 1, "unexpected settled publication instruction")
            self.hook(start + routine.index(instruction) + len(instruction), self.observe_view_publication)

    def observe_view_publication(self, _):
        if self.stack_probe_active and self.ready():
            self.view_publications.append({
                "case": self.case, "frame": self.frame + 1, "cpu_cycles": self.boy._cycles(),
                "ly": self.boy.memory[0xFF44], "view": asdict(self.view()), "registers": self.registers(),
                "serial": self.read("_mine_view_serial", 1)[0],
            })

    def observe_panel_write(self, _):
        registers = self.boy.register_file
        target = registers.D << 8 | registers.E
        memory = self.boy.memory
        pending_rows = self.labels["_mine_panel_rows_pending"]
        relief = self.stack_probe_active and memory[pending_rows] & 0x80
        self.sample_write("map", target, "hal_relief" if relief else "hal_map")
        if relief and memory[0xFF40] & 0x80:
            ly = memory[0xFF44]
            if ly < 144:
                row = (target - 0x9800) // 32
                first_line = ((row - (memory[0xFF42] // 8)) & 31) * 8
                slack = first_line - ly
                if self.relief_min_scanline_slack is None or slack < self.relief_min_scanline_slack:
                    self.relief_min_scanline_slack = slack
                if slack <= 0:
                    self.write_errors.append({"case": self.case, "frame": self.frame + 1,
                                              "target": hex(target), "writer": "hal_relief",
                                              "ly": ly, "first_scanline": first_line})

    def sample_map_write(self, target):
        self.sample_write("map", target)

    def sample_pattern_write(self, target):
        self.sample_write("pattern", target)

    def sample_palette_write(self, _):
        self.sample_write("palette", 0xFF00 | self.boy.register_file.C)

    def sample_write(self, kind, target, writer="gbdk"):
        if not self.stack_probe_active:
            return
        memory = self.boy.memory
        mode = str(memory[0xFF41] & 3) if memory[0xFF40] & 0x80 else "lcd_off"
        bank = memory[0xFF4F] & 1
        case_frame = self.case, self.frame + 1
        if kind == "palette":
            valid = target in (0xFF69, 0xFF6B)
            bank = (target - 0xFF69) // 2
        else:
            low, high = (0x9800, 0xA000) if kind == "map" else (0x8000, 0x9800)
            valid = low <= target < high
        self.write_samples[case_frame][(kind, bank, mode, writer)] += 1
        address_range = self.write_ranges.setdefault((kind, bank), [target, target])
        address_range[0] = min(address_range[0], target)
        address_range[1] = max(address_range[1], target)
        ly = memory[0xFF44]
        if mode != "lcd_off":
            self.write_lines[case_frame][ly] += 1
            cycles = self.boy._cycles()
            self.write_cycle_spans.setdefault(case_frame, [cycles, cycles])[1] = cycles
        self.observe_call_stack(None)
        overlap_plane = {"hal_overlap_tile": 0, "hal_overlap_attribute": 1}.get(writer)
        if mode == "3" or not valid or (overlap_plane is not None and
                                        (bank != overlap_plane or mode not in ("1", "lcd_off"))):
            self.write_errors.append({"case": self.case, "frame": self.frame + 1, "kind": kind, "bank": bank,
                                      "mode": mode, "ly": ly, "target": hex(target), "writer": writer})

    def frame_advance(self, render=False):
        super().frame_advance(render)
        if self.stack_probe_active:
            memory = self.boy.memory
            require(not memory[0xFF40] & 4, "scanline probe requires the cartridge's 8×8 OBJ mode")
            oam = memory[0xFE00:0xFEA0]
            # Hardware evaluates the Y extent even for completely clipped X.
            scanlines = [0] * 144
            for y in oam[::4]:
                for line in range(max(0, y - 16), min(144, y - 8)):
                    scanlines[line] += 1
            obj_enabled = bool(memory[0xFF40] & 2)
            self.display_frames[self.case, self.frame] = {
                "oam": sum(8 < y < 160 for y in oam[::4]), "scanlines": scanlines,
                "hud_overlap_slots": [slot for slot, (y, x) in enumerate(zip(oam[::4], oam[1::4]))
                                      if obj_enabled and 128 + 8 < y < 160 and 0 < x < 168],
                "sp": self.boy.register_file.SP, "lcd_on": bool(memory[0xFF40] & 0x80),
            }
            if self.settled_view(3):
                cache = self.bg_cache_use()
                if cache is not None:
                    self.bg_cache_samples[self.case, self.frame] = cache

    def settled_view(self, scale, site=None):
        view = self.view()
        memory = self.boy.memory
        serial = self.read("_mine_view_serial", 1)[0]
        return (self.ready() and self.previous is not None and view.version == 1 and view.scale == scale and
                serial and serial == self.read("_mine_zoom_request", 4)[3] and
                view.site == self.site() and (site is None or view.site == site) and
                view.tick == self.previous.mine["tick"] and view.window_y == 128 and
                memory[0xFF43] == view.scx and memory[0xFF42] == view.scy and
                memory[0xFF4A] == 128 and memory[0xFF4B] == 7)

    def sampled_pad(self):
        return self.read("_mine_pad_sample", 1)[0] if "_mine_pad_sample" in self.labels else None

    def render_coframed(self, scale):
        # A real LCD frame and matching settled readback are required at the same sample.
        for _ in range(WORKLOAD_SEARCH_FRAMES):
            self.frame_advance()
            if not self.settled_view(scale) or not workload(self.previous, self.view())["coframed"]:
                continue
            # A new settled state can reach WRAM one frame before the LCD draws its gauges.
            self.frame_advance(render=True)
            self.frame_advance(render=True)
            if self.settled_view(scale) and workload(self.previous, self.view())["coframed"]:
                return True
        return False

    def maintain_paid_workload(self):
        self.move(*WORKLOAD_SITE)
        for attempt in range(3):
            if self.render_coframed(1):
                return
            turret = self.previous.machine(DEEP_DEFENCE_X, BOTTOM_Y)
            if (attempt == 2 or turret is None or turret["hp"] == turret["max_hp"] or
                    self.previous.mine["cash"] < 2 + (turret["max_hp"] - turret["hp"]) // 2):
                break
            old_hp, spending = turret["hp"], self.previous.mine["spent"]
            self.repair(DEEP_DEFENCE_X, BOTTOM_Y)
            self.record_budget("repair deep stress defence", x=DEEP_DEFENCE_X, y=BOTTOM_Y, old_hp=old_hp,
                               paid=self.previous.mine["spent"] - spending)
            self.move(*WORKLOAD_SITE)
        raise AssertionError("paid workload did not coframe after bounded search and affordable turret repairs")

    def checkpoint(self):
        require(not self.breakpoints and not self.held and self.ready(),
                "the checkpoint requires a settled pad-free, uninstrumented ROM")
        data = BytesIO()
        self.boy.save_state(data)
        return (data, self.frame, self.previous, self.previous_panel_phase, self.pending_camera,
                self.last_button, len(self.steps), self.steps[-1].copy())

    def restore(self, checkpoint):
        (data, self.frame, self.previous, self.previous_panel_phase, self.pending_camera,
         self.last_button, step_count, last_step) = checkpoint
        require(not self.breakpoints and not self.held, "restore requires pad release and unpatched ROM")
        data.seek(0)
        self.boy.load_state(data)
        self.steps[step_count - 1:] = [last_step.copy()]
        self.continuous_idle = False
        self.last_tick_frame = None

    def capture_loaded(self, filename):
        require(self.settled_view(self.view().scale), f"capture {filename} needs a settled display")
        image = self.boy.screen.image.convert("RGB")
        require(image.size == (160, 144) and len(image.getcolors(256) or []) > 3, "invalid native frame")
        path = self.out / f"{filename}.png"
        image.save(path)
        view = self.verify_view()
        capture = {"file": path.name, "sha256": digest(path), "frame": self.frame,
                   "view": asdict(view), "hud": self.verify_hud(), "registers": self.registers(),
                   "objects": self.oam()[0], **workload(self.previous, view)}
        self.verify_interface_pixels(image, capture)
        if not view.panel_phase:
            require(marker_at(self, view, view.site), "native loaded capture did not preserve the reticle")
        if view.scale == 3:
            raster = sorted({tuple(position) for position in self.boy.screen.tilemap_position_list})
            require(raster == [(view.scx, view.scy, 0, FIELD_HEIGHT)],
                    f"loaded native frame mixed projection generations: {raster}")
            capture["lcd_raster_positions"] = raster
            capture["field_map_patterns_sha256"] = self.field_pattern_identity(view)
        if "_mine_zoom_oam_roles" in self.labels and view.scale == 3:
            capture["submitted_obj_roles"] = self.obj_role_pixels(image)
        capture["visible_vram_use"] = self.visible_vram_use()
        return capture

    def bg_cache_use(self):
        names = ("_mine_zoom_cache", "_mine_zoom_cache_ceiling", "_mine_zoom_cache_bytes",
                 "_mine_zoom_bg_patterns_offset", "_mine_zoom_bg_slot_count")
        if any(name not in self.labels for name in names):
            return None
        base, ceiling = (self.labels[name] for name in names[:2])
        size, offset, slots = (int.from_bytes(bytes(self.read(name, 2)), "little") for name in names[2:])
        require(FIXED_BANK_END <= base <= base + size <= ceiling and offset + 2 * slots <= size and slots > 0,
                "linked BG residency array exceeds the zoom cache reservation")
        patterns = self.boy.memory[1, base + offset:base + offset + 2 * slots]
        occupied = sum((patterns[i], patterns[i + 1]) != (255, 255) for i in range(0, len(patterns), 2))
        return {"resident_slots": occupied, "cache_slots": slots}

    def visible_vram_use(self):
        # Projected tile references measure actual in-frame palette and slot pressure.
        slots = defaultdict(set)
        palettes = defaultdict(Counter)
        for layer, rows, read in (("field", 16, self.panel_map), ("hud", 2, self.hud_span)):
            for row in range(rows):
                if layer == "field":
                    tile_ids, attributes = read(0, row, 20, 0), read(0, row, 20, 1)
                else:
                    tile_ids, attributes = read(row, 0, 20, 0), read(row, 0, 20, 1)
                for tile, attr in zip(tile_ids, attributes):
                    slots[layer, (attr >> 3) & 1].add(tile)
                    palettes[layer][attr & 7] += 1
        for _, _, _, tile, attr in self.oam()[0]:
            slots["obj", (attr >> 3) & 1].add(tile)
            palettes["obj"][attr & 7] += 1
        return {"distinct_tile_ids": [{"layer": layer, "bank": bank, "count": len(ids),
                                      "lowest_id": min(ids), "highest_id": max(ids)}
                                     for (layer, bank), ids in sorted(slots.items())],
                "palette_use": {layer: dict(sorted(use.items())) for layer, use in sorted(palettes.items())}}

    def obj_role_pixels(self, image):
        roles = self.read("_mine_zoom_oam_roles", 40)
        declarations = (MINE / "src/art_assets.h").read_text().split("enum MineObjTile {", 1)[1].split("};", 1)[0]
        role_names = re.findall(r"ART_S_[A-Z0-9_]+", declarations)
        raw_colors = self.rom_span("_mine_obj_palettes", 64)
        colors = [int.from_bytes(raw_colors[i:i + 2], "little") for i in range(0, len(raw_colors), 2)]
        colors = [tuple(((color >> shift) & 31) * 8 for shift in (0, 5, 10)) for color in colors]
        result = []
        for slot, x, y, tile, flags in self.oam()[0]:
            role = roles[slot]
            if role == 255:
                continue
            address = 0x8000 + 16 * tile
            pattern = self.boy.memory[(flags >> 3) & 1, address:address + 16]
            ink = matches = 0
            for dy in range(max(0, -y), min(8, FIELD_HEIGHT - y)):
                source_y = 7 - dy if flags & 0x40 else dy
                low, high = pattern[source_y * 2:source_y * 2 + 2]
                for dx in range(max(0, -x), min(8, FIELD_WIDTH - x)):
                    shift = dx if flags & 0x20 else 7 - dx
                    shade = ((low >> shift) & 1) + 2 * ((high >> shift) & 1)
                    if shade:
                        ink += 1
                        matches += image.getpixel((x + dx, y + dy)) == colors[(flags & 7) * 4 + shade]
            result.append({"slot": slot, "role": role, "role_name": role_names[role] if role < len(role_names) else None,
                           "screen": [x, y], "tile": tile,
                           "in_frame_ink_pixels": ink, "matching_lcd_pixels": matches})
        return result

    def action_samples(self, button, action, complete, limit=160, target=None):
        confirmation = workload(self.previous, self.view()) if self.zoom_confirmation else None
        receipt = super().action_samples(button, action, complete, limit, target)
        if confirmation is not None:
            receipt["loaded_at_confirmation"] = confirmation
        return receipt

    def check_first_response(self, timing):
        # Finish the independent crowded cases when a switch succeeds outside the budget.
        response = timing["first_visible_response_lcd_frames"]
        timing["response_in_budget"] = response is not None and response <= INPUT_BUDGET

    def cadence_at_scale(self, scale, ticks):
        start = self.previous.mine["tick"]
        samples = []
        for _ in range(ticks * (TICK_BUDGET + 8) + 32):
            self.frame_advance()
            if not self.settled_view(scale):
                continue
            view = self.view()
            if samples and samples[-1]["tick"] == view.tick:
                continue
            reading = {"frame": self.frame, "tick": view.tick, **workload(self.previous, view)}
            if samples:
                require(reading["tick"] == samples[-1]["tick"] + 1, "cadence skipped a settled tick")
                reading["frames"] = self.frame - samples[-1]["frame"]
                reading["from_full_workload"] = samples[-1]["full_workload"]
            samples.append(reading)
            if view.tick >= start + ticks:
                return samples
        raise AssertionError(f"{scale}× simulation failed to reach {ticks} measured ticks")

    def site_panel_under_load(self):
        scale = self.view().scale
        view = self.view()
        before, topology = self.previous, self.topology()
        baseline = self.boy.screen.image.convert("RGB")
        witness = PanelPixelWitness(self, baseline, view)
        field_identity = self.field_pattern_identity(view)
        hud_pixels = baseline.crop(HUD_PIXEL_BOUNDS).tobytes()
        start = self.frame
        result = {"first_response_lcd_frames": None, "complete_lcd_frames": None, "samples": []}
        baseline_path = self.out / f"crowded-{scale}x-panel-baseline.png"
        baseline.save(baseline_path)
        result["baseline_capture"] = {"file": baseline_path.name, "sha256": digest(baseline_path), "frame": start}
        self.button("a", "open loaded site panel")
        for _ in range(DIAGNOSTIC_FRAMES):
            self.frame_advance(render=True)
            image = self.boy.screen.image.convert("RGB")
            difference = ImageChops.difference(baseline, image)
            changed = difference.getbbox()
            phase = self.panel_phase()
            allowed = PANEL_PHASE_BOUNDS[phase]
            panel_pixels_changed = bool(allowed and difference.crop(allowed).getbbox())
            contained = changed is None or (allowed and
                         allowed[0] <= changed[0] and allowed[1] <= changed[1] and
                         changed[2] <= allowed[2] and changed[3] <= allowed[3])
            display = witness.read_display(self)
            palette_writes = sum(count for (kind, _, _, _), count in
                                 self.write_samples.get((self.case, self.frame), {}).items() if kind == "palette")
            rows_pending = self.read("_mine_panel_rows_pending", 1)[0]
            pending_area = PANEL_PHASE_BOUNDS[phase + 1] if rows_pending and phase < 4 else None
            proof = witness.prove(image, display, allowed, difference, pending_area)
            interaction = self.read("_ui", INTERACTION_OFFSET + 1)[INTERACTION_OFFSET]
            settled = self.settled_view(scale)
            view_readback = self.view()
            held_tick = view_readback.tick == before.mine["tick"] and view_readback.camera == view.camera
            result["samples"].append({"frame": self.frame, "phase": phase, "bounds": changed,
                                      "panel_pixels_changed": panel_pixels_changed, "contained": bool(contained),
                                      "panel_masked_obj_fringe_pixels": len(proof["fringe"]) if proof["pass"] else None,
                                      "outside_pixel_proof": proof, "palette_writes": palette_writes,
                                      "panel_rows_pending": rows_pending, "sampled_pad": self.sampled_pad(),
                                      "held_tick_and_camera": held_tick,
                                      "hud_pixels_preserved": image.crop(HUD_PIXEL_BOUNDS).tobytes() == hud_pixels,
                                      "interaction": interaction, "settled": settled})
            negatives = result.get("negative_pixel_fixtures", {})
            exercise_negative = (proof["fringe"] and "wrong_fringe_substrate" not in negatives or
                                 phase == 4 and not negatives)
            if proof["pass"] and exercise_negative:
                if proof["fringe"]:
                    path = self.out / f"crowded-{scale}x-panel-verified-fringe.png"
                    image.save(path)
                    result["fringe_capture"] = {"file": path.name, "sha256": digest(path), "frame": self.frame}
                result["negative_pixel_fixtures"] = witness.negative_fixtures(
                    self.out, f"crowded-{scale}x", image, display, allowed, proof, pending_area)
            if result["first_response_lcd_frames"] is None and panel_pixels_changed:
                result["first_response_lcd_frames"] = self.frame - start
            if interaction == CONTEXT:
                self.button("", "release A")
                if phase == 4 and changed and settled:
                    result["complete_lcd_frames"] = self.frame - start
                    try:
                        result["panel"] = self.capture_loaded(f"crowded-{scale}x-panel")
                        self.no_order_effect(before, topology, "open loaded site panel")
                    except AssertionError as error:
                        result["panel_error"] = str(error)
                    break
        self.button("", "release A after loaded panel probe")
        if not self.panel_phase() and interaction == FIELD:
            return result
        start = self.frame
        result["restoration_samples"] = []
        self.button("b", "restore loaded field")
        for _ in range(DIAGNOSTIC_FRAMES):
            self.frame_advance(render=True)
            interaction = self.read("_ui", INTERACTION_OFFSET + 1)[INTERACTION_OFFSET]
            settled = self.settled_view(scale)
            image = self.boy.screen.image.convert("RGB")
            changed = ImageChops.difference(baseline, image).getbbox()
            restored = changed is None
            phase = self.panel_phase()
            result["restoration_samples"].append({"frame": self.frame, "phase": phase, "settled": settled,
                                                  "interaction": interaction, "pixels_restored": restored,
                                                  "difference_bounds": changed, "tick": self.view().tick})
            if interaction == FIELD and not phase and settled and "first_field_return" not in result:
                current = self.view()
                field_return = {
                    "lcd_frames": self.frame - start, "bounds": changed, "tick": self.view().tick,
                    "before_tick": before.mine["tick"],
                    "bg_patterns_restored": self.field_pattern_identity(current) == field_identity,
                    "hud_pixels_preserved": image.crop(HUD_PIXEL_BOUNDS).tobytes() == hud_pixels,
                    "reticle_pixels_present": marker_at(self, current, view.site),
                }
                result["first_field_return"] = field_return
                if not restored:
                    after_path = self.out / f"crowded-{scale}x-first-field-after-panel.png"
                    image.save(after_path)
                    field_return["captures"] = [{"file": path.name, "sha256": digest(path)}
                                                for path in (baseline_path, after_path)]
            if interaction == FIELD:
                self.button("", "release B")
                if not phase and settled and restored:
                    result["restoration_lcd_frames"] = self.frame - start
                    try:
                        result["restored"] = self.capture_loaded(f"crowded-{scale}x-restored")
                        result["restored_layer_proof"] = witness.prove(image, witness.read_display(self), None)
                        self.no_order_effect(before, topology, "restore loaded field")
                        require(self.view().camera == view.camera, "closing the site panel changed camera origin")
                    except AssertionError as error:
                        result["restoration_error"] = str(error)
                    break
        self.button("", "release B after loaded panel probe")
        return result

    def await_stable_panel_baseline(self, scale):
        previous = None
        for _ in range(DIAGNOSTIC_FRAMES):
            self.frame_advance(render=True)
            if self.settled_view(scale) and workload(self.previous, self.view())["coframed"]:
                identity = self.view().tick, self.pixel_hash()
                if identity == previous:
                    return
                previous = identity
            else:
                previous = None
        raise AssertionError(f"{scale}× loaded panel never reached two matching LCD frames at one tick")


def marker_at(replay, view, site):
    size = view.scale * 8
    x, y = site[0] * size - view.camera_x, site[1] * size - view.camera_y
    if not (0 <= x <= FIELD_WIDTH - size and 0 <= y <= FIELD_HEIGHT - size):
        return False
    if view.scale == 3:
        return replay.detail_reticle(view.camera, site) == 4
    return cursor_visible(replay.boy.screen.image.convert("RGB"), *site, view.camera_y // 8)


def native_obj_ink(replay):
    objects = {}
    for _, x, y, tile, flags in replay.oam()[0]:
        address = 0x8000 + 16 * tile
        pattern = replay.boy.memory[(flags >> 3) & 1, address:address + 16]
        objects[x, y, tile, flags] = {(x + dx, y + dy) for dy in range(8) for dx in range(8)
                                       if tile_shade(pattern, flags, dx, dy)}
    return objects


def tile_shade(pattern, attributes, x, y):
    row = 7 - y if attributes & 0x40 else y
    shift = x if attributes & 0x20 else 7 - x
    low, high = pattern[row * 2:row * 2 + 2]
    return ((low >> shift) & 1) | (((high >> shift) & 1) << 1)


def inside(rectangle, x, y):
    return rectangle is not None and rectangle[0] <= x < rectangle[2] and rectangle[1] <= y < rectangle[3]


@dataclass(frozen=True)
class PanelSprite:
    slot: int
    x: int
    y: int
    tile: int
    attributes: int
    pattern: bytes

    @property
    def identity(self):
        return self.x, self.y, self.attributes, self.pattern

    def intersects(self, panel):
        return (panel is not None and self.x < panel[2] and self.x + 8 > panel[0] and
                self.y < panel[3] and self.y + 8 > panel[1])


@dataclass(frozen=True)
class PanelDisplay:
    registers: tuple
    field: tuple
    hud: tuple
    sprites: tuple


class PanelPixelWitness:
    """Reconstruct changed pixels from the exact cartridge's underground CGB layers."""

    def __init__(self, replay, baseline, view):
        require(view.camera_y >= 8 * view.scale * 5,
                "panel witness uses mine palettes below the raster-painted sky")
        self.baseline = baseline
        self.before = self.read_display(replay)
        self.bg_colors = lcd_palette(replay)
        obj_palette = replay.rom_span("_mine_obj_palettes", 64)
        colors = [int.from_bytes(obj_palette[i:i + 2], "little") for i in range(0, len(obj_palette), 2)]
        self.obj_colors = [tuple(((color >> shift) & 31) * 8 for shift in (0, 5, 10)) for color in colors]

    @staticmethod
    def read_display(replay):
        memory = replay.boy.memory
        lcdc = memory[0xFF40]
        require(lcdc & 0x80 and not lcdc & 4, "panel witness requires an active LCD and 8×8 objects")
        registers = tuple(memory[address] for address in (0xFF40, 0xFF43, 0xFF42, 0xFF4A, 0xFF4B, 0xFF6C))
        patterns = {}

        def pattern(bank, address):
            if (bank, address) not in patterns:
                patterns[bank, address] = bytes(memory[bank, address:address + 16])
            return patterns[bank, address]

        def tiles(rows, top):
            entries = []
            for row in range(rows):
                if top == 0:
                    ids, attrs = (replay.panel_map(0, row, 20, bank) for bank in (0, 1))
                else:
                    ids, attrs = (replay.hud_span(row, 0, 20, bank) for bank in (0, 1))
                for tile, attr in zip(ids, attrs):
                    signed_id = tile if tile < 128 else tile - 256
                    address = (0x8000 + 16 * tile) if lcdc & 0x10 else (0x9000 + 16 * signed_id)
                    entries.append((tile, attr, pattern((attr >> 3) & 1, address)))
            return tuple(entries)

        oam = memory[0xFE00:0xFEA0]
        sprites = []
        for slot in range(40):
            y, x, tile, attr = oam[slot * 4:slot * 4 + 4]
            if 8 < y < 160:
                sprites.append(PanelSprite(slot, x - 8, y - 16, tile, attr,
                                           pattern((attr >> 3) & 1, 0x8000 + 16 * tile)))
        return PanelDisplay(registers, tiles(16, 0), tiles(2, FIELD_HEIGHT), tuple(sprites))

    def resolve(self, display, x, y, omit=()):
        _, attr, pattern = display.field[(y // 8) * 20 + x // 8]
        bg_shade = tile_shade(pattern, attr, x % 8, y % 8)
        bg = self.bg_colors[(attr & 7) * 4 + bg_shade]
        lcdc, *_, object_priority = display.registers
        # The PPU selects at most ten slots by Y before testing opacity or X clipping.
        candidates = [s for s in display.sprites if s not in omit and s.y <= y < s.y + 8][:10]
        if object_priority & 1:
            candidates.sort(key=lambda sprite: (sprite.x, sprite.slot))
        if lcdc & 2:
            for sprite in candidates:
                if sprite.x <= x < sprite.x + 8:
                    shade = tile_shade(sprite.pattern, sprite.attributes, x - sprite.x, y - sprite.y)
                    if shade:
                        if lcdc & 1 and bg_shade and (attr | sprite.attributes) & 0x80:
                            break
                        return self.obj_colors[(sprite.attributes & 7) * 4 + shade], sprite, shade
        return bg, None, bg_shade

    def prove(self, image, display, panel, difference=None, pending_panel=None):
        if difference is None:
            difference = ImageChops.difference(self.baseline, image)
        outside_tiles = [index for index, pair in enumerate(zip(self.before.field, display.field))
                         if pair[0] != pair[1] and not inside(panel, index % 20 * 8, index // 20 * 8)]
        staged = [index for index in outside_tiles
                  if inside(pending_panel, index % 20 * 8, index // 20 * 8) and
                  (display.field[index][1] & PANEL_TILE_MASK) == PANEL_TILE_MASK]
        unexpected_tiles = sorted(set(outside_tiles) - set(staged))
        result = {"pass": False, "outside_changed_tiles": unexpected_tiles,
                  "next_phase_tiles_staged": staged, "fringe": []}
        if self.before.registers != display.registers:
            result["failure"] = "LCD camera, window or priority registers changed"
        elif (self.before.hud != display.hud or
              self.baseline.crop(HUD_PIXEL_BOUNDS).tobytes() != image.crop(HUD_PIXEL_BOUNDS).tobytes()):
            result["failure"] = "HUD map, pattern or RGB pixels changed"
        elif unexpected_tiles:
            result["failure"] = "outside BG tile, palette attributes or pattern changed"
        else:
            if staged:
                # The next reveal can stage map bytes before the earlier raster is returned by PyBoy.
                # Those pixels must still match the earlier scanout and only the next panel may dirty them.
                field = list(display.field)
                for index in staged:
                    field[index] = self.before.field[index]
                display = replace(display, field=tuple(field))
            changed = difference.getbbox()
            current = {sprite.identity for sprite in display.sprites}
            masked = {sprite for sprite in self.before.sprites if sprite.intersects(panel) and
                      sprite.identity not in current}
            pixels = difference.load()
            if changed:
                x0, y0, x1, y1 = changed
                for y in range(y0, y1):
                    for x in range(x0, x1):
                        if inside(panel, x, y) or not any(pixels[x, y]):
                            continue
                        old, old_sprite, _ = self.resolve(self.before, x, y)
                        expected, beneath, shade = self.resolve(self.before, x, y, masked)
                        actual, current_sprite, _ = self.resolve(display, x, y)
                        same_layer = (beneath is None and current_sprite is None or
                                      beneath is not None and current_sprite is not None and
                                      beneath.identity == current_sprite.identity)
                        if (old_sprite not in masked or old != self.baseline.getpixel((x, y)) or
                                not same_layer or actual != expected or image.getpixel((x, y)) != expected):
                            result.update(failure="outside pixel is not the reconstructed masked OBJ substrate",
                                          rejected_pixel=[x, y])
                            return result
                        tile, attr, _ = display.field[(y // 8) * 20 + x // 8]
                        result["fringe"].append({
                            "pixel": [x, y], "before": old, "after": actual,
                            "masked_obj": {"slot": old_sprite.slot, "tile": old_sprite.tile,
                                           "screen": [old_sprite.x, old_sprite.y], "attr": old_sprite.attributes},
                            "substrate": {"layer": "BG" if beneath is None else "OBJ", "shade": shade,
                                          "tile": tile if beneath is None else beneath.tile,
                                          "attr": attr if beneath is None else beneath.attributes},
                        })
            result["pass"] = True
        return result

    def negative_fixtures(self, out, name, image, display, panel, accepted, pending_panel):
        tests = {"unrelated_field": (0, 0), "fixed_hud": (0, FIELD_HEIGHT)}
        if accepted["fringe"]:
            tests["wrong_fringe_substrate"] = tuple(accepted["fringe"][0]["pixel"])
        results = {}
        for test, position in tests.items():
            mutated = image.copy()
            r, g, b = image.getpixel(position)
            rgb = (r ^ 8, g, b)
            mutated.putpixel(position, rgb)
            proof = self.prove(mutated, display, panel, pending_panel=pending_panel)
            path = out / f"{name}-panel-negative-{test}.png"
            mutated.save(path)
            results[test] = {"rejected": not proof["pass"], "reason": proof.get("failure"),
                             "position": position, "original": (r, g, b), "mutated": rgb,
                             "capture": {"file": path.name, "sha256": digest(path)}}
        return results


def cursor_pixel_witness(replay):
    view = replay.view()
    if view.scale == 1:
        return lambda camera, site: cursor_visible(
            replay.boy.screen.image.convert("RGB"), *site, camera[1] // 8)
    x0, y0, _, _ = view.cursor_bounds
    expected = {(x0 + x, y0 + y) for x in (0, 16) for y in (0, 16)}
    corners = [tuple(sprite[1:]) for sprite in replay.oam()[0] if sprite[0] < 4]
    require({sprite[:2] for sprite in corners} == expected,
            "reserved cursor stamps are missing from the settled timing checkpoint")
    objects = native_obj_ink(replay)
    image = replay.boy.screen.image.convert("RGB")
    marks = [(x - x0, y - y0, image.getpixel((x, y))) for corner in corners for x, y in sorted(objects[corner])]
    require(len(marks) >= 4 and replay.detail_reticle(view.camera, view.site) == 4,
            "checkpoint reticle does not contain four visible corner stamps")

    def marker(camera, site):
        visible = replay.boy.screen.image.convert("RGB")
        x, y = (24 * col - origin for col, origin in zip(site, camera))
        return (0 <= x <= FIELD_WIDTH - 24 and 0 <= y <= FIELD_HEIGHT - 24 and
                all(visible.getpixel((x + dx, y + dy)) == color for dx, dy, color in marks))

    def lean(camera, site, dx, dy, baseline):
        x, y = (24 * col - origin for col, origin in zip(site, camera))
        delta_x, delta_y = x - x0, y - y0
        stamps = {}
        for corner in corners:
            corner_x, corner_y = corner[:2]
            stamps[corner_x + delta_x, corner_y + delta_y] = {
                (px + delta_x, py + delta_y): image.getpixel((px, py)) for px, py in objects[corner]
            }
        current = replay.boy.screen.image.convert("RGB")
        if not reticle_lean_matches(current, baseline, stamps, dx, dy):
            return None
        return current, stamps

    marker.lean = lean
    return marker


def reticle_intent_evidence(replay, phase, baseline, current, stamps, dx, dy, earlier_pixels_changed):
    label = f"{replay.case}-intent"
    if earlier_pixels_changed:
        label += "-after-refresh"
    path = replay.out / f"{label}.png"
    if path.exists():
        return None
    before_path = replay.out / f"{label}-before.png"
    baseline.save(before_path)
    current.save(path)
    footprint = {(x, y) for x, y in stamps}
    unrelated = next(point for point in ((0, 0), (159, 0), (0, 127), (159, 127))
                     if all(abs(point[0] - x) > 12 or abs(point[1] - y) > 12 for x, y in footprint))
    negatives = {
        "no_directional_response": not reticle_lean_matches(baseline, baseline, stamps, dx, dy),
        "wrong_direction": not reticle_lean_matches(current, baseline, stamps, -dx, -dy),
    }
    for name, position in (("unrelated_pixel", unrelated), ("fixed_hud_pixel", (0, FIELD_HEIGHT))):
        altered = current.copy()
        red, green, blue = altered.getpixel(position)
        altered.putpixel(position, (red ^ 8, green, blue))
        negatives[name] = not reticle_lean_matches(altered, baseline, stamps, dx, dy)
    require(all(negatives.values()), f"directional reticle witness accepted a negative case: {negatives}")
    return {"phase": phase, "source_frame": replay.frame - 1, "frame": replay.frame,
            "pixels_changed_before_intent": earlier_pixels_changed, "direction": (dx, dy),
            "captures": [{"file": image.name, "sha256": digest(image)} for image in (before_path, path)],
            "negative_checks_rejected": negatives}


def pad_phase(replay, scale, direction, phase, max_frames, marker):
    for _ in range(phase):
        replay.frame_advance(render=True)
    before = replay.view()
    hardware = replay.registers()
    if before.scale != scale or (before.scx, before.scy) != (hardware["scx"], hardware["scy"]):
        return {"phase": phase, "unmeasured": "display was in-flight at the input boundary"}
    dx, dy = DIRECTIONS[direction]
    old, new = before.site, (before.reticle_x + dx, before.reticle_y + dy)
    require(0 <= new[0] < 20 and 0 <= new[1] < 64, f"{direction} trial is blocked by world edge")
    # The target may be off the current overview before a vertical pan.
    source_marker_complete = marker(before.camera, old)
    target_in_field = scale == 3 or before.camera_y // 8 <= new[1] < before.camera_y // 8 + 16
    if target_in_field and marker(before.camera, new):
        return {"phase": phase, "unmeasured": "destination marker was present before input",
                "source_marker_complete": source_marker_complete}
    missing_marker_capture = None
    if not source_marker_complete:
        path = replay.out / f"{replay.case}-phase-{phase}-incomplete-source-reticle.png"
        replay.boy.screen.image.save(path)
        missing_marker_capture = {"file": path.name, "sha256": digest(path)}
    target_camera = (follow_camera(before.camera, new) if scale == 3 else
                     (0, 8 * min(max(before.camera_y // 8, new[1] - 15), new[1])))
    target_scroll = tuple(value % 256 for value in target_camera)
    near_field = replay.pixel_hash((0, 0, FIELD_WIDTH, FIELD_HEIGHT))
    press_raster = replay.boy.screen.image.convert("RGB")
    source_scroll = before.scx, before.scy, 0, FIELD_HEIGHT
    source_raster = press_raster if all(tuple(row) == source_scroll
                                       for row in replay.boy.screen.tilemap_position_list[:FIELD_HEIGHT]) else None
    lean_x, lean_y = (4 * ((new > old) - (new < old)) for new, old in zip(target_camera, before.camera))
    conditions = workload(replay.previous, before)
    first = complete = release_frame = sampled_at = coherent_at = None
    first_kind = intent_evidence = None
    pressed = replay.frame
    start_pc = replay.boy.register_file.PC
    bank_register = replay.labels["__current_bank"]
    start_bank = replay.boy.memory[bank_register] if 0x4000 <= start_pc < 0x8000 else 0
    replay.boy.button_press(direction)
    view_trace = []
    moved = False
    try:
        for _ in range(max_frames):
            replay.frame_advance(render=True)
            after = replay.view()
            hardware = replay.registers()
            hardware_scroll = hardware["scx"], hardware["scy"]
            at_target = hardware_scroll == target_scroll
            visible_marker = at_target and marker(target_camera, new)
            final_marker = visible_marker and replay.settled_view(scale, new)
            moved = before.camera != after.camera
            pixels_changed = near_field != replay.pixel_hash((0, 0, FIELD_WIDTH, FIELD_HEIGHT))
            transitioned = bool(hardware["lcdc"] & 8) and hardware_scroll == (0, 16) and pixels_changed
            scroll_pixels = at_target and target_camera != before.camera and pixels_changed
            intent = None
            next_source_raster = None
            if (first is None and scale == 3 and source_marker_complete and (lean_x or lean_y) and
                    hardware_scroll == (before.scx, before.scy) and not hardware["lcdc"] & 8):
                if all(tuple(row) == source_scroll
                       for row in replay.boy.screen.tilemap_position_list[:FIELD_HEIGHT]):
                    if source_raster is not None:
                        intent = marker.lean(before.camera, old, lean_x, lean_y, source_raster)
                    # A tick already in progress at the press can update the
                    # field before the reticle leans. Compare adjacent LCD
                    # frames while the original scroll and marker still draw.
                    if intent is None and marker(before.camera, old):
                        next_source_raster = replay.boy.screen.image.convert("RGB")
            if first is None and (transitioned or scroll_pixels or visible_marker or intent):
                first = replay.frame - pressed
                if intent:
                    first_kind = "directional_reticle"
                    current, stamps = intent
                    intent_evidence = reticle_intent_evidence(
                        replay, phase, source_raster, current, stamps, lean_x, lean_y,
                        source_raster.tobytes() != press_raster.tobytes())
                elif transitioned:
                    first_kind = "field_transition"
                else:
                    first_kind = "target_reticle" if visible_marker else "target_scroll"
            source_raster = next_source_raster
            live_site = tuple(replay.read("_ui", 2))
            sampled_pad = replay.sampled_pad()
            if sampled_at is None and sampled_pad is not None and sampled_pad & PAD_BITS[direction]:
                sampled_at = replay.frame - pressed
            pc = replay.boy.register_file.PC
            bank = replay.boy.memory[bank_register] if 0x4000 <= pc < 0x8000 else 0
            serial = replay.read("_mine_view_serial", 1)[0]
            request = replay.read("_mine_zoom_request", 4)
            if (coherent_at is None and visible_marker and after.site == new and after.camera == target_camera
                    and after.scale == scale and not after.fallback_reason and serial and serial == request[3]):
                raster = replay.boy.screen.tilemap_position_list
                if all(tuple(row) == (*target_scroll, 0, FIELD_HEIGHT) for row in raster):
                    coherent_at = replay.frame - pressed
            view_trace.append({"elapsed_lcd_frames": replay.frame - pressed, "view": asdict(after),
                               "hardware_scroll": hardware_scroll, "marker": bool(final_marker),
                               "visible_marker": visible_marker, "live_site": live_site,
                               "pc": hex(pc), "bank": bank,
                               "sampled_pad": sampled_pad, "transition_pixels": bool(transitioned),
                               "pan_intent_pixels": bool(intent)})
            if final_marker and (moved or not marker(before.camera, old)):
                complete = replay.frame - pressed
                break
            if release_frame is None and live_site == new:
                replay.boy.button_release(direction)
                release_frame = replay.frame
    finally:
        if release_frame is None:
            replay.boy.button_release(direction)
            release_frame = replay.frame
    return {"phase": phase, "button": direction, "press_frame": pressed, "release_frame": release_frame,
            "press_pc": hex(start_pc), "press_bank": start_bank, "initial": asdict(before), "target": new,
            "source_marker_complete": source_marker_complete, "missing_marker_capture": missing_marker_capture,
            "sampled_lcd_frames": sampled_at,
            "coherent_display_lcd_frames": coherent_at,
            "sampled_to_first_response_lcd_frames": first - sampled_at + 1
            if first is not None and sampled_at is not None and first >= sampled_at else None,
            "sampled_to_completion_lcd_frames": complete - sampled_at + 1
            if complete is not None and sampled_at is not None and complete >= sampled_at else None,
            "first_response_lcd_frames": first, "completion_lcd_frames": complete,
            "first_response_kind": first_kind, "pan_intent_evidence": intent_evidence,
            "observed_pan": bool(complete and moved), "trace": view_trace, **conditions}


def pad_probe(replay, scale, direction, phases, max_frames, sample_transfers=False):
    checkpoint = replay.checkpoint()
    marker = cursor_pixel_witness(replay)
    samples = []
    for phase in range(1, phases + 1):
        replay.restore(checkpoint)
        samples.append(pad_phase(replay, scale, direction, phase, max_frames, marker))
    replay.restore(checkpoint)
    # PyBoy patches code for hooks. Measure timing with unpatched code, then repeat the
    # longest crowded pan once to collect actual VRAM writes and hardware sprite usage.
    coframed = [sample for sample in samples if sample.get("coframed")]
    if sample_transfers and coframed:
        worst = [max(coframed, key=lambda row: row[metric] or max_frames + 1)
                 for metric in ("completion_lcd_frames", "first_response_lcd_frames")]
        case = replay.case
        for selected in {trial["phase"]: trial for trial in worst}.values():
            replay.case = f"{case}-probe-phase-{selected['phase']}"
            replay.register_breakpoints()
            replay.stack_probe_active = True
            try:
                observed = pad_phase(replay, scale, direction, selected["phase"], max_frames, marker)
            finally:
                replay.stack_probe_active = False
                replay.deregister_breakpoints()
            selected["instrumented_repeat"] = {
                "case": replay.case, "first_response_lcd_frames": observed.get("first_response_lcd_frames"),
                "completion_lcd_frames": observed.get("completion_lcd_frames"),
                "coframed": observed.get("coframed"),
            }
            replay.restore(checkpoint)
        replay.case = case
    return samples


def pan_checkpoint(replay, direction):
    """Stop where the next legal step crosses the displayed camera edge."""
    dx, dy = DIRECTIONS[direction]
    for _ in range(20):
        view = replay.verify_view()
        x, y = view.site
        target = x + dx, y + dy
        require(0 <= target[0] < 20 and 0 <= target[1] < 64,
                f"cannot reach a {direction} pan from {view.site}")
        if view.scale == 3:
            if follow_camera(view.camera, target) != view.camera:
                return
        elif not view.camera_y // 8 <= target[1] < view.camera_y // 8 + 16:
            return
        replay.tap(direction, f"approach {direction} edge for crowded pan")
    raise AssertionError(f"{direction} camera edge missing")


def measured_switch(replay, scale):
    before, start = workload(replay.previous, replay.view()), len(replay.steps)
    receipt = replay.switch_zoom(scale)
    return {"loaded_at_office_entry": before,
            "first_response_lcd_frames": receipt["first_visible_response_lcd_frames"],
            "pad_timeline": [step.copy() for step in replay.steps[start:]], **receipt}


def run_scale(replay, scale, phases, pan_frames, report):
    label = f"{scale}x"
    result = report["scales"][label] = {"pad_sweeps": {}}
    replay.case = f"{label}-crowded-field"
    require(replay.render_coframed(scale), f"{label} never coframed powered defence, threat and both loaded holders")
    result["field"] = replay.capture_loaded(f"crowded-{label}-field")
    result["workload_snapshot"] = asdict(replay.previous)
    loaded = replay.checkpoint()
    pans = (("pan_up", "up"),) if scale == 1 else (("pan_right", "right"), ("pan_down", "down"))
    for name, direction in (("right", "right"), *pans):
        replay.case = f"{label}-{name}"
        pan = name.startswith("pan_")
        try:
            if pan:
                pan_checkpoint(replay, direction)
                require(replay.render_coframed(scale), f"{label} {direction} pan never coframed the loaded scene")
            result["pad_sweeps"][name] = pad_probe(replay, scale, direction, phases, pan_frames,
                                                    sample_transfers=pan)
        except AssertionError as error:
            result["pad_sweeps"][name] = []
            result.setdefault("pad_errors", {})[name] = str(error)
        finally:
            replay.button("", f"release pad after {name} sweep")
        replay.restore(loaded)
    for test in ("cadence", "panel"):
        replay.case = f"{label}-{test}"
        replay.register_breakpoints()
        replay.stack_probe_active = True
        try:
            if test == "cadence":
                result["cadence_samples"] = replay.cadence_at_scale(scale, 64)
            else:
                replay.await_stable_panel_baseline(scale)
                timeline_start = len(replay.steps)
                result["panel"] = replay.site_panel_under_load()
                result["panel"]["pad_timeline"] = [step.copy() for step in replay.steps[timeline_start:]]
        except AssertionError as error:
            result[f"{test}_error"] = str(error)
        finally:
            replay.button("", f"release pad after {test} probe")
            replay.stack_probe_active = False
            replay.deregister_breakpoints()
        replay.restore(loaded)


def summary_for_scale(result, options):
    cadence = result.get("cadence_samples", [])
    all_intervals = [row["frames"] for row in cadence if "frames" in row]
    strict = [row["frames"] for row in cadence if row.get("from_full_workload") and row["full_workload"]]
    sweeps = {}
    for name, phases in result["pad_sweeps"].items():
        measured = [sample for sample in phases if "initial" in sample]
        loaded = [sample for sample in measured if sample.get("coframed")]
        sweeps[name] = {
            "attempted": len(phases), "measured": len(measured), "coframed_on_press": len(loaded),
            "incomplete_source_marker": [sample["phase"] for sample in measured if not sample["source_marker_complete"]],
            "all_measured_response": profile([sample["first_response_lcd_frames"] for sample in measured
                                              if sample["first_response_lcd_frames"] is not None]),
            "sampled_to_first_response": profile([sample["sampled_to_first_response_lcd_frames"] for sample in loaded
                                                  if sample["sampled_to_first_response_lcd_frames"] is not None]),
            "sampled_to_settlement": profile([sample["sampled_to_completion_lcd_frames"] for sample in loaded
                                              if sample["sampled_to_completion_lcd_frames"] is not None]),
            "coherent_display": profile([sample["coherent_display_lcd_frames"] for sample in loaded
                                         if sample["coherent_display_lcd_frames"] is not None]),
            "first_response": profile([sample["first_response_lcd_frames"] for sample in loaded
                                       if sample["first_response_lcd_frames"] is not None]),
            "settlement": profile([sample["completion_lcd_frames"] for sample in loaded
                                   if sample["completion_lcd_frames"] is not None]),
            "pass": len(measured) == INPUT_PHASES and bool(loaded) and all(
                sample["source_marker_complete"] and sample["first_response_lcd_frames"] is not None and
                sample["first_response_lcd_frames"] <= INPUT_BUDGET and
                sample["completion_lcd_frames"] is not None and
                (not name.startswith("pan_") or
                 sample["observed_pan"] and sample["completion_lcd_frames"] <= options.pan_frames)
                for sample in measured),
        }
    panel = result.get("panel", {})
    samples = panel.get("samples", [])
    contained = bool(samples) and all(row["contained"] for row in samples)
    masks_verified = bool(samples) and all(row["outside_pixel_proof"]["pass"] for row in samples)
    held_layers = bool(samples) and all(row["held_tick_and_camera"] and row["hud_pixels_preserved"] and
                                        not row["palette_writes"] for row in samples)
    negatives = panel.get("negative_pixel_fixtures", {})
    negatives_rejected = {"unrelated_field", "fixed_hud"} <= negatives.keys() and all(
        row["rejected"] for row in negatives.values())
    return {
        "full_registry_cadence": profile(all_intervals),
        "simultaneous_workload_cadence": profile(strict),
        "cadence_pass": (len(strict) > 0 and all_intervals and
                         profile(strict)["p95_lcd_frames"] <= TICK_BUDGET and
                         profile(all_intervals)["p95_lcd_frames"] <= TICK_BUDGET),
        "pad_sweeps": sweeps,
        "local_threat_counts": dict(sorted(Counter(len(row["visible_threat_anchors"])
                                                for row in cadence if row["coframed"]).items())),
        "panel_pass": (bool(panel.get("panel")) and bool(panel.get("restored")) and
                       not (panel.get("panel_error") or panel.get("restoration_error")) and
                       panel.get("restored_layer_proof", {}).get("pass") and
                       panel["first_response_lcd_frames"] is not None and
                       panel["first_response_lcd_frames"] <= INPUT_BUDGET and
                       panel["complete_lcd_frames"] <= PANEL_REVEAL_BUDGET and
                       panel["restoration_lcd_frames"] <= INPUT_BUDGET and masks_verified and
                       held_layers and negatives_rejected),
        "panel_outside_pixels_preserved": contained,
        "panel_outside_changes_explained_by_obj_mask": masks_verified,
        "panel_layers_stable_at_held_tick": held_layers,
        "panel_negative_pixel_fixtures_rejected": negatives_rejected,
    }


def hardware_report(replay):
    writes_total = Counter()
    frame_totals = defaultdict(list)
    for (case, _), counts in replay.write_samples.items():
        writes_total.update(counts)
        frame_totals[case].append(sum(counts.values()))
    frames = replay.display_frames.values()
    peak_oam = max((frame["oam"] for frame in frames), default=None)
    peak_scanline = max((max(frame["scanlines"]) for frame in frames), default=None)
    static_end = max(replay.labels[f"s__{area}"] + replay.labels[f"l__{area}"]
                     for area in ("DATA", "BSS", "INITIALIZED"))
    lowest_sp = min(replay.stack_floor, replay.stack_call_floor)
    stack_bound = replay.labels.get("_mine_zoom_cache_ceiling")
    if stack_bound is not None:
        require(FIXED_BANK_END <= stack_bound < replay.labels[".STACK"], "invalid linked detail-cache ceiling")
    bank_count = replay.rom.stat().st_size // 0x4000
    return {
        "oam_peak": peak_oam, "scanline_peak": peak_scanline, "hardware_frame_samples": len(frames),
        "hud_obj_overlap_frames": [{"case": case, "frame": frame, "slots": row["hud_overlap_slots"]}
                                   for (case, frame), row in replay.display_frames.items()
                                   if row["hud_overlap_slots"]],
        "oam_pass": (bool(frames) and peak_oam <= MAX_OBJECTS and peak_scanline <= MAX_OBJECTS_PER_SCANLINE and
                     not any(row["hud_overlap_slots"] for row in frames)),
        "fixed_wram_margin_bytes": FIXED_BANK_END - static_end,
        "stack_lower_bound": hex(stack_bound) if stack_bound is not None else None,
        "lowest_observed_sp": hex(lowest_sp),
        "stack_bank_margin_bytes": lowest_sp - stack_bound if stack_bound is not None else None,
        "stack_samples": {"end_of_lcd_frame": replay.stack_samples, "execution_hooks": replay.stack_call_samples},
        "observed_committed_overlap_cells_high_water": replay.peak_committed_overlap_cells,
        "queue_observation_note": "The HAL loop counter measures overlap cells committed to VRAM. Producer queue "
                                  "occupancy prior to commitment has no stable exact-symbol readback.",
        "bg_residency": {
            "observations": len(replay.bg_cache_samples),
            "peak_occupied_slots": max((sample["resident_slots"] for sample in replay.bg_cache_samples.values()),
                                       default=None),
            "slot_count": max((sample["cache_slots"] for sample in replay.bg_cache_samples.values()), default=None),
            "note": "Resident slots include cached patterns that the next view may evict.",
        },
        "wram_pass": (bool(replay.stack_call_samples) and stack_bound is not None and
                      static_end < FIXED_BANK_END <= stack_bound < lowest_sp <= replay.labels[".STACK"]),
        "rom_banks": read_rom_layout(replay.labels, bank_count, zoom=True),
        "sampled_vram_byte_writes": [
            {"kind": kind, "bank": bank, "lcd_mode": mode, "writer": writer, "bytes": count}
            for (kind, bank, mode, writer), count in sorted(writes_total.items())
        ],
        "relief_min_active_scanline_slack": replay.relief_min_scanline_slack,
        "peak_sampled_byte_writes_per_frame": {case: max(counts) for case, counts in frame_totals.items()},
        "peak_active_frame_write_span_cpu_cycles": max(
            (end - start for start, end in replay.write_cycle_spans.values()), default=None),
        "peak_writes_on_any_scanline": max((max(writes.values()) for writes in replay.write_lines.values()),
                                           default=None),
        "vram_address_ranges": [{"kind": kind, "bank": bank, "observed_range": [hex(a) for a in bounds]}
                                for (kind, bank), bounds in sorted(replay.write_ranges.items()) if kind != "palette"],
        "vram_writes_pass": (not replay.write_errors and
                             {(kind, bank) for kind, bank, _, _ in writes_total} >=
                             {("map", 0), ("map", 1), ("pattern", 0), ("pattern", 1)}),
        "vram_errors": replay.write_errors,
        "write_breakpoints": {name: [{"bank": bank, "pc": hex(pc)} for bank, pc in (
            rom_location(address) for address in (addresses if isinstance(addresses, tuple) else (addresses,))
        )] for name, addresses in replay.write_pcs.items()},
    }


def save(replay, options, report):
    report["timing_by_scale"] = {label: summary_for_scale(result, options)
                                 for label, result in report["scales"].items()}
    report["hardware"] = hardware_report(replay)
    report["fallback"] = {"exercised": bool(replay.fallbacks), "native_observations": replay.fallbacks}
    if not replay.fallbacks:
        report["fallback"]["reason"] = "No unpresentable native request occurred during this paid pad replay."
    switches = report["switches"]
    report["verdicts"] = {
        "both_scales_coframed": len(report["scales"]) == 2 and all(
            result.get("field", {}).get("coframed") for result in report["scales"].values()),
        "first_response_and_pan": len(report["timing_by_scale"]) == 2 and all(
            len(result["pad_sweeps"]) >= (2 if label == "1x" else 3) and
            all(case["pass"] for case in result["pad_sweeps"].values())
            for label, result in report["timing_by_scale"].items()),
        "same_site_loaded_switch": len(switches) == 2 and all(
            row["loaded_at_office_entry"]["coframed"] and row["loaded_at_confirmation"]["coframed"] and
            row["before"]["reticle_x"] == row["after"]["reticle_x"] and
            row["before"]["reticle_y"] == row["after"]["reticle_y"] and row.get("same_tick_canonical_match") and
            row["first_response_lcd_frames"] is not None and row["first_response_lcd_frames"] <= INPUT_BUDGET and
            row["settled_lcd_frames"] <= options.switch_frames for row in switches),
        "loaded_cadence": len(report["timing_by_scale"]) == 2 and all(
            result["cadence_pass"] for result in report["timing_by_scale"].values()),
        "panel_and_restoration": len(report["timing_by_scale"]) == 2 and all(
            result["panel_pass"] for result in report["timing_by_scale"].values()),
        **{name: report["hardware"][name] for name in ("oam_pass", "wram_pass", "vram_writes_pass")},
    }
    report["passed"] = not report.get("failure") and all(report["verdicts"].values())
    path = replay.out / "zoom-stress-results.json"
    path.write_text(json.dumps(report, indent=2) + "\n")
    hardware = {
        "frame_samples": [{"case": case, "frame": frame, **row}
                          for (case, frame), row in replay.display_frames.items()],
        "linked_byte_writes": [{"case": case, "frame": frame, "writes": [
            [kind, bank, mode, writer, count] for (kind, bank, mode, writer), count in sorted(counts.items())
        ], "active_write_line_counts": dict(sorted(replay.write_lines.get((case, frame), {}).items())),
            "active_write_span_cycles": replay.write_cycle_spans.get((case, frame))}
            for (case, frame), counts in replay.write_samples.items()],
        "detail_bg_residency": [{"case": case, "frame": frame, **row}
                                for (case, frame), row in replay.bg_cache_samples.items()],
        "view_publications": replay.view_publications,
        "paid_setup_pad_timeline": replay.paid_setup_steps,
        "paid_setup_transactions": replay.economy,
    }
    (replay.out / "zoom-stress-raw.json").write_text(json.dumps(hardware, separators=(",", ":")) + "\n")
    print(json.dumps(report["verdicts"], indent=2))
    require(report["passed"], f"crowded native zoom work remains open. See {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--expected-noi-sha256", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--switch-frames", type=int, required=True, help="admitted mode-switch completion limit")
    parser.add_argument("--pan-frames", type=int, required=True, help="admitted pan completion limit")
    options = parser.parse_args()
    if options.switch_frames < 1 or options.pan_frames < 1:
        parser.error("completion limits must be positive")
    noi = options.rom.with_suffix(".noi")
    identity = options.expected_sha256, options.expected_noi_sha256
    require((digest(options.rom), digest(noi)) == identity, "ROM or symbol digest differs from the exact candidate")
    replay = ZoomStress(options.rom, options.out)
    replay.paid_setup_steps = []
    report = {"rom": {"file": options.rom.name, "sha256": identity[0], "noi_sha256": identity[1]},
              "probe_source_sha256": {path.name: digest(path) for path in (
                  Path(__file__), Path(getfile(ZoomReplay)), MINE / "src/art_assets.h")},
              "pyboy": version("pyboy"),
              "budgets_lcd_frames": {"response": INPUT_BUDGET, "tick_p95": TICK_BUDGET,
                                      "pan": options.pan_frames, "switch": options.switch_frames},
              "method": {"fixture": "Public pad setup buys all plant with consignment revenue. The last surface turret "
                                    "is replaced by a paid row 52 drill and freight line. After a missed crowding "
                                    "search, the fixture can pay for up to two defence repairs.",
                         "visibility": "Projected centre anchors describe local crowding. Native captures retain the "
                                       "art for review. The three live threat slots can be split across the mine.",
                         "hardware": "Stack pointer sampled at LCD frame boundaries and code hooks. OAM scanlines "
                                     "count Y-overlap for every native slot including clipped X. The VRAM totals "
                                     "count linked store probes.",
                         "timing": "Settled cartridge tick changes and rendered LCD pixel observations. The pad "
                                   "sweeps restart from an in-memory copy of the same public-play checkpoint."},
              "scales": {}, "switches": []}
    try:
        replay.enter_field()
        replay.until_tick(54)
        paid_setup(replay)
        require(open_rows(replay.topology()) == [8, 24, 40, SECOND_DEEP_ROW, BOTTOM_Y],
                "paid setup did not commission all intended freight levels")
        require(replay.previous.ui["scroll"] == BOTTOM_SCROLL, "paid setup did not preserve bottom overview")
        replay.maintain_paid_workload()
        replay.paid_setup_steps = [step.copy() for step in replay.steps]
        run_scale(replay, 1, INPUT_PHASES, DIAGNOSTIC_FRAMES, report)

        replay.case = "1x-to-3x-loaded-switch"
        replay.register_breakpoints()
        replay.stack_probe_active = True
        try:
            report["switches"].append(measured_switch(replay, 3))
        finally:
            replay.stack_probe_active = False
            replay.deregister_breakpoints()
        run_scale(replay, 3, INPUT_PHASES, DIAGNOSTIC_FRAMES, report)

        replay.case = "3x-to-1x-loaded-switch"
        replay.register_breakpoints()
        replay.stack_probe_active = True
        try:
            report["switches"].append(measured_switch(replay, 1))
            report["overview_recovery"] = replay.screen("crowded-overview-recovered",
                                                        "Overview recovered at the loaded detail site")
        finally:
            replay.stack_probe_active = False
            replay.deregister_breakpoints()
        require((digest(options.rom), digest(noi)) == identity, "candidate changed during crowded zoom qualification")
    except Exception:
        report["failure"] = traceback.format_exc()
    finally:
        replay.boy.stop(save=False)
    save(replay, options, report)


if __name__ == "__main__":
    main()
