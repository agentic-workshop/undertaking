#!/usr/bin/env python3
"""Qualify zoom input and native LCD presentation on one exact cartridge."""

import argparse
from dataclasses import asdict, dataclass
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
from struct import Struct
import sys

from PIL import ImageChops

sys.dont_write_bytecode = True
from animation import lcd_palette, verify_bg_pixels, verify_panel_pixels
from native import (ACTIVE, CODEX, CONTEXT, DISPATCH, FIELD, FULLSCREEN_MODES, MINE, PANEL_PHASE_BOUNDS,
                    PANEL_TEXT_ROWS, PANEL_TEXT_TILES, PANEL_TEXT_X, PANEL_TEXT_Y, SHAFT_X, SURFACE_Y,
                    TAP_BUDGET, UI_SESSION_OFFSET, cursor_visible, digest, require)
from stress import Stress, choose_seed
from undertaking import book_page, open_pause_book, read_from_title, tap_mode
from verify_input import verify


FIELD_WIDTH, FIELD_HEIGHT = 160, 128
DETAIL_CELL = 24
DETAIL_LIMITS = (320, 1408)
PRESENTATION = Struct("<BBHHBBBBBBHBBB")
CAMERA_REGISTERS = {"lcdc": 0xFF40, "scy": 0xFF42, "scx": 0xFF43, "wy": 0xFF4A, "wx": 0xFF4B}
ICE_PALETTE = 5
FALLBACK_TEXT = {1: "DETAIL UNAVAILABLE", 2: "DETAIL STREAM TIMED OUT"}
ZOOM_MODEL = "MINE_FSM_ZOOM"
RETICLE_SLOTS = range(4)


def clamp(value, limit):
    return max(0, min(value, limit))


def centred_camera(site):
    return tuple(clamp(cell * DETAIL_CELL + 8 - extent // 2, limit)
                 for cell, extent, limit in zip(site, (FIELD_WIDTH, FIELD_HEIGHT), DETAIL_LIMITS))


def follow_camera(camera, site):
    return tuple(clamp(min(max(origin, cell * DETAIL_CELL + DETAIL_CELL - extent), cell * DETAIL_CELL), limit)
                 for origin, cell, extent, limit in zip(camera, site, (FIELD_WIDTH, FIELD_HEIGHT), DETAIL_LIMITS))


def clipped_cells(origin, extent):
    first, last = origin // DETAIL_CELL, (origin + extent - 1) // DETAIL_CELL
    edges = []
    for cell in (first, last):
        width = min((cell + 1) * DETAIL_CELL, origin + extent) - max(cell * DETAIL_CELL, origin)
        if width < DETAIL_CELL:
            edges.append({"cell": cell, "visible_pixels": width})
    return edges


def reticle_lean_matches(current, baseline, corners, dx, dy):
    """Prove only the four cursor stamps moved in the displayed direction."""
    if len(corners) != 4 or not (dx or dy):
        return False
    original, shifted = {}, {}
    for (x, y), ink in corners.items():
        if not ink:
            return False
        next_x, next_y = clamp(x + dx, FIELD_WIDTH - 8), clamp(y + dy, FIELD_HEIGHT - 8)
        original.update(ink)
        shifted.update({(px + next_x - x, py + next_y - y): color for (px, py), color in ink.items()})
    if any(baseline.getpixel(position) != color for position, color in original.items()):
        return False
    if (all(current.getpixel(position) == color for position, color in original.items()) or
            any(current.getpixel(position) != color for position, color in shifted.items())):
        return False
    difference = ImageChops.difference(baseline, current)
    bounds = difference.getbbox()
    if bounds is None:
        return False
    left, top, right, bottom = bounds
    allowed = original.keys() | shifted.keys()
    return all((x, y) in allowed or not any(difference.getpixel((x, y)))
               for y in range(top, bottom) for x in range(left, right))


@dataclass(frozen=True)
class DisplayedView:
    version: int
    scale: int
    camera_x: int
    camera_y: int
    scx: int
    scy: int
    reticle_x: int
    reticle_y: int
    window_y: int
    panel_phase: int
    tick: int
    generation: int
    fallback_reason: int
    state: int

    @property
    def camera(self):
        return self.camera_x, self.camera_y

    @property
    def site(self):
        return self.reticle_x, self.reticle_y

    @property
    def cursor_bounds(self):
        size = self.scale * 8
        x = self.reticle_x * size - self.camera_x
        y = self.reticle_y * size - self.camera_y
        return x, y, x + size, y + size


class ZoomReplay(Stress):
    def __init__(self, rom, out):
        super().__init__(rom, out)
        require(all(name in self.labels for name in ("_mine_zoom_telemetry", "_mine_zoom_state", "_mine_zoom_request",
                                                     "_mine_view_serial")),
                "candidate does not expose the zoom presentation contract")
        self.switches = []
        self.pan = []
        self.repositions = []
        self.unsettled_actions = []
        self.response_failures = []
        self.fallbacks = []
        self.zoom_model_samples = []
        self.last_zoom_sample = None
        self.last_fallback = None
        self.zoom_confirmation = False
        ice = self.rom_span("_mine_obj_palettes", 8 * (ICE_PALETTE + 1))[-8:]
        self.reticle_palette = [tuple(((shade >> shift) & 31) * 8 for shift in (0, 5, 10))
                                for shade in Struct("<4H").unpack(ice)]

    def compare(self, machine, before, after, instance="", edge_id=None):
        if (self.zoom_confirmation and machine == "MINE_FSM_INTERACTION" and
                before == DISPATCH and after == FIELD):
            edge_id = "menu_zoom"
        super().compare(machine, before, after, instance, edge_id)

    def observe_camera(self):
        # The inherited replay's queue models the overview's row offset alone.
        # Zoom captures validate both axes and the displayed request serial.
        self.pending_camera = None

    def frame_advance(self, render=False):
        super().frame_advance(render)
        if self.previous:
            self.observe_zoom_model()
        if self.ready() and self.previous and self.previous.ui["session"]:
            view = self.view()
            if not view.fallback_reason:
                self.last_fallback = None
            elif view.generation != self.last_fallback:
                self.fallbacks.append({"frame": self.frame, **asdict(view)})
                self.last_fallback = view.generation

    def observe_zoom_model(self):
        raw = {"state": self.read("_mine_zoom_state", 1)[0], "request": list(self.read("_mine_zoom_request", 4)),
               "session": self.boy.memory[self.labels["_ui"] + UI_SESSION_OFFSET]}
        previous, self.last_zoom_sample = self.last_zoom_sample, raw
        if previous is None or raw == previous:
            return
        before, after = previous["state"], raw["state"]
        request, prior_request = raw["request"], previous["request"]
        model = self.model.machines[ZOOM_MODEL]
        unchanged_request = request == prior_request
        if raw["session"] != previous["session"]:
            event = "RESET"
        elif unchanged_request:
            event = "PRESENT"
        elif request[0] != prior_request[0]:
            if after == model.states["MINE_ZOOM_PENDING_FALLBACK"].value:
                event = "FALLBACK"
            else:
                event = "REQUEST_" + ("OVERVIEW" if request[0] == 1 else "DETAIL")
        else:
            axes = ("X" if request[1] != prior_request[1] else "") + ("Y" if request[2] != prior_request[2] else "")
            event = "PAN_" + axes
        choices = [record for record in self.edge_table.get((ZOOM_MODEL, before, after), [])
                   if record[2] == model.events.get("MINE_ZOOM_" + event)]
        sample = {"frame": self.frame, "case": self.case, "before": previous, "after": raw, "event": event}
        if len(choices) == 1:
            record, = choices
            sample["edge"] = record[4]
            self.compare(ZOOM_MODEL, before, after, edge_id=record[4])
        else:
            # Multiple native transitions may occur between LCD observations.
            sample["edge"] = None
        self.zoom_model_samples.append(sample)

    def view(self):
        return DisplayedView(*PRESENTATION.unpack(bytes(self.read("_mine_zoom_telemetry", PRESENTATION.size))))

    def registers(self):
        return {name: self.boy.memory[address] for name, address in CAMERA_REGISTERS.items()}

    def site(self):
        return self.previous.ui["x"], self.previous.ui["y"]

    def verify_view(self):
        require(self.ready(), f"unsettled display at frame {self.frame}")
        view, hardware = self.view(), self.registers()
        expected_window = 0 if self.previous.ui["mode"] in FULLSCREEN_MODES else FIELD_HEIGHT
        require(view.version == 1 and view.site == self.site() and view.tick == self.previous.mine["tick"],
                f"zoom observation and canonical site/tick differ at frame {self.frame}: {view}")
        require((view.scx, view.scy, view.window_y, view.panel_phase) ==
                (hardware["scx"], hardware["scy"], hardware["wy"], self.panel_phase()) and
                hardware["wx"] == 7 and view.window_y == expected_window,
                f"zoom observation and LCD registers or panel differ at frame {self.frame}: {view}, {hardware}")
        require(hardware["lcdc"] & 0xE0 == 0xE0, f"LCD or fixed window disabled at frame {self.frame}")
        if expected_window == 0:
            require(view.scale == 0 and view.panel_phase == 0, "full-screen view retained a field panel")
            return view
        request_serial = self.read("_mine_zoom_request", 4)[3]
        require(request_serial and self.read("_mine_view_serial", 1)[0] == request_serial,
                f"field observation precedes the current VBlank latch at frame {self.frame}")
        require(view.scale in (1, 3) and view.scx == view.camera_x % 256 and view.scy == view.camera_y % 256,
                f"invalid projected field camera at frame {self.frame}: {view}")
        expected_state = "MINE_ZOOM_OVERVIEW" if view.scale == 1 else "MINE_ZOOM_DETAIL"
        require(view.state == self.model.machines[ZOOM_MODEL].states[expected_state].value ==
                self.read("_mine_zoom_state", 1)[0], f"view shares a frame with a different zoom FSM state: {view}")
        require(not hardware["lcdc"] & 8, f"settled field still uses the transition tilemap at frame {self.frame}")
        if view.scale == 1:
            require(view.camera == (0, self.previous.ui["scroll"] * 8), "overview offset differs from readback")
        else:
            require(all(position % 8 == 0 and 0 <= position <= limit
                        for position, limit in zip(view.camera, DETAIL_LIMITS)),
                    f"detail camera escaped the projected field: {view}")
        x0, y0, x1, y1 = view.cursor_bounds
        require(0 <= x0 < x1 <= FIELD_WIDTH and 0 <= y0 < y1 <= FIELD_HEIGHT,
                f"selected logical cell clipped at frame {self.frame}: {view}")
        return view

    def enter_field(self):
        state = super().enter_field()
        require(self.verify_view().scale == 1, "new game did not start in the overview")
        return state

    def panel_map(self, x, y, count=1, bank=0):
        if not count:
            return []
        hardware = self.registers()
        row = (hardware["scy"] // 8 + y) & 31
        address = 0x9800 + row * 32
        column = (hardware["scx"] // 8 + x) & 31
        first = min(count, 32 - column)
        tiles = list(self.boy.memory[bank, address + column:address + column + first])
        if first < count:
            tiles.extend(self.boy.memory[bank, address:address + count - first])
        return tiles

    def button(self, button, action):
        held = tuple(button) if isinstance(button, tuple) else ((button,) if button else ())
        previous = tuple(self.held) if self.held else ()
        if held == previous:
            return
        if self.steps:
            self.steps[-1]["frames"] = self.frame - self.steps[-1]["frame"]
        for key in previous:
            if key not in held:
                self.boy.button_release(key)
        for key in held:
            if key not in previous:
                self.boy.button_press(key)
        if held:
            self.last_button = held[0]
            self.continuous_idle = False
        self.held = held
        self.steps.append({"frame": self.frame, "held": list(held), "action": action})

    def render_settled(self, minimum_frames=2):
        for offset in range(1, 161):
            self.frame_advance(render=True)
            if offset >= minimum_frames and self.ready():
                return
        raise AssertionError(f"LCD capture did not settle at frame {self.frame}")

    def action_samples(self, button, action, complete, limit=160, target=None):
        require(self.ready() and not self.held, f"{action} requires settled pad input")
        self.render_settled()
        start = self.frame
        before = self.view()
        hud = self.pixel_hash((0, FIELD_HEIGHT, FIELD_WIDTH, 144))
        first_image = self.pixel_hash()
        if target:
            baseline = self.boy.screen.image.convert("RGB")
            corners = self.detail_reticle_ink(before.camera, before.site)
            lean_x, lean_y = (4 * ((new > old) - (new < old)) for new, old in zip(target[:2], before.camera))
        samples = []
        sampled_input = None
        self.button(button, action)
        for _ in range(limit):
            self.frame_advance(render=True)
            hardware, view = self.registers(), self.view()
            sample = {"frames": self.frame - start, "ready": bool(self.ready()), **hardware, "view": asdict(view),
                      "request": list(self.read("_mine_zoom_request", 4)),
                      "latched_serial": self.read("_mine_view_serial", 1)[0],
                      "framebuffer_changed": self.pixel_hash() != first_image,
                      "hud_pixels_changed": self.pixel_hash((0, FIELD_HEIGHT, FIELD_WIDTH, 144)) != hud}
            if self.pad_sample is not None:
                sample["sampled_pad"] = self.boy.memory[self.pad_sample]
                if sampled_input is None and self.pad_matches(button):
                    sampled_input = sample["frames"]
                    self.button("", "release sampled " + action)
            sample["transition_visible"] = bool(hardware["lcdc"] & 8 and not sample["latched_serial"] and
                                                sample["framebuffer_changed"])
            target_camera = target is not None and (hardware["scx"], hardware["scy"]) == (
                target[0] % 256, target[1] % 256)
            if target_camera:
                sample["target_reticle_corners"] = self.detail_reticle(target[:2], target[2:])
            if (target and not hardware["lcdc"] & 8 and not sample["latched_serial"] and
                    (hardware["scx"], hardware["scy"]) == (before.scx, before.scy)):
                sample["pan_intent_pixels"] = reticle_lean_matches(
                    self.boy.screen.image.convert("RGB"), baseline, corners, lean_x, lean_y)
            if sample["ready"] and complete(view):
                if view.fallback_reason:
                    sample["field_presented"] = view.scale == 1
                elif view.scale == 3 and not view.panel_phase:
                    sample["field_presented"] = self.detail_reticle(view.camera, view.site) == 4
                elif view.scale == 1 and not view.panel_phase:
                    image = self.boy.screen.image.convert("RGB")
                    sample["field_presented"] = cursor_visible(image, *view.site, view.camera_y // 8)
            samples.append(sample)
            require(hardware["wx"] == 7 and hardware["wy"] == FIELD_HEIGHT,
                    f"fixed gauges moved during {action}: {sample}")
            if sample.get("field_presented"):
                self.button("", "release " + action)
                self.settle()
                if not view.fallback_reason:
                    self.settle_panel(self.frame_advance)
                after = self.verify_view()
                visible = next((item for item in samples if item["transition_visible"] or item.get("pan_intent_pixels")
                                or (item.get("target_reticle_corners") if target else item["framebuffer_changed"])),
                               None)
                first_response = visible["frames"] if visible else None
                first_kind = None
                if visible:
                    if visible.get("pan_intent_pixels"):
                        first_kind = "directional_reticle"
                    elif visible["transition_visible"]:
                        first_kind = "field_transition"
                    else:
                        first_kind = "target_reticle" if target else "panel_or_view_change"
                display_latched = next((item["frames"] for item in samples
                                       if item["latched_serial"] == sample["latched_serial"] and
                                       (item["scx"], item["scy"]) == (after.scx, after.scy)), None)
                return {"action": action, "start_frame": start, "before": asdict(before), "after": asdict(after),
                        "settled_lcd_frames": sample["frames"], "first_visible_response_lcd_frames": first_response,
                        "first_response_kind": first_kind,
                        "display_latched_lcd_frames": display_latched,
                        "sampled_input_lcd_frames": sampled_input,
                        "lcd_frames_from_sample_to_response": (first_response - sampled_input
                                                               if first_response and sampled_input else None),
                        "samples": samples}
        self.button("", "release timed-out " + action)
        self.unsettled_actions.append({"action": action, "start_frame": start, "before": asdict(before),
                                       "samples": samples})
        raise AssertionError(f"{action} did not settle within {limit} LCD frames: {samples[-3:]}")

    def switch_zoom(self, scale):
        before = self.verify_view()
        require(scale in (1, 3) and before.scale == 4 - scale, f"invalid switch from {before.scale} to {scale}")
        self.open_panel("select", DISPATCH, "open Mine Office for zoom")
        self.tap("up", "focus Return to Surface by its existing shortcut")
        self.tap("down", "focus the following Mine Office zoom action")
        label = f"ZOOM TO {scale}X"
        marked = self.focused_menu_rows()
        require(len(marked) == 1 and self.read_menu(marked[0]) == label,
                f"Mine Office did not offer {label}: {self.menu_text()}")
        prior, topology = self.previous, self.topology()
        self.zoom_confirmation = True
        try:
            receipt = self.action_samples("a", label, lambda view: self.previous.ui["interaction"] == FIELD and
                                          (view.scale == scale or view.fallback_reason))
        finally:
            self.zoom_confirmation = False
        self.switches.append(receipt)
        self.check_first_response(receipt)
        after = self.verify_view()
        require(after.site == before.site, f"{label} changed the selected logical site")
        if prior.mine["tick"] == self.previous.mine["tick"]:
            self.no_order_effect(prior, topology, label)
            receipt["same_tick_canonical_match"] = True
            require(not any(sample["hud_pixels_changed"] for sample in receipt["samples"]),
                    f"unchanged fixed gauge data changed on the LCD during {label}")
        if after.fallback_reason:
            require(after.scale == 1, f"{label} settled a rejected request outside the overview")
            receipt["fallback_acknowledgement"] = self.fallback_notice(after.fallback_reason)
            return receipt
        require(after.scale == scale and after.generation != before.generation, f"{label} did not publish a new view")
        if scale == 3:
            require(after.camera == centred_camera(before.site), f"{label} did not refocus: {after}")
        else:
            old_offset = prior.ui["scroll"]
            row = clamp(min(max(old_offset, before.site[1] - 15), before.site[1]), 48)
            require(after.camera == (0, row * 8), f"{label} did not recover the nearest overview: {after}")
        return receipt

    def fallback_notice(self, reason):
        require(reason in FALLBACK_TEXT, f"cartridge reported an unknown fallback reason {reason}")
        text = ["OVERVIEW RESTORED", FALLBACK_TEXT[reason], "1X AT THE SAME SITE"]
        for _ in range(16):
            self.frame_advance(render=True)
            if not self.ready() or self.panel_phase() != 4:
                continue
            rows = [line for line in self.menu_text() if line]
            require(rows == text, f"fallback acknowledgement did not identify the same-site overview: {rows}")
            self.mark(f"fallback-{self.frame}", "Detail request rejected, overview restored at the same site")
            return rows
        raise AssertionError(f"fallback reason {reason} never produced its visible acknowledgement")

    def measure_pan(self, buttons, site):
        before = self.verify_view()
        target = follow_camera(before.camera, site)
        require(before.scale == 3 and site != before.site and target != before.camera,
                "measured pan must move the detail camera")
        action = "pan " + "+".join(buttons)
        result = self.action_samples(buttons, action, lambda view: view.site == site and view.camera == target,
                                     target=target + site)
        self.pan.append(result)
        self.check_first_response(result)
        return result

    def measure_pending_input(self):
        before = self.verify_view()
        require(before.scale == 1, "pending input trial must start in the overview")
        requested_site = before.site[0] + 1, before.site[1]
        self.open_panel("select", DISPATCH, "open Mine Office for pending input trial")
        self.tap("up", "focus Return to Surface")
        self.tap("down", "focus Zoom to 3X")
        require(self.read_menu(self.focused_menu_rows()[0]) == "ZOOM TO 3X", "pending trial chose the wrong order")
        self.zoom_confirmation = True
        self.button("a", "request 3X for pending input trial")
        released_request, pressed, direction_sent = False, False, False
        sampled_pending_a = False
        movement = None
        frames = []
        for _ in range(160):
            self.frame_advance(render=True)
            scale, _, _, serial = self.read("_mine_zoom_request", 4)
            latched = self.read("_mine_view_serial", 1)[0]
            site = tuple(self.read("_ui", 2))
            frames.append({"frame": self.frame, "scale": scale, "requested": serial, "latched": latched,
                           "site": site, "ready": bool(self.ready()), "held": list(self.held)})
            if scale == 3 and not released_request:
                self.button("", "release the 3X request")
                released_request = True
                continue
            if scale == 3 and not latched and not pressed and self.pad_matches(""):
                self.button("a", "tap site A while the scale is still pending")
                pressed = True
                continue
            if pressed and not direction_sent and (latched or self.pad_matches("a")):
                sampled_pending_a = self.pad_sample is not None and self.pad_matches("a") and not latched
                self.button("right", "request the adjacent logical site during the view change")
                direction_sent = True
                continue
            if direction_sent and self.held and site != before.site:
                movement = {"frame": self.frame, "site": site, "requested": serial, "latched": latched}
                self.button("", "release at the next canonical site")
            if scale == 3 and latched == serial and self.ready() and (movement or not direction_sent):
                break
        self.button("", "release pending input trial")
        self.settle()
        self.settle_panel(self.frame_advance)
        self.zoom_confirmation = False
        after = self.verify_view()
        require(after.scale == 3 and self.previous.ui["interaction"] == FIELD,
                "pending field A opened a site order or lost the detail request")
        if direction_sent:
            require(movement is not None, "the held direction was never sampled during or after the scale change")
            require(after.site == requested_site,
                    "the held direction did not resolve to the next logical site")
        else:
            require(after.site == before.site, "immediate switch moved the retained logical site")
        return {"site_a_sent_while_pending": pressed, "site_a_sampled_while_pending": sampled_pending_a,
                "direction_sent_during_switch": direction_sent,
                "direction_observed": movement, "superseded": len({row["requested"] for row in frames
                                                                    if row["scale"] == 3}) > 1,
                "before": asdict(before), "after": asdict(after), "frames": frames}

    def check_first_response(self, timing):
        response = timing["first_visible_response_lcd_frames"]
        if response is None or response > TAP_BUDGET:
            self.response_failures.append({"action": timing["action"], "start_frame": timing["start_frame"],
                                           "first_visible_response_lcd_frames": response})

    def detail_reticle_ink(self, camera, site):
        """Decode the four reserved corner stamps from the native OBJ pattern bank."""
        x0 = site[0] * DETAIL_CELL - camera[0]
        y0 = site[1] * DETAIL_CELL - camera[1]
        expected = {(x0, y0), (x0 + 16, y0), (x0, y0 + 16), (x0 + 16, y0 + 16)}
        objects, _ = self.oam()
        corners = {}
        for slot, x, y, tile, flags in objects:
            if slot not in RETICLE_SLOTS or (x, y) not in expected or (flags & 7) != ICE_PALETTE:
                continue
            bank = (flags >> 3) & 1
            pattern = self.boy.memory[bank, 0x8000 + 16 * tile:0x8010 + 16 * tile]
            ink = {}
            for dy in range(8):
                row = 7 - dy if flags & 0x40 else dy
                lo, hi = pattern[row * 2:row * 2 + 2]
                for dx in range(8):
                    shift = dx if flags & 0x20 else 7 - dx
                    shade = ((lo >> shift) & 1) + 2 * ((hi >> shift) & 1)
                    if shade:
                        ink[x + dx, y + dy] = self.reticle_palette[shade]
            corners[x, y] = ink
        return corners

    def detail_reticle(self, camera, site, panel_phase=0):
        image = self.boy.screen.image.convert("RGB")
        panel = PANEL_PHASE_BOUNDS[panel_phase]
        matching = 0
        for ink in self.detail_reticle_ink(camera, site).values():
            visible = {position: color for position, color in ink.items()
                       if not panel or not (panel[0] <= position[0] < panel[2] and panel[1] <= position[1] < panel[3])}
            if visible and all(image.getpixel(position) == color for position, color in visible.items()):
                matching += 1
        return matching

    def object_usage(self):
        memory = self.boy.memory[0xFE00:0xFEA0]
        line_counts = [0] * 144
        objects = []
        hud_intersections = []
        height = 16 if self.boy.memory[0xFF40] & 4 else 8
        for slot in range(40):
            y, x, pattern, flags = memory[4 * slot:4 * slot + 4]
            if y <= 16 - height or y >= 160:
                continue
            objects.append([slot, x - 8, y - 16, pattern, flags])
            if 0 < x < FIELD_WIDTH + 8 and y - 16 + height > FIELD_HEIGHT:
                hud_intersections.append(slot)
            for line in range(max(0, y - 16), min(144, y - 16 + height)):
                line_counts[line] += 1
        require(max(line_counts) <= 10, f"OAM scanline budget exceeded at frame {self.frame}")
        return {"active_objects": objects, "scanlines": line_counts, "hud_intersections": hud_intersections}

    def field_patterns(self, view):
        """Read the displayed map at absolute hardware tile coordinates."""
        tiles = {}
        origin_x, origin_y = (coordinate // 8 for coordinate in view.camera)
        for offset_y in range(FIELD_HEIGHT // 8):
            for offset_x in range(FIELD_WIDTH // 8):
                x, y = origin_x + offset_x, origin_y + offset_y
                address = 0x9800 + (y & 31) * 32 + (x & 31)
                index = self.boy.memory[0, address]
                attributes = self.boy.memory[1, address]
                pattern = bytes(self.compact_tile(index, (attributes >> 3) & 1))
                tiles[x, y] = (attributes & ~8, pattern)
        return tiles

    def field_pattern_identity(self, view):
        return sha256(b"".join(bytes((attributes,)) + pattern
                               for attributes, pattern in self.field_patterns(view).values())).hexdigest()

    def verify_interface_pixels(self, image, capture):
        panel_open = self.panel_phase() == 4
        if panel_open:
            capture["menu_text"] = self.menu_text()
            if not self.view().fallback_reason:
                capture["panel_pixels"] = verify_panel_pixels(self, image)
                return
        colors = lcd_palette(self)
        for row, spans in enumerate(self.hud_text_spans):
            for x, count in spans:
                verify_bg_pixels(self, image, self.hud_span(row, x, count), self.hud_span(row, x, count, 1),
                                 x, 16 + row, colors)
        if panel_open:
            for y in range(PANEL_TEXT_Y, PANEL_TEXT_Y + PANEL_TEXT_ROWS):
                tiles, attributes = (self.panel_map(PANEL_TEXT_X, y, PANEL_TEXT_TILES, bank) for bank in (0, 1))
                verify_bg_pixels(self, image, tiles, attributes, PANEL_TEXT_X, y, colors)

    def screen(self, name, title):
        start_view = self.view()
        if start_view.scale != 3 and not start_view.fallback_reason:
            capture = super().screen(name, title)
        else:
            self.render_settled()
            image = self.boy.screen.image.convert("RGB")
            require(image.size == (160, 144) and len(image.getcolors(256) or []) > 3,
                    f"blank projected LCD capture: {name}")
            path = self.out / f"{name}.png"
            image.save(path)
            objects, scanline = self.oam()
            capture = {"file": path.name, "sha256": digest(path), "title": title, "frame": self.frame,
                       "tick": self.previous.mine["tick"], "case": self.case, "camera": self.view().camera,
                       "SCY": self.boy.memory[0xFF42], "WY": self.boy.memory[0xFF4A], "WX": self.boy.memory[0xFF4B],
                       "sprites": objects, "peak_scanline_sprites": scanline, "hud_text": self.verify_hud()}
            self.verify_interface_pixels(image, capture)
            self.captures.append(capture)
        view = self.verify_view()
        capture.update(view=asdict(view), object_usage=self.object_usage(), registers=self.registers())
        if view.scale == 3:
            raster = self.boy.screen.tilemap_position_list
            positions = sorted({tuple(position) for position in raster})
            require(positions == [(view.scx, view.scy, 0, FIELD_HEIGHT)],
                    f"LCD raster mixed display generations in {name}: {positions}")
            capture["lcd_raster_positions"] = positions
            capture["clipped_metatiles"] = {"columns": clipped_cells(view.camera_x, FIELD_WIDTH),
                                            "rows": clipped_cells(view.camera_y, FIELD_HEIGHT)}
            capture["field_map_patterns_sha256"] = self.field_pattern_identity(view)
            count = self.detail_reticle(view.camera, view.site, view.panel_phase)
            capture["visible_reticle_corners"] = count
            if not view.panel_phase:
                require(count == 4, f"detail native image lacks a complete reticle at {view.site}: {name}")
        return capture

    def mark(self, name, title):
        capture = self.screen(name, title)
        self.check(title, topology=True, view=capture["view"], capture=capture["file"])
        return capture

    def move_detail(self, axis, coordinate):
        before = self.verify_view()
        index = ("x", "y").index(axis)
        negative, positive = ("left", "right") if axis == "x" else ("up", "down")
        step = 1 if coordinate > before.site[index] else -1
        button = positive if step > 0 else negative
        for _ in range(abs(coordinate - before.site[index])):
            position = before.site[index] + step
            self.tap(button, f"step detail {axis} to {position}")
            after = self.verify_view()
            site = list(before.site)
            site[index] = position
            require(after.scale == 3 and after.site == tuple(site) and
                    after.camera == follow_camera(before.camera, site),
                    f"detail camera did not minimally follow one logical {axis} step: {before}, {after}")
            before = after

    def at_limit(self, *buttons):
        before = self.verify_view()
        for button in buttons:
            self.tap(button, f"{button.upper()} at the edge of the mine")
            after = self.verify_view()
            require(before.camera == after.camera and before.site == after.site,
                    f"{button} passed a detail edge: {before}, {after}")


def pad_route(replay):
    read_from_title(replay)
    replay.tap("up", "select New Game after reading the title Codex")
    replay.tap("a", "start the default shift")
    require(replay.verify_view().scale == 1, "new shift did not start in the overview")
    replay.mark("01-overview-surface", "Overview at the settlement")

    replay.case = "detail surface and live gallery"
    replay.switch_zoom(3)
    replay.mark("02-detail-surface", "Detail at the settlement and headframe")
    replay.move_detail("y", 0)
    sky_hashes = set()
    for tick, phase in ((64, "twilight"), (128, "night"), (192, "dawn"), (256, "day-return")):
        replay.until_tick(tick)
        capture = replay.mark(f"02-{phase}", f"Detail above the settlement at {phase}")
        capture["sky_pixels_sha256"] = replay.pixel_hash((0, 0, FIELD_WIDTH, 48))
        sky_hashes.add(capture["sky_pixels_sha256"])
    require(len(sky_hashes) >= 3, "detail surface did not render distinct daylight, twilight and night pixels")
    replay.move_detail("y", 8)
    replay.move_detail("x", 8)
    replay.mark("03-detail-gallery", "Starter gallery, drill, rails, lift and gauges")
    replay.open_panel("a", CONTEXT, "open site actions at the detail selection")
    panel = replay.mark("04-detail-site-panel", "Detail site actions over the starter gallery")
    require(panel["view"]["panel_phase"] == 4, "detail site panel did not complete")
    replay.tap("b", "close site actions")
    replay.mark("05-detail-gallery-restored", "Detail field restored after B")

    replay.case = "detail camera bounds and ring seams"
    replay.move_detail("x", 0)
    replay.move_detail("y", 0)
    require(replay.view().camera == (0, 0), "detail failed to reach the top-left origin")
    replay.at_limit("left", "up")
    replay.mark("06-top-left", "Detail top and left boundaries")
    replay.move_detail("x", 16)
    replay.move_detail("y", 14)
    before = replay.verify_view()
    before_field = replay.field_patterns(before)
    pan = replay.measure_pan(("right", "down"), (17, 15))
    after = replay.verify_view()
    after_field = replay.field_patterns(after)
    require(after.camera_x > before.camera_x and after.camera_y > before.camera_y and
            after.scx < before.scx and after.scy < before.scy,
            f"diagonal pan missed one hardware BG ring wrap: {before}, {after}")
    shared = before_field.keys() & after_field.keys()
    require(len(shared) == 17 * 13 and all(before_field[cell] == after_field[cell] for cell in shared),
            "static seam tiles changed palette, flips or pattern as the ring wrapped")
    pan["matched_overlapping_static_hardware_tiles"] = len(shared)
    old_patterns = {pattern for _, pattern in before_field.values()}
    new_patterns = {pattern for _, pattern in after_field.values()}
    pan["new_visible_patterns"] = len(new_patterns - old_patterns)
    require(pan["new_visible_patterns"] <= 32, "the ordinary pan fixture exceeded its incoming pattern envelope")
    replay.mark("06a-diagonal-ring-wrap", "Detail after both hardware scroll registers wrapped")
    replay.tap("left", "reverse horizontal movement after diagonal ring wrap")
    replay.tap("up", "reverse vertical movement after diagonal ring wrap")
    replay.move_detail("x", 19)
    replay.move_detail("y", 0)
    require(replay.view().camera_x == DETAIL_LIMITS[0], "detail failed to reach the right origin")
    replay.at_limit("right", "up")
    replay.mark("07-top-right", "Detail right boundary")
    replay.move_detail("y", 63)
    require(replay.view().camera == DETAIL_LIMITS, "detail failed to reach the bottom-right origin")
    replay.at_limit("right", "down")
    replay.mark("08-bottom-right", "Detail right edge and bedrock")
    replay.move_detail("x", 0)
    require(replay.view().camera == (0, DETAIL_LIMITS[1]), "detail failed to reach the bottom-left origin")
    replay.at_limit("left", "down")
    replay.mark("09-bottom-left", "Detail left edge and bedrock")

    replay.case = "same-site switches at bedrock"
    for scale in (1, 3, 1, 3):
        replay.switch_zoom(scale)
    require(replay.site() == (0, 63), "repeated zoom requests changed the selected site")
    replay.mark("10-bedrock-after-switches", "Detail bedrock after repeated switches")
    replay.move_detail("y", 60)
    replay.switch_zoom(1)
    require(replay.verify_view().camera_y == 48 * 8, "still-visible reticle lost the overview offset")
    replay.mark("10a-overview-offset-recovered", "Overview offset retained at the moved site")
    replay.switch_zoom(3)
    replay.open_panel("select", DISPATCH, "open Mine Office at bedrock")
    replay.choose("SURFACE")
    surface_site = SHAFT_X, SURFACE_Y
    jump = replay.action_samples("a", "Return to Surface", lambda view:
                                 view.site == surface_site and view.camera == centred_camera(surface_site) and
                                 replay.previous.ui["interaction"] == FIELD)
    replay.repositions.append(jump)
    replay.check_first_response(jump)
    surface = replay.verify_view()
    require(surface.scale == 3 and surface.site == (SHAFT_X, SURFACE_Y) and
            surface.camera == centred_camera(surface.site),
            f"Return to Surface did not refocus the canonical surface site: {surface}")
    replay.mark("11-return-to-surface", "Detail Return to Surface")

    replay.case = "detail Codex round trip and restart"
    replay.open_panel("select", DISPATCH, "open Mine Office in detail")
    replay.choose("RESEARCH")
    office, focused = replay.menu_text(), replay.focused_menu_rows()
    before, world, view = replay.previous, replay.topology(), replay.verify_view()
    open_pause_book(replay)
    book_page(replay, CODEX, 1, "12-detail-pause-codex", "Pause Codex over detail")
    replay.tap("right", "page through the pause Codex in detail")
    book_page(replay, CODEX, 2)
    tap_mode(replay, "start", ACTIVE, "resume to the detail Mine Office")
    after = replay.verify_view()
    require(after.camera == view.camera and after.scale == view.scale and after.site == view.site and
            replay.menu_text() == office and replay.focused_menu_rows() == focused,
            "Codex round trip changed detail camera, mode, site, text or focus")
    replay.no_order_effect(before, world, "Codex round trip in detail")
    replay.mark("13-detail-office-restored", "Mine Office text and focus restored in detail")
    choose_seed(replay, 0xBEEF)
    require(replay.verify_view().scale == 1, "restarted shift retained detail zoom")
    replay.mark("14-restarted-overview", "Restart begins in the overview")
    replay.case = "input while projection is pending"
    pending_input = replay.measure_pending_input()
    replay.mark("15-pending-input-result", "Displayed view after input during a scale change")
    replay.switch_zoom(1)
    replay.mark("16-overview-after-detail", "Overview recovered at the final selected site")
    return pending_input


def write_report(path, report):
    path.write_text(json.dumps(report, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--expected-noi-sha256", required=True)
    parser.add_argument("--switch-budget", type=int, required=True, help="admitted full-switch limit in LCD frames")
    parser.add_argument("--pan-budget", type=int, required=True, help="admitted full-pan limit in LCD frames")
    parser.add_argument("--out", type=Path, default=MINE / "build/playtest/zoom-pad")
    args = parser.parse_args()
    require(args.switch_budget > 0 and args.pan_budget > 0, "settlement budgets must be positive LCD frame counts")
    require(digest(args.rom) == args.expected_sha256 and digest(args.rom.with_suffix(".noi")) == args.expected_noi_sha256,
            "ROM or linker symbols differ from the frozen zoom candidate")
    replay = ZoomReplay(args.rom, args.out)
    failure = None
    pending_input = None
    report_path = replay.out / "zoom-pad-results.json"
    report = {}
    try:
        pending_input = pad_route(replay)
        require(not replay.unmapped, f"unmapped native/model state edges: {replay.unmapped[:6]}")
        require(digest(replay.rom) == args.expected_sha256 and digest(replay.noi) == args.expected_noi_sha256,
                "candidate or linker symbols changed during the pad run")
        timing_failures = []
        if replay.response_failures:
            timing_failures.append(f"first response exceeded {TAP_BUDGET} LCD frames")
        if any(sample["settled_lcd_frames"] > args.switch_budget for sample in replay.switches):
            timing_failures.append(f"full switch exceeded {args.switch_budget} LCD frames")
        if any(sample["settled_lcd_frames"] > args.switch_budget for sample in replay.repositions):
            timing_failures.append(f"large reposition exceeded {args.switch_budget} LCD frames")
        if not replay.pan or any(sample["settled_lcd_frames"] > args.pan_budget for sample in replay.pan):
            timing_failures.append(f"full pan exceeded {args.pan_budget} LCD frames or was not observed")
        failure = ", ".join(timing_failures) or None
    except Exception as error:
        failure = str(error)
        raise
    finally:
        try:
            replay.save(failure)
            report.update({
                "result": "failed" if failure else "pending cold replay",
                "failure": failure, "rom_sha256": args.expected_sha256, "noi_sha256": args.expected_noi_sha256,
                "pyboy": version("pyboy"), "switches": replay.switches, "pans": replay.pan,
                "repositions": replay.repositions,
                "unsettled_actions": replay.unsettled_actions,
                "first_response_failures": replay.response_failures,
                "fallbacks_observed": replay.fallbacks,
                "exact_candidate_forced_fallback_exercised": False,
                "input_during_pending_switch": pending_input,
                "lcd_sampled_projection_transitions": replay.zoom_model_samples,
                "budgets_lcd_frames": {"first_response": TAP_BUDGET,
                                       "full_switch": args.switch_budget, "full_pan": args.pan_budget},
            })
            write_report(report_path, report)
        finally:
            replay.boy.stop(save=False)
    recording = replay.out / "native-replay.json"
    verification_path = replay.out / "independent-input-verification.json"
    try:
        checked = verify(args.rom, recording, replay_factory=lambda rom, _noi, out: ZoomReplay(rom, out))
        write_report(verification_path, checked)
    except Exception as error:
        report.update(result="failed", failure=str(error))
        write_report(report_path, report)
        raise
    report.update(result="failed" if failure else "pass", native_replay_sha256=digest(recording),
                  cold_verification_sha256=digest(verification_path))
    write_report(report_path, report)
    require(failure is None, f"{failure}. See {report_path}")
    print(f"PASS zoom pad, {len(replay.captures)} captures and {len(replay.checkpoints)} settled checkpoints")


if __name__ == "__main__":
    main()
