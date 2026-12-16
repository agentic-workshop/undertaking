#!/usr/bin/env python3
"""Measure the native field under repeatable controller routes in PyBoy."""

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
import gzip
from hashlib import sha256
from importlib.metadata import version
from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO
import json
import os
from pathlib import Path
import statistics
import sys


HOURS = Path(__file__).resolve().parents[2]
MINE = HOURS.parents[1] / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay"), str(HOURS / "crowding")]
YARD = (5, 14, 1, 2, 3, 4, 6, 7, 9, 12, 13, 15, 17, 18, 19, 0)
TICK_BUDGET = 24
INPUT_BUDGET = 6


def summarize(values):
    return None if not values else dict(count=len(values), min=min(values),
                                        median=statistics.median(values), max=max(values),
                                        p95=statistics.quantiles(values, n=20, method="inclusive")[18]
                                        if len(values) > 1 else values[0])


def load_module(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Trace:
    """Sample execution and store opcodes from matching symbols and ROM bytes."""

    speech_slots = None

    def __init__(self, game, rom):
        self.game = game
        self.p = game.p
        self.m = game.m
        self.rom = rom.read_bytes()
        self.active = False
        self.hook_error = None
        self.events = defaultdict(list)
        self.writes = Counter()
        self.write_lines = Counter()
        self.issue = None
        self.frames = []
        self.names = {}
        self.writers = {}
        for name in ("_game_frame", "_hal_vsync", "_hal_pad", "_ui_input", "_sim_tick",
                     "_render_frame", "__standard_VBL_handler", "_refresh_OAM"):
            self.hook(game.s[name], name, self.event)
        for name, addr in game.s.items():
            pc = addr & 0xFFFF
            # Hook code only. PyBoy replaces the first opcode, so hooking a
            # same-prefix ROM table would change data the cartridge reads.
            banked_function = game.s.get("b" + name) == addr >> 16
            if (0 < pc < 0x8000 and addr not in self.names and
                (banked_function and name.startswith(("_zoom_", "_hal_", "_sim_", "_world_", "_hours_",
                                                      "_render_", "_ui_", "_mine_fsm_")) or
                 name in ("___sdcc_bcall_ehl", "_memcpy", "_memset", "_memcmp"))):
                self.hook(addr, name, self.sample_stack)
        self.store(".set_xy_tt", 68, "f0 41 e6 02 20 fa 7b 02 23", [(7, "map", "BC")])
        self.store(".fill_rect_wtt", 86, "f0 41 e6 02 20 fa 7c 02", [(7, "map", "BC")])
        self.store("_paint_panel_bytes", 57, "f0 41 cb 4f 20 fa 2a 12", [
            (7, "map", "DE"), (7, "overlap-tile", "DE"), (7, "overlap-attr", "DE")])
        self.store("_set_bkg_1bpp_data", 96, "f0 41 e6 02 20 fa 71 2c 70 23",
                   [(6, "pattern", "HL"), (8, "pattern", "HL")], same_match=True)
        self.store("_set_bkg_data", 68, "f0 41 e6 02 20 fa 2a 12 13", [(7, "pattern", "DE")])
        self.store("_set_bkg_palette", 42, "f0 41 e6 02 20 fa 2a e2 05", [(7, "palette", "C")])
        self.store("_set_bkg_palette_entry", 33, "f0 41 e6 02 20 fa 7d e2 7c e2",
                   [(7, "palette", "C"), (9, "palette", "C")], same_match=True)
        read = game.lens.rom_span
        self.bg_lease_capacity = int.from_bytes(read("_mine_zoom_bg_slot_count", 2), "little")
        pattern_offset = int.from_bytes(read("_mine_zoom_bg_patterns_offset", 2), "little")
        self.bg_lease_bytes = (self.bg_lease_capacity + 7) // 8
        self.bg_lease_base = game.s["_mine_zoom_cache"] + pattern_offset + 2 * self.bg_lease_capacity
        for name in ("_zoom_bg_roles", "_zoom_bg_cells", "_zoom_cell_index", "_mine_obj_palettes"):
            address = game.s.get(name)
            if address is not None:
                bank, pc = address >> 16, address & 0xFFFF
                assert bytes(self.m[bank, pc:pc + 8]) == read(name, 8), name

    def hook(self, address, name, callback):
        self.names[address] = name
        bank, pc = address >> 16, address & 0xFFFF

        def observe(_):
            try:
                callback(name)
            except Exception as error:
                self.hook_error = (name, error)
                self.active = False

        self.p.hook_register(bank, pc, observe, None)

    def store(self, label, count, signature, stores, same_match=False):
        addr = self.game.s[label]
        bank, pc = addr >> 16, addr & 0xFFFF
        file_offset = (bank - 1) * 0x4000 + pc if bank else pc
        routine = self.rom[file_offset:file_offset + count]
        code = bytes.fromhex(signature)
        matches = [i for i in range(len(routine)) if routine.startswith(code, i)]
        assert len(matches) == (1 if same_match else len(stores)), (label, matches)
        for i, (offset, kind, pair) in enumerate(stores):
            address = addr + matches[0 if same_match else i] + offset
            name = f"{label}+{address - addr}"
            self.writers[name] = kind, pair
            self.hook(address, name, self.write)

    def sample_stack(self, name):
        if not self.active:
            return
        self.samples += 1
        sp = self.p.register_file.SP
        if self.stack_min is None or sp < self.stack_min[0]:
            self.stack_min = [sp, name, self.p.frame_count, self.m[0xFF70] & 7]

    def event(self, name):
        if not self.active:
            return
        self.sample_stack(name)
        self.events[name].append([self.p.frame_count, self.p._cycles(), self.m[0xFF44]])

    def write(self, name):
        if not self.active:
            return
        self.sample_stack(name)
        kind, pair = self.writers[name]
        r = self.p.register_file
        target = {"C": 0xFF00 | r.C, "HL": r.HL, "BC": r.B << 8 | r.C,
                  "DE": r.D << 8 | r.E}[pair]
        mode = self.m[0xFF41] & 3 if self.m[0xFF40] & 128 else "off"
        bank = self.m[0xFF4F] & 1
        self.writes[f"{kind}/{bank}/{mode}"] += 1
        self.write_lines[self.m[0xFF44]] += 1
        valid = (target in (0xFF69, 0xFF6B) if kind == "palette" else
                 0x8000 <= target < 0x9800 if kind == "pattern" else 0x9800 <= target < 0xA000)
        overlap_wrong = (kind.startswith("overlap") and
                         (mode not in (1, "off") or bank != (kind == "overlap-attr")))
        if self.issue is None and (not valid or mode == 3 or overlap_wrong):
            self.issue = dict(frame=self.p.frame_count, opcode=name, kind=kind, target=hex(target),
                              line=self.m[0xFF44], mode=mode, bank=bank)

    def begin(self):
        self.samples = 0
        self.stack_min = None
        self.issue = None
        self.hook_error = None
        self.first_timing_exception = None
        self.first_full_scanline = None
        self.events.clear()
        self.writes.clear()
        self.write_lines.clear()
        self.frames.clear()
        self.active = True

    def sample_frame(self):
        if self.hook_error:
            name, error = self.hook_error
            raise RuntimeError(f"PyBoy execution hook failed at {name}") from error
        if not self.active:
            return
        self.sample_stack("LCD frame end")
        m = self.m
        lcdc = m[0xFF40]
        assert not lcdc & 4, "Object count assumes 8px OAM"
        oam = bytes(m[0xFE00:0xFEA0])
        lines = [0] * 144
        hud = 0
        for y, x in zip(oam[::4], oam[1::4]):
            # Hardware selects by Y even if X is entirely outside the display.
            for line in range(max(0, y - 16), min(144, y - 8)):
                lines[line] += 1
            hud += int(136 < y < 160 and 0 < x < 168 and bool(lcdc & 2))
        view = self.game.lens.view()
        screen = self.p.screen.tilemap_position_list[0][:2]
        settled = bool(m[self.game.s["_mine_frame_settled"]])
        lease = None
        obj_tiles = None
        speech_slots = ()
        if self.speech_slots and lcdc & 2:
            speech_slots = self.speech_slots(m, oam, view["scale"], self.p.frame_count, settled=settled)
        if settled and view["scale"] == 3:
            base, length = self.bg_lease_base, self.bg_lease_bytes
            lease = [sum(n.bit_count() for n in m[1, base + i * length:base + (i + 1) * length])
                     for i in range(2)]
            obj_tiles = sorted({tile for y, tile, attr in zip(oam[::4], oam[2::4], oam[3::4])
                                if 8 < y <= 136 and attr & 8})
            if speech_slots:
                speech_tiles = {oam[4 * slot + 2] for slot in speech_slots}
                obj_tiles = [tile for tile in obj_tiles if tile not in speech_tiles]
            assert not obj_tiles or obj_tiles[-1] < 64
        entered = dict(frame=self.p.frame_count, cycle=self.p._cycles(), lcdc=lcdc,
                       frame_stack=self.p.register_file.SP, clock=m[0xFF4D],
                       settled=settled, bg_lease_counts=lease, visible_obj_tiles=obj_tiles,
                       pad=m[self.game.s["_mine_pad_sample"]], native_site=list(m[self.game.ui:self.game.ui+2]),
                       view=view, native_scroll=list(m[0xFF42:0xFF44])[::-1], screen_scroll=list(screen),
                       oam_count=sum(8 < y < 160 for y in oam[::4]), oam_peak=max(lines), oam_hud=hud,
                       reticle_oam=list(oam[:4 if view["scale"] == 1 else 16]), writes=dict(self.writes),
                       write_lines=dict(self.write_lines))
        if speech_slots:
            entered["speech_oam_slots"] = list(speech_slots)
        self.writes.clear()
        self.write_lines.clear()
        self.frames.append(entered)
        if self.issue is None and (entered["oam_peak"] > 10 or hud):
            self.issue = dict(frame=entered["frame"], oam_peak=max(lines), hud=hud)
        if self.issue is None and self.stack_min[0] <= self.game.s["_mine_zoom_cache_ceiling"]:
            self.issue = dict(frame=entered["frame"], stack=self.stack_min)
        if self.issue is not None and self.issue.get("image") is None:
            self.game.screen("first-issue")
            self.issue["image"] = self.game.image_name("first-issue")
        sim_ticks = self.events["_sim_tick"]
        if self.first_timing_exception is None and len(sim_ticks) >= 2:
            a, b = sim_ticks[-2:]
            if b[0] - a[0] > TICK_BUDGET:
                self.game.screen("first-tick-over-24")
                self.first_timing_exception = dict(from_frame=a[0], to_frame=b[0], interval_frames=b[0]-a[0],
                                                   interval_cycles=b[1]-a[1],
                                                   image=self.game.image_name("first-tick-over-24"))
        if self.first_full_scanline is None and entered["oam_peak"] == 10:
            self.game.screen("first-full-scanline")
            self.first_full_scanline = dict(frame=entered["frame"], objects=entered["oam_count"],
                                            lines=[index for index, n in enumerate(lines) if n == 10],
                                            image=self.game.image_name("first-full-scanline"))

    def end(self):
        self.active = False
        sim = self.events["_sim_tick"]
        vblank = self.events["__standard_VBL_handler"]
        loops = self.events["_game_frame"]
        interval = lambda events, key: [b[key] - a[key] for a, b in zip(events, events[1:])]
        summary = dict(frames=len(self.frames), ticks=len(sim), tick_interval_frames=summarize(interval(sim, 0)),
                       tick_interval_cycles=summarize(interval(sim, 1)),
                       controller_interval_cycles=summarize(interval(loops, 1)),
                       vblank_interval_cycles=summarize(interval(vblank, 1)),
                       ticks_over_24_frames=sum(value > TICK_BUDGET for value in interval(sim, 0)),
                       bkg_store_counts=dict(sum((Counter(f["writes"]) for f in self.frames), Counter())),
                       peak_writes=max(sum(f["writes"].values()) for f in self.frames),
                       peak_oam=max(f["oam_count"] for f in self.frames),
                       peak_oam_per_line=max(f["oam_peak"] for f in self.frames),
                       peak_bg_lease=max((max(f["bg_lease_counts"]) for f in self.frames if f["bg_lease_counts"]),
                                         default=None), bg_lease_capacity=self.bg_lease_capacity,
                       peak_obj_tiles=max((len(f["visible_obj_tiles"]) for f in self.frames
                                           if f["visible_obj_tiles"] is not None), default=None),
                       lcd_off_frames=sum(not f["lcdc"] & 128 for f in self.frames),
                       obj_off_frames=sum(not f["lcdc"] & 2 for f in self.frames),
                       stack_low=self.stack_min,
                       stack_cache_margin=self.stack_min[0] - self.game.s["_mine_zoom_cache_ceiling"],
                       stack_samples=self.samples, first_issue=self.issue,
                       first_timing_exception=self.first_timing_exception,
                       first_full_scanline=self.first_full_scanline)
        return summary, dict(events=dict(self.events), frames=list(self.frames))


def checkpoint(game):
    game.wait(game.settled_mine, 250)
    state = BytesIO()
    game.p.save_state(state)
    return state.getvalue()


def restore(game, state):
    game.p.load_state(BytesIO(state))
    assert game.settled_mine()


def reticle_visible(game, entries):
    from replay import shade, palette
    colors = palette(game.lens.rom_span("_mine_obj_palettes", 56))
    image = game.p.screen.image.convert("RGB")
    count = 0
    for offset in range(0, len(entries), 4):
        oy, ox, tile, attr = entries[offset:offset + 4]
        x, y = ox - 8, oy - 16
        if not (0 <= x <= 152 and 0 <= y <= 120 and (attr & 7) == 5):
            return False
        address = 0x8000 + tile * 16
        ink = game.m[(attr >> 3) & 1, address:address + 16]
        for dv in range(8):
            for du in range(8):
                index = shade(ink, attr, du, dv)
                if index:
                    if image.getpixel((x + du, y + dv)) != colors[(attr & 7) * 4 + index]:
                        return False
                    count += 1
    return count > 0


def probe_action(game, buttons, axis=None, target=None, scale=None, held=12):
    """Emit one held pad action and follow its logical and LCD publications."""
    trace = game.trace_field
    start = game.p.frame_count
    old = game.lens.view()
    game.buttons.append((start, "+".join(buttons), held))
    for button in buttons:
        game.p.button(button, delay=held)
    first_input = first_motion = first_visible = first_settle = lcd_camera = None
    count = 4 if old["scale"] == 1 else 16
    baseline_oam = list(game.m[0xFE00:0xFE00 + count])
    for _ in range(180):
        game.advance(1)
        frame = trace.frames[-1]
        elapsed = frame["frame"] - start
        cam_old = [old["scx"], old["scy"]]
        if axis is not None:
            if first_input is None and frame["native_site"][axis] == target:
                first_input = elapsed
            if first_motion is None and (frame["screen_scroll"] != cam_old or
                                         frame["reticle_oam"] != baseline_oam) and first_input is not None:
                first_motion = elapsed
            if first_visible is None and first_motion and reticle_visible(game, frame["reticle_oam"]):
                first_visible = elapsed
            settled = frame["view"]["reticle"][axis] == target
        else:
            if first_input is None and frame["pad"] & 0x30 == 0x30:
                first_input = elapsed
            settled = frame["view"]["scale"] == scale
        if first_settle is None and frame["settled"] and settled:
            first_settle = elapsed
        if lcd_camera is None and first_settle is not None and frame["screen_scroll"] == [frame["view"]["scx"], frame["view"]["scy"]]:
            lcd_camera = elapsed
        if elapsed >= held and lcd_camera is not None and game.settled_mine():
            break
    else:
        game.screen("input-timeout")
        raise AssertionError((buttons, old, game.lens.view(), game.image_name("input-timeout")))
    assert axis is None or game.lens.view()["reticle"][axis] == target
    end = game.lens.view()
    return dict(buttons=buttons, queued_frame=start, held=held, before=old, after=end,
                first_ui_frame=first_input, first_oam_or_scroll_change_frame=first_motion,
                first_reticle_lcd_frame=first_visible, first_settled_frame=first_settle,
                lcd_camera_agreement_frame=lcd_camera)


def measure(game, cases, raw, name, action):
    game.case = name
    game.trace_field.begin()
    try:
        detail = action()
    finally:
        if game.trace_field.frames:
            cases[name], raw[name] = game.trace_field.end()
    cases[name].update(detail)
    summary = cases[name]
    print(f"{name}: {summary['frames']} frames, {summary['ticks']} ticks, "
          f"OAM {summary['peak_oam']}/{summary['peak_oam_per_line']}, "
          f"SP {summary['stack_low'][0]:04x}, first issue {summary['first_issue']}", flush=True)


def camera(game, start, targets, held=12):
    moves = []
    for axis, target in targets:
        delta = target - start[axis]
        assert abs(delta) == 1, (start, targets)
        button = (("left", "right"), ("up", "down"))[axis][delta > 0]
        moves.append(probe_action(game, [button], axis=axis, target=target, held=held))
        start[axis] = target
    key = "first_reticle_lcd_frame"
    late = [move for move in moves if move[key] is None or move[key] > INPUT_BUDGET]
    return dict(moves=moves, first_change_frames=summarize([move[key] for move in moves if move[key] is not None]),
                response_over_6_frames=len(late), first_late_input=late[0] if late else None,
                settle_frames=summarize([move["first_settled_frame"] for move in moves]))


def steady(game, ticks, worker_sites=(), geology_sites=()):
    from replay import LCD, depiction

    start = game.lens.view()["tick"]
    motion = []
    last_crews, previous_enemies, last_terrain = {}, {}, {}
    for tick in range(start + 1, start + ticks + 1):
        game.tick(tick)
        s = game.lens.snapshot()
        view = game.lens.view()
        lcd = LCD(game, view)
        size = view["scale"] * 8

        def fully_visible(site):
            x, y = site[0] * size - view["x"], site[1] * size - view["y"]
            return 0 <= x <= 160 - size and 0 <= y <= 128 - size

        enemies = {str(i): (e["kind"], e["x"], e["y"], e["phase"])
                   for i, e in enumerate(s.enemies) if e["hp"] and fully_visible((e["x"], e["y"]))}
        pieces = [(item[0], item[1], item[2], item[5]) for item in lcd.oam if item[5] >= 55]
        worker_patterns, terrain_patterns = {}, {}
        for sites, patterns in ((worker_sites, worker_patterns), (geology_sites, terrain_patterns)):
            for site in sites:
                if fully_visible(site):
                    cell = lcd.cell(site)
                    records = depiction(cell)
                    if sites is worker_sites and size == 24:
                        records = records[:6]  # Above the freight lane.
                    patterns[",".join(map(str, site))] = sha256(b"".join(
                        bytes([attr]) + data for attr, data in records)).hexdigest()[:16]
        changed = enemies != previous_enemies or worker_patterns != last_crews or terrain_patterns != last_terrain
        if changed:
            motion.append(dict(tick=tick, enemies=enemies, new_enemy_art=pieces,
                               machine_patterns=worker_patterns, terrain_patterns=terrain_patterns))
            if len(motion) <= 3:
                motion[-1]["image"] = capture(game, f"motion-{len(motion)}")
        previous_enemies, last_crews, last_terrain = enemies, worker_patterns, terrain_patterns
    return dict(ticks_elapsed=s.mine["tick"] - start, machine_count=len(s.machines),
                state=asdict(s), motion=motion)


def capture(game, name):
    game.advance(1)
    game.screen(name)
    return game.image_name(name)


def suite(game, cases, raw, label, start, targets, ticks=24, worker_sites=(), geology_sites=()):
    from native import CONTEXT, FIELD

    site_palette = "_menu_region" in game.s
    freeze, resume = ("a", "b") if site_palette else ("start", "start")
    game.goto(*start)
    if site_palette:
        assert game.pad(freeze) == CONTEXT and game.lens.view()["panel"] == 4
    else:
        game.pad(freeze)
    start_state = checkpoint(game)
    initial = bytes(game.m[game.sim:game.ui])
    for scale in (1, 3):
        if scale == 3:
            restore(game, start_state)
            game.p.button("a", delay=8)
            game.p.button("b", delay=8)
            game.buttons.append((game.p.frame_count, "a+b", 8))
            game.wait(lambda: game.settled_mine() and game.lens.view()["scale"] == 3, 180)
            assert bytes(game.m[game.sim:game.ui]) == initial, "Changing lenses altered the paused model"
        assert game.pad(resume) == FIELD
        scale_state = checkpoint(game)
        name = f"{label}-{scale}x"
        measure(game, cases, raw, name + "-steady", lambda: steady(game, ticks, worker_sites, geology_sites))
        cases[name + "-steady"]["image"] = capture(game, "steady")
        restore(game, scale_state)
        measure(game, cases, raw, name + "-camera", lambda: camera(game, list(start), targets))
        cases[name + "-camera"]["image"] = capture(game, "camera")
    restore(game, start_state)
    def lenses():
        before = bytes(game.m[game.sim:game.ui])
        moves = [probe_action(game, ["a", "b"], scale=scale) for scale in (3, 1)]
        assert bytes(game.m[game.sim:game.ui]) == before, "Lens chord changed the paused model"
        return dict(moves=moves)

    measure(game, cases, raw, label + "-lens-chord", lenses)
    cases[label + "-lens-chord"]["image"] = capture(game, "lens-return")
    assert game.pad(resume) == FIELD


def paid_yard(game):
    from replay import TURRET_ART, artwork, capture as cell_capture

    game.launch(seed=0x51A7)
    game.capitalize(520)
    for x in YARD:
        game.buy("TURRET", x, 4)
    game.goto(3, 4)
    shot, cells = cell_capture(game, "dense-yard-1x", [(x, 4) for x in YARD])
    styles = {str(x): dict(background_tile=cells[x, 4]["tiles"][0][0],
                           visible_turret_obj_pixels=len(artwork(cells[x, 4], TURRET_ART))) for x in YARD}
    assert len(shot["machines"]) == 19
    assert all(shot["machines"][i]["kind"] == 4 for i in range(3, 19))
    if game.hours:
        assert all(art["background_tile"] >= 128 for art in styles.values()), styles
    return dict(shot=shot, turrets=styles)


def inspect_registry(game):
    """Use the existing native LCD compositor to prove each paid machine cell."""
    from replay import capture as cell_capture, depiction
    from struct import unpack
    machines = game.lens.snapshot().machines
    sites = {(m["x"], m["y"]): m["kind"] for m in machines}
    assert len(sites) == 24
    game.goto(5, 8)
    overview, cells = cell_capture(game, "all-machine-cells-1x", sorted(sites))
    assert all(cells[p]["tiles"][0][0] >= 128 for p, kind in sites.items() if kind in (1, 4, 5))
    game.goto(3, 4)
    game.zoom()
    atlas_roles = game.lens.rom_span("_zoom_bg_roles", 243)
    turret_role = atlas_roles[168]  # BODY_PLANT_TURRET in the cartridge atlas.
    turret = tuple(word & 2047 for word in unpack("<9H", game.lens.rom_span(
        "_zoom_bg_cells", (turret_role + 1) * 18)[-18:]))
    matches, frames, differences = set(), [], {}
    cache_offset = int.from_bytes(game.lens.rom_span("_mine_zoom_bg_patterns_offset", 2), "little")
    cache = game.s["_mine_zoom_cache"] + cache_offset
    for x, y in [(0, 4), (3, 4), (6, 4), (9, 4), (12, 4), (15, 4), (19, 4), (2, 9), (4, 8), (7, 8)]:
        game.goto(x, y)
        view = game.lens.view()
        full = [(u, v) for u, v in sorted(sites) if 0 <= u * 24 - view["x"] <= 136 and
                0 <= v * 24 - view["y"] <= 104]
        shot, cells = cell_capture(game, f"all-machine-cells-3x-{x:02d}-{y:02d}", full)
        for site, cell in cells.items():
            pattern = depiction(cell)
            assert len(set(pattern)) >= 5, (site, pattern)
            if site[1] != 4 or sites[site] != 4:
                matches.add(site)
                continue
            actual = []
            for tile, attr, _ in cell["tiles"]:
                slot = tile + 94 if attr & 8 else tile - (2 if tile > 62 else 0)
                actual.append(int.from_bytes(bytes(game.m[1, cache + 2 * slot:cache + 2 * slot + 2]), "little"))
            if site[0] > 10:
                actual = [actual[i + dx] for i in (0, 3, 6) for dx in (2, 1, 0)]
            if tuple(actual) == turret:
                matches.add(site)
            else:
                differences.setdefault(f"{site[0]},{site[1]}", []).append(dict(actual=actual, image=shot["image"]))
        frames.append(shot)
    return dict(machine_cells=sorted(matches), missing_expected_body=sorted(set(sites)-matches),
                turret_reference=turret, mismatched_tile_keys=differences, overview=overview, detail=frames)


def run_dense(game, cases, raw, rom):
    yard = paid_yard(game)
    game.trace_field = Trace(game, rom)
    cases["yard-verified-equipment"] = yard
    suite(game, cases, raw, "yard", (3, 4), [(0, 4), (0, 5), (1, 5), (1, 4), (0, 4), (0, 3)])
    if not game.hours:
        return
    density = load_module("density_replay", HOURS / "density/replay.py")
    from native import BYTE_FIELDS, WORD_FIELDS, MACHINE_FIELDS, MAX_MACHINES, LAYOUT_SIZE, ENEMY_COUNT, ENEMY_FIELDS
    from playtest import E, SIZE, TABLE

    for x in range(6, 1, -1):
        game.buy("TUNNEL", x, 8)
        if x in (3, 5):
            game.buy("LAMP", x, 8)
    for x in (7, 6):
        game.buy("RAIL", x, 8)
    game.buy("DRILL", *density.SECOND_DRILL)
    for x in (6, 4, 3, 2):
        game.buy("TURRET", x, 8)
    machines = game.lens.snapshot().machines
    assert len(machines) == 24
    slots = {(m["x"], m["y"]): n for n, m in enumerate(machines)}
    game.key("b", "MINE")
    game.nav("WORKS")
    game.act("WITHDRAW")
    game.enter()
    density.move_hand(game, slots[density.GUARD], hire=True)
    density.move_hand(game, slots[density.SECOND_DRILL], hire=True)
    game.key("b", "MINE")
    game.nav("WORKS")
    game.act("DEPOSIT")
    game.act("DEPOSIT")
    game.back("MINE")
    pit = E["HOME_PIT"]
    crew = game.s["_realm"] + TABLE["Realm"]["hours"][0] + TABLE["Hours"]["crew"][0] + SIZE["HoursCrew"] * pit
    game.nav("CREWS", pit)
    game.nav("SUPPLY", pit)
    if game.read("HoursCrew", crew, "bunker") < 32:
        game.act("FUEL", pit | 4)
    cases["paid-crew-and-fuel"] = dict(bunker=game.read("HoursCrew", crew, "bunker"),
                                      posted_bytes=[game.read("HoursCrew", crew, "assigned", n) for n in range(3)],
                                      second_seam=game.m[game.s["_world_terrain_cells"] + 9 * 20 + 5])
    game.back("CREWS")
    game.back("MINE")
    game.enter()
    path = [(0, 8), (0, 9), (1, 9), (1, 8), (0, 8), (0, 7)]
    workers = (density.DRILL, density.SECOND_DRILL, density.GUARD)
    suite(game, cases, raw, "full-registry", (7, 8), path, worker_sites=workers)
    actual_work = checkpoint(game)

    # Force the simultaneous encounter only after the untouched gameplay run.
    cart = game.sim + 2 * len(WORD_FIELDS) + len(BYTE_FIELDS) + len(MACHINE_FIELDS) * MAX_MACHINES
    enemy = game.sim + LAYOUT_SIZE - ENEMY_COUNT * len(ENEMY_FIELDS)
    rivals = density.restage(game, cart, enemy, slots)
    game.m[enemy + 4] = 6
    cases["mixed-threat-fixture"] = dict(enemies=rivals, first_giant_wait=6,
                                        cart=list(game.m[cart:cart+7]))
    suite(game, cases, raw, "mixed-threats", (7, 8), path, worker_sites=workers)

    restore(game, actual_work)
    game.sink(24)
    game.goto(10, 24)
    game.until(lambda state: state.mine["wave"] >= 1 and any(e["hp"] for e in state.enemies), 245)
    suite(game, cases, raw, "natural-wave", (10, 24), [(0, 9), (0, 8), (1, 23), (0, 9), (0, 10), (1, 24)])
    restore(game, actual_work)
    cases["full-registry-visible"] = inspect_registry(game)


def run_geology(game, cases, raw, rom):
    game.launch(seed=0x51A7)
    game.capitalize(240)
    game.sink(52)
    assert game.depth() == 52
    terrain = game.s["_world_terrain_cells"]
    read = lambda x, y: game.m[terrain + y * 20 + x]
    assert read(14, 24) == 0x80 and read(14, 23) == 0xC0
    assert read(14, 25) and read(14, 53)
    cases["geology-paid-claim"] = dict(actual_depth=game.depth(), cavern=[read(14, 23), read(14, 24)],
                                       copper=read(14, 25), foxfire=read(14, 53))
    game.trace_field = Trace(game, rom)
    suite(game, cases, raw, "aquifer-cavern", (12, 24), [(0, 11), (0, 10), (1, 23), (0, 11),
                                                        (0, 12), (1, 24)],
          geology_sites=((9, 24), (14, 23), (14, 25)))
    suite(game, cases, raw, "deep-foxfire", (13, 52), [(0, 12), (0, 11), (1, 53), (1, 54),
                                                       (0, 12), (0, 13)], geology_sites=((14, 53),))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--edition", choices=("hours", "trials"), default="hours")
    parser.add_argument("--suite", choices=("typical", "dense", "geology", "all"), default="all")
    parser.add_argument("--strict", action="store_true", help="fail after recording missed timing or display limits")
    args = parser.parse_args()
    os.environ["UNDERTAKING_HOURS"] = "1" if args.edition == "hours" else "0"
    os.environ["UNDERTAKING_TRIAL"] = "1" if args.edition == "trials" else "0"
    import deep_test
    from deep_test import Deep, Lens
    from playtest import Run

    class Game(Deep):
        def __init__(self, folder):
            deep_test.ROM = args.rom
            Run.__init__(self, folder, rom=args.rom, rules=15 if args.edition == "trials" else None)
            self.lens = Lens(self)
            self.orders = []
            self.mine_views = {}
            self.case = "setup"
            self.trace_field = None

        def capture(self, _name):
            pass

        def image_name(self, suffix):
            return f"{self.case}-{suffix}.png"

        def screen(self, suffix):
            image = self.p.screen.image
            assert image.size == (160, 144)
            image.save(self.out / self.image_name(suffix))

        def settled_mine(self):
            if self.m[self.ui + 4] == 2:  # Pause uses its own panel independent of interaction.
                return (self.lens.ready() and self.lens.panel_phase() == 4 and self.lens.pad_matches("")
                        and not self.m[self.s["_mine_panel_rows_pending"]])
            return super().settled_mine()

        def advance(self, frames):
            for _ in range(frames):
                try:
                    super().advance(1)
                except AssertionError:
                    if self.trace_field and self.trace_field.active:
                        self.screen("first-advance-failure")
                    raise
                if self.trace_field:
                    self.trace_field.sample_frame()

    cases, raw, routes = {}, {}, {}
    selections = ("typical", "dense", "geology") if args.suite == "all" else (args.suite,)
    for selection in selections:
        if selection == "geology" and args.edition != "hours":
            continue
        game = Game(args.out)
        try:
            if selection == "typical":
                game.launch(seed=0x51A7)
                game.enter()
                game.trace_field = Trace(game, args.rom)
                suite(game, cases, raw, "opening", (8, 8), [(0, 9), (0, 10), (1, 9), (1, 8),
                                                            (0, 9), (0, 8)])
            elif selection == "dense":
                run_dense(game, cases, raw, args.rom)
            else:
                run_geology(game, cases, raw, args.rom)
        finally:
            routes[selection] = dict(pad=game.buttons, paid_orders=game.orders, house_orders=game.events)
            game.p.stop(save=False)
            failed = [name for name, case in cases.items() if case.get("first_issue") or
                      case.get("ticks_over_24_frames") or case.get("response_over_6_frames") or
                      case.get("missing_expected_body")]
            report = dict(edition=args.edition, pyboy=version("pyboy"), seed="51A7", timing_or_display_exceptions=failed,
                          rom_sha256=sha256(args.rom.read_bytes()).hexdigest(),
                          symbols_sha256=sha256(args.rom.with_suffix(".noi").read_bytes()).hexdigest(),
                          linked_stack_top=game.s[".STACK"], linked_zoom_cache_ceiling=game.s["_mine_zoom_cache_ceiling"],
                          fixed_wram_end=game.s["s__DATA"]+game.s["l__DATA"],
                          cases=cases, routes=routes)
            (args.out / "results.json").write_text(json.dumps(report, indent=2) + "\n")
            (args.out / "trace.json.gz").write_bytes(gzip.compress(json.dumps(raw, separators=(",", ":")).encode(), mtime=0))
    if failed:
        print("Timing or display exceptions in " + ", ".join(failed))
        if args.strict:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
