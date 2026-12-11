#!/usr/bin/env python3
"""Replay the ONO-040 scratch cartridge and measure its native LCD workload."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys

import numpy as np
from pyboy import PyBoy


MINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MINE / "tools/replay"))
from native import digest, p95, require, rom_location, symbols


DEFAULT_OUT = MINE.parent / "acceptance/undertaking-zoom/capacity"
WIDTH, HEIGHT, FIELD_HEIGHT = 160, 144, 128
LCD_CONTROL, LCD_STATUS, SCROLL_Y, SCROLL_X = 0xFF40, 0xFF41, 0xFF42, 0xFF43
LCD_LINE, WINDOW_Y, WINDOW_X, LCD_SPEED, VRAM_BANK = 0xFF44, 0xFF4A, 0xFF4B, 0xFF4D, 0xFF4F
FIXED_END, MAP_BASE, HUD_BASE, OAM_BASE = 0xD000, 0x9800, 0x9C00, 0xFE00
INPUT_LIMIT, TICK_LIMIT = 6, 24
MAX_OAM, MAX_SCANLINE = 40, 10

BYTE_FIELDS = ("scale", "x", "y", "cursor_x", "cursor_y", "panel", "state", "generation",
               "requested_generation", "reason", "shed", "pairs", "spans", "patterns", "shadow_end",
               "sampled_pad", "step", "overrun", "display_cursor_x", "display_cursor_y", "cart_x",
               "hot_threats", "load", "defence", "mutation")
WORD_FIELDS = ("tick", "seed", "pending", "frame")
PAD_MASKS = {"right": 1, "left": 2, "up": 4, "down": 8, "a": 16, "b": 32, "select": 64, "start": 128}
CUE_TILES = {"reticle": 64, "freight": 65, "threat_1": 66, "threat_2": 67, "threat_3": 68,
             "defence": 69, "decoration": 70, "cargo": 71}


def hash_bytes(value):
    return sha256(bytes(value)).hexdigest()


def histogram(values):
    return dict(sorted(Counter(values).items()))


def intervals(values):
    return {
        "samples": len(values), "max_lcd_frames": max(values, default=None),
        "p95_lcd_frames": p95(values), "histogram": histogram(values),
    }


def oam_usage(oam, height):
    scanlines = [0] * HEIGHT
    used = 0
    overlaps_hud = []
    for slot, (native_y, native_x, tile, attr) in enumerate(oam):
        top = int(native_y) - 16
        first, last = max(0, top), min(HEIGHT, top + height)
        if first < last:
            used += 1
            # Hardware selects slots by Y, even if their X is entirely outside the LCD.
            for y in range(first, last):
                scanlines[y] += 1
            if last > FIELD_HEIGHT and 0 < native_x < WIDTH + 8:
                overlaps_hud.append(slot)
    return used, scanlines, overlaps_hud


def camera_tiles(x, y, scale):
    """Tile rectangle and clipping at all edges in logical cell coordinates."""
    return {
        "world_tile_bounds": [x, y, x + WIDTH // 8, y + FIELD_HEIGHT // 8],
        "world_cell_bounds": [x // scale, y // scale,
                              (x + WIDTH // 8 - 1) // scale, (y + FIELD_HEIGHT // 8 - 1) // scale],
        "partial_cell_edges_tiles": [x % scale, y % scale,
                                      (-(x + WIDTH // 8)) % scale, (-(y + FIELD_HEIGHT // 8)) % scale],
        "physical_map_start": [x % 32, y % 32],
        "wrap_x": x % 32 + WIDTH // 8 > 32,
        "wrap_y": y % 32 + FIELD_HEIGHT // 8 > 32,
    }


def site(row):
    return row["cursor_x"], row["cursor_y"]


def origin(row):
    return row["x"], row["y"]


def center(selected):
    x, y = selected
    return max(0, min(40, x * 3 - 9)), max(0, min(176, y * 3 - 7))


def follow(camera, selected):
    return tuple(min(max(coordinate, 3 * cell + 3 - visible), 3 * cell)
                 for coordinate, cell, visible in zip(camera, selected, (20, 16)))


def verify_metatiles(tiles, attrs, camera, panel, world_roles):
    """Check the physical ring against each cell's independently derived 3×3 phase."""
    roles = Counter()
    panel_cells = 0
    for y, (tile_row, attr_row) in enumerate(zip(tiles, attrs), start=camera[1]):
        for x, (tile, attr) in enumerate(zip(tile_row, attr_row), start=camera[0]):
            if attr & 0x80:
                panel_cells += 1
                continue
            bank = (int(attr) >> 3) & 1
            role, phase = divmod(int(tile) - (160 if bank else 103), 9)
            require(0 <= role < (8 if bank else 16) and phase == 3 * (y % 3) + x % 3,
                    f"tile/attribute pair {int(tile)}/{int(attr):#04x} at ({x}, {y}) violates the metatile ring")
            role += 16 * bank
            require(role == world_roles[y // 3 * 20 + x // 3], f"stale role {role} at projected tile ({x}, {y})")
            roles[role] += 1
    require(bool(panel_cells) == bool(panel), "panel priority footprint and published panel state disagree")
    return dict(sorted(roles.items())), panel_cells


def rgb_palettes(raw):
    return np.array([
        [(word & 31) << 3, ((word >> 5) & 31) << 3, ((word >> 10) & 31) << 3]
        for word in np.frombuffer(raw, dtype="<u2")
    ], dtype=np.uint8).reshape(8, 4, 3)


def pattern_pixels(vram):
    pattern_bytes = vram[:, :0x1800].reshape(2, 384, 8, 2)
    bit = np.arange(7, -1, -1, dtype=np.uint8)
    return ((pattern_bytes[..., 0, None] >> bit) & 1) + 2 * ((pattern_bytes[..., 1, None] >> bit) & 1)


def projected_map(vram, camera):
    indices = ((np.arange(16) + camera[1])[:, None] % 32 * 32
               + (np.arange(20) + camera[0])[None, :] % 32) + MAP_BASE - 0x8000
    return vram[:, indices]


def render_lcd(vram, oam, palette_ram, raster, control):
    """Build the settled LCD image from both VRAM planes, palette writes and native OAM."""
    patterns = pattern_pixels(vram)
    bg_palette, obj_palette = (rgb_palettes(value) for value in palette_ram)
    y, x = np.indices((HEIGHT, WIDTH))
    scx, scy, wx, wy = np.array(raster).T[:, :, None]
    window = ((control & 0x20) != 0) & (x >= wx) & (y >= wy)
    bg_x = np.where(window, x - wx, x + scx) % 256
    bg_y = np.where(window, y - wy, y + scy) % 256
    map_offset = np.where(window, 0x1800 + (0x400 if control & 0x40 else 0),
                          0x1800 + (0x400 if control & 0x08 else 0))
    map_entry = map_offset + 32 * (bg_y // 8) + bg_x // 8
    tiles, attributes = vram[:, map_entry]
    signed_tiles = tiles.astype(np.int16) ^ 0x80
    tile = tiles if control & 0x10 else signed_tiles + 128
    row = np.where(attributes & 0x40, 7 - (bg_y % 8), bg_y % 8)
    col = np.where(attributes & 0x20, 7 - (bg_x % 8), bg_x % 8)
    bg_color = patterns[(attributes >> 3) & 1, tile, row, col]
    pixels = bg_palette[attributes & 7, bg_color]
    owners = np.full((HEIGHT, WIDTH), -1, dtype=np.int8)
    if control & 2:
        height = 16 if control & 4 else 8
        for y in range(HEIGHT):
            eligible = np.flatnonzero((oam[:, 0] <= y + 16) & (oam[:, 0] > y + 16 - height))[:MAX_SCANLINE]
            for slot in reversed(eligible):
                sy, sx, index, attr = (int(value) for value in oam[slot])
                left, top = sx - 8, sy - 16
                dy = y - top
                if attr & 0x40:
                    dy = height - 1 - dy
                if height == 16:
                    index &= 0xFE
                for dx in range(8):
                    x = left + dx
                    if not 0 <= x < WIDTH:
                        continue
                    color = patterns[(attr >> 3) & 1, index + dy // 8, dy % 8, 7 - dx if attr & 0x20 else dx]
                    obscured = (control & 1) and bg_color[y, x] and ((attr | attributes[y, x]) & 0x80)
                    if color and not obscured:
                        pixels[y, x] = obj_palette[attr & 7, color]
                        owners[y, x] = slot
    return pixels, owners


class Probe:
    def __init__(self, rom, out, instrument=True):
        self.rom = rom
        self.noi = rom.with_suffix(".noi")
        self.out = out
        self.rom_image = rom.read_bytes()
        self.identity = {"rom": rom.name, "rom_sha256": hash_bytes(self.rom_image),
                         "noi_sha256": digest(self.noi), "bytes": len(self.rom_image)}
        self.labels = symbols(self.noi)
        self.boy = PyBoy(str(rom), window="null", log_level="ERROR")
        self.boy.set_emulation_speed(0)
        self.frame = 0
        self.scenario = "boot"
        self.frames = []
        self.scanout = []
        self.taps = []
        self.actions = []
        self.captures = []
        self.transition_captures = []
        self.fast_scanout = []
        self.old_field_pairs = {}
        self.checks = {}
        self.cadence = {}
        self.hooks = {}
        self.writes = defaultdict(Counter)
        self.write_lines = defaultdict(Counter)
        self.write_spans = {}
        self.unsafe_writes = []
        self.bad_targets = []
        self.palette_ram = [bytearray(64), bytearray(64)]
        self.palette_addresses = [set(), set()]
        self.pattern_addresses = [set(), set()]
        self.present = []
        self.register_stores = []
        self.atomic_writes = defaultdict(list)
        self.stack = self.labels[".STACK"]
        self.stack_samples = 0
        self.hook_stack = self.stack
        self.hook_stack_samples = 0
        if instrument:
            self.install_hooks()

    def read(self, field, size=1):
        address = self.labels[f"_probe_{field}"]
        return int.from_bytes(bytes(self.boy.memory[address:address + size]), "little")

    def hook(self, name, callback, context=None, offset=0, opcode=None):
        bank, pc = rom_location(self.labels[name] + offset)
        if opcode is not None:
            file_offset = pc if bank == 0 else pc + (bank - 1) * 0x4000
            require(self.rom_image[file_offset] == opcode, f"unexpected instruction at {name}+{offset}")
        self.boy.hook_register(bank, pc, callback, context)
        key = name if name not in self.hooks else f"{name}+{offset:#x}"
        self.hooks[key] = {"bank": bank, "pc": hex(pc)}

    def hook_sequence(self, name, length, needle, delta, callback, context=None):
        bank, pc = rom_location(self.labels[name])
        start = pc if bank == 0 else pc + (bank - 1) * 0x4000
        routine = self.rom_image[start:start + length]
        sequence = bytes.fromhex(needle)
        require(routine.count(sequence) == 1, f"unexpected GBDK instruction sequence for {name}")
        self.hook(name, callback, context, routine.index(sequence) + delta)

    def install_hooks(self):
        self.hook("_probe_store", self.observe_de_store, "scratch", opcode=0x12)
        for suffix in ("", "2", "3", "4"):
            name = f"_probe_atomic_store{suffix}"
            if name in self.labels:
                self.hook(name, self.observe_de_store, "atomic scratch", opcode=0x12)
        self.hook("_probe_latch", self.observe_publication, "view")
        self.hook("_probe_mask", self.observe_publication, "transition")
        latch_length = self.labels["_probe_mask"] - self.labels["_probe_latch"]
        self.hook_publication_registers("_probe_latch", latch_length)
        self.hook_publication_registers("_probe_mask", 64)
        self.hook_sequence("_refresh_OAM", 12, "f0 41 e6 02 20 fa 3e c0 c3 84 ff", 8,
                           self.observe_register_store, ("OAM DMA issue", 0xFF46))
        self.hook_sequence("_probe_latch", latch_length, "cd ab 00", 3,
                           self.observe_register_store, ("OAM DMA wait complete", 0xFF46))
        for name in ("_sim_tick", "_sim_freight_tick", "_sim_threat_tick"):
            if name in self.labels:
                self.hook(name, self.sample_hook_stack)
        if "_set_bkg_data" in self.labels:
            self.hook_sequence("_set_bkg_data", 63, "f0 41 e6 02 20 fa 2a 12 13", 7,
                               self.observe_de_store, "GBDK pattern")
        if "_set_bkg_1bpp_data" in self.labels:
            needle = "f0 41 e6 02 20 fa 71 2c 70 23"
            name = "_set_bkg_1bpp_data"
            self.hook_sequence(name, 96, needle, 6, self.observe_hl_store, "GBDK 1bpp pattern")
            self.hook_sequence(name, 96, needle, 8, self.observe_hl_store, "GBDK 1bpp pattern")
        if ".set_xy_tt" in self.labels:
            self.hook_sequence(".set_xy_tt", 68, "f0 41 e6 02 20 fa 7b 02 23", 7,
                               self.observe_bc_store, "GBDK map")
        if "_set_bkg_palette" in self.labels:
            self.hook_sequence("_set_bkg_palette", 42, "f0 41 e6 02 20 fa 2a e2 05", 7,
                               self.observe_palette_store)

    def sample_hook_stack(self, _=None):
        self.hook_stack = min(self.hook_stack, self.boy.register_file.SP)
        self.hook_stack_samples += 1

    def hook_publication_registers(self, name, length):
        bank, pc = rom_location(self.labels[name])
        start = pc if bank == 0 else pc + (bank - 1) * 0x4000
        code = self.rom_image[start:start + length]
        for address in (LCD_CONTROL, SCROLL_X, SCROLL_Y):
            signature = bytes((0xE0, address & 0xFF))
            offsets = [offset for offset in range(len(code) - 1) if code[offset:offset + 2] == signature]
            for offset in offsets:
                self.hook(name, self.observe_register_store, (name, address), offset, opcode=0xE0)

    def observe_register_store(self, context):
        source, address = context
        memory = self.boy.memory
        value = self.boy.register_file.A
        self.register_stores.append({
            "frame": self.frame, "source": source, "address": hex(address), "value": value,
            "changed": value != memory[address], "lcd_on": bool(memory[LCD_CONTROL] & 0x80),
            "ly": memory[LCD_LINE], "mode": memory[LCD_STATUS] & 3, "cpu_cycles": self.boy._cycles(),
        })


    def observe_publication(self, kind):
        self.present.append({"frame": self.frame, "kind": kind, "ly": self.boy.memory[LCD_LINE],
                             "lcd_on": bool(self.boy.memory[LCD_CONTROL] & 0x80),
                             "stat_mode": self.boy.memory[LCD_STATUS] & 3, "cpu_cycles": self.boy._cycles(),
                             "requested_generation": self.read("requested_generation"),
                             "fixture": {field: self.read(field) for field in (
                                 "shed", "shadow_end", "cart_x", "hot_threats", "load", "defence")}})
        self.sample_hook_stack()

    def observe_de_store(self, context):
        reg = self.boy.register_file
        self.observe_write(context, (reg.D << 8) | reg.E)

    def observe_bc_store(self, context):
        reg = self.boy.register_file
        self.observe_write(context, (reg.B << 8) | reg.C)

    def observe_hl_store(self, context):
        self.observe_write(context, self.boy.register_file.HL)

    def observe_palette_store(self, _):
        reg = self.boy.register_file
        target = 0xFF00 | reg.C
        self.observe_write("GBDK palette", target)
        plane = (reg.C - 0x69) // 2
        if plane in (0, 1):
            address = self.boy.memory[target - 1] & 0x3F
            self.palette_ram[plane][address] = reg.A
            self.palette_addresses[plane].add(address)

    def observe_write(self, source, target):
        memory = self.boy.memory
        lcd_on = bool(memory[LCD_CONTROL] & 0x80)
        mode, ly, bank = memory[LCD_STATUS] & 3, memory[LCD_LINE], memory[VRAM_BANK] & 1
        if 0x8000 <= target < MAP_BASE:
            kind = f"pattern_bank_{bank}"
            self.pattern_addresses[bank].add(target)
        elif MAP_BASE <= target < 0xA000:
            kind = ("field" if target < HUD_BASE else "hud") + ("_attributes" if bank else "_tile_ids")
        elif target in (0xFF69, 0xFF6B):
            kind = "bg_palette" if target == 0xFF69 else "obj_palette"
        else:
            kind = "unexpected"
            self.bad_targets.append([self.frame, source, hex(target)])
        self.writes[self.frame][(kind, mode if lcd_on else "off")] += 1
        if lcd_on:
            self.write_lines[self.frame][ly] += 1
            cycles = self.boy._cycles()
            self.write_spans.setdefault(self.frame, [cycles, cycles])[1] = cycles
            if source == "atomic scratch":
                self.atomic_writes[self.frame].append((cycles, ly, mode))
            if mode == 3:
                self.unsafe_writes.append([self.frame, source, kind, hex(target), ly, mode])
        self.sample_hook_stack()

    def read_vram(self):
        # PyBoy's explicit bank view excludes the upper boundary even for a slice stop.
        memory = self.boy.memory
        return np.array([memory[bank, 0x8000:0x9FFF] + [memory[bank, 0x9FFF]] for bank in (0, 1)], dtype=np.uint8)

    def read_oam(self):
        return np.array(self.boy.memory[OAM_BASE:OAM_BASE + MAX_OAM * 4], dtype=np.uint8).reshape(MAX_OAM, 4)

    def registers(self):
        memory = self.boy.memory
        return {"lcdc": memory[LCD_CONTROL], "scx": memory[SCROLL_X], "scy": memory[SCROLL_Y],
                "wx": memory[WINDOW_X], "wy": memory[WINDOW_Y], "key1": memory[LCD_SPEED]}

    def state(self):
        readings = {field: self.read(field, width) for width, fields in ((1, BYTE_FIELDS), (2, WORD_FIELDS))
                    for field in fields}
        readings["native_frame"] = readings.pop("frame")
        return readings

    def step(self):
        self.frame += 1
        require(self.boy.tick(1, True, False), "PyBoy stopped")
        self.stack = min(self.stack, self.boy.register_file.SP)
        self.stack_samples += 1
        state = self.state()
        registers = self.registers()
        oam = self.read_oam()
        count, scanlines, overlaps = oam_usage(oam, 16 if registers["lcdc"] & 4 else 8)
        raster = self.boy.screen.tilemap_position_list
        row = {
            "frame": self.frame, "scenario": self.scenario, **state, **registers,
            "stack_pointer": self.boy.register_file.SP, "oam": count,
            "peak_scanline": max(scanlines), "hud_overlap_slots": overlaps,
            "raster_positions": sorted({tuple(position) for position in raster[:FIELD_HEIGHT]}),
            "hud_raster_positions": sorted({tuple(position) for position in raster[FIELD_HEIGHT:]}),
        }
        self.frames.append(row)
        self.scanout.append((row, self.read_vram(), oam, [bytes(plane) for plane in self.palette_ram]))
        self.scanout = self.scanout[-2:]
        if self.scenario == "fast-reversals":
            self.verify_reversal_frame(row, raster)
        return row

    def run_until(self, check, max_frames, name):
        for _ in range(max_frames):
            row = self.step()
            if check(row):
                return row
        raise AssertionError(f"{name} did not settle after {max_frames} LCD frames: {self.frames[-1]}")

    def ready(self, row):
        return (row.get("scale") in (1, 3) and row["lcdc"] & 0x80 and row["state"] == 0
                and row["generation"] == row["requested_generation"] and not row.get("pending", 0))

    def send(self, buttons, pressed):
        for button in buttons:
            self.actions.append({"after_lcd_frame": self.frame, "button": button, "pressed": pressed})
            if pressed:
                self.boy.button_press(button)
            else:
                self.boy.button_release(button)

    def screenshot(self):
        return self.boy.screen.image.convert("RGB")

    def pixels(self):
        return np.asarray(self.screenshot())

    def reticle_pixels(self, pixels):
        ys, xs = np.where(np.all(pixels == rgb_palettes(self.palette_ram[1])[4, 3], axis=2))
        corners = []
        for _, _, oam, _ in self.scanout:
            for sy, sx, tile, attr in oam:
                if tile != CUE_TILES["reticle"] or attr & 7 != 4 or sy < 9:
                    continue
                y = int(sy) - 16 + (7 if attr & 0x40 else 0)
                x = int(sx) - 8 + (7 if attr & 0x20 else 0)
                if 0 <= y < FIELD_HEIGHT and 0 <= x < WIDTH and np.any((ys == y) & (xs == x)):
                    corners.append((y, x))
        return set(corners)

    def match_scanout(self, raster, pixel_data, check):
        matches = []
        for snapshot in self.scanout:
            row, vram, oam, palette_ram = snapshot
            if not check(row):
                continue
            reconstructed, owners = render_lcd(vram, oam, palette_ram, raster, row["lcdc"])
            different = int(np.any(pixel_data != reconstructed, axis=2).sum())
            matches.append((different, row, vram, oam, palette_ram, owners))
        require(matches, "no adjacent completed memory sample matches the raster metadata")
        return min(matches, key=lambda match: match[0])

    def verify_reversal_frame(self, row, raster):
        if len(row["raster_positions"]) != 1:
            self.fast_scanout.append({"frame": row["frame"], "coherent": False, "reason": "mixed camera lines"})
            return
        scx, scy, _, _ = row["raster_positions"][0]
        valid = lambda sampled: sampled["scx"] == scx and sampled["scy"] == scy
        differences, sampled, vram, _, _, _ = self.match_scanout(raster, self.pixels(), valid)
        changed = False
        if not sampled["lcdc"] & 8:
            previous = self.old_field_pairs.setdefault(sampled["generation"], projected_map(vram, origin(sampled)))
            changed = not np.array_equal(previous, projected_map(vram, origin(sampled)))
        self.fast_scanout.append({
            "frame": row["frame"], "sampled_frame": sampled["frame"], "generation": sampled["generation"],
            "request": row["requested_generation"], "different_pixels": differences, "early_field_mutation": changed,
            "coherent": not differences and not changed,
        })

    def transition_caption(self, name, row, expected):
        """Confirm the posted caption pixels while the transition map owns the field."""
        if row["raster_positions"] != [(0, 16, 0, FIELD_HEIGHT)]:
            return False
        if any(capture["name"] == name for capture in self.transition_captures):
            return True
        starts_at = HUD_BASE - 0x8000 + 10 * 32 + 4
        raster = self.boy.screen.tilemap_position_list
        image = self.screenshot()
        different, sampled, vram, _, _, _ = self.match_scanout(raster, np.asarray(image),
                                                              lambda state: bool(state["lcdc"] & 8))
        tile_ids = vram[0, starts_at:starts_at + 12].tolist()
        if different or tile_ids != list(range(expected, expected + 12)):
            return False
        caption = image.crop((32, 64, 128, 72))
        if len(caption.getcolors() or ()) < 2:
            return False
        path = self.out / f"{name}.png"
        image.save(path)
        self.transition_captures.append({
            "name": name, "file": path.name, "png_sha256": digest(path), "pixel_sha256": hash_bytes(image.tobytes()),
            "frame": row["frame"], "scanout_memory_sample_frame": sampled["frame"], "tile_ids": tile_ids,
            "reason": row["reason"], "hud_position": [row["wx"], row["wy"]],
            "caption_pixel_sha256": hash_bytes(caption.tobytes()), "lcd_reconstructed_mismatch_pixels": different,
        })
        return True

    def capture(self, name):
        row = self.frames[-1]
        require(self.ready(row), f"{name}: capture must occur at a settled view")
        image = self.screenshot()
        require(image.size == (WIDTH, HEIGHT), f"{name}: unexpected LCD size")
        _, current_vram, current_oam, _ = self.scanout[-1]
        raster = self.boy.screen.tilemap_position_list
        camera = [row["x"], row["y"]]
        scroll = [(coordinate * 8) & 0xFF for coordinate in camera]
        require([row["scx"], row["scy"]] == scroll, f"{name}: register camera is not the published camera")
        require(all(position == [*scroll, 0, FIELD_HEIGHT] for position in raster),
                f"{name}: raster changed within the settled LCD frame")
        require((row["wx"], row["wy"]) == (7, FIELD_HEIGHT), f"{name}: HUD window moved")
        require(len(image.getcolors(256) or ()) > 4, f"{name}: native LCD frame has insufficient pixel variance")
        same_view = lambda sampled: sampled["generation"] == row["generation"] and sampled["lcdc"] == row["lcdc"]
        different, sampled, vram, oam, palette_ram, owners = self.match_scanout(raster, np.asarray(image), same_view)
        scanout_frame = sampled["frame"]
        path = self.out / f"{name}.png"
        image.save(path)
        bounds = camera_tiles(*camera, row["scale"])
        tiles, attrs = projected_map(vram, camera)
        hud = vram[:, HUD_BASE - 0x8000:HUD_BASE - 0x8000 + 64].reshape(2, 2, 32)[:, :, :20]
        count, scanlines, overlaps = oam_usage(oam, 16 if row["lcdc"] & 4 else 8)
        visible_slots = np.bincount(owners[owners >= 0], minlength=MAX_OAM)
        publications = [event for event in self.present if event["kind"] == "view"
                        and event["frame"] <= scanout_frame and event["requested_generation"] == row["generation"]]
        require(publications, f"{name}: no matching VBlank publication was recorded")
        evidence = {
            "name": name, "file": path.name, "png_sha256": digest(path), "pixel_sha256": hash_bytes(image.tobytes()),
            **row, **bounds, "lcd_reconstructed_mismatch_pixels": different, "scanout_memory_sample_frame": scanout_frame,
            "field_tile_sha256": hash_bytes(tiles), "field_attribute_sha256": hash_bytes(attrs),
            "hud_tile_and_attribute_sha256": hash_bytes(hud), "oam_sha256": hash_bytes(current_oam),
            "scanout_oam_sha256": hash_bytes(oam),
            "hud_pixel_sha256": hash_bytes(image.crop((0, FIELD_HEIGHT, WIDTH, HEIGHT)).tobytes()),
            "sky_region_pixel_sha256": hash_bytes(image.crop((0, 0, WIDTH, 24)).tobytes()),
            "bg_palette_6_rgb555": [int(word) for word in np.frombuffer(palette_ram[0][48:56], dtype="<u2")],
            "vram_sha256_by_bank": [hash_bytes(bank) for bank in current_vram],
            "scanout_vram_sha256_by_bank": [hash_bytes(bank) for bank in vram],
            "oam_slots": [{"slot": index, "x": int(sx) - 8, "y": int(sy) - 16, "tile": int(tile),
                           "attribute": int(attribute), "visible_pixels": int(visible_slots[index])}
                          for index, (sy, sx, tile, attribute) in enumerate(oam) if 8 < sy < HEIGHT + 16],
            "oam_scanlines": scanlines,
            "fixture_at_publication": publications[-1]["fixture"],
            "field_tile_pairs": [[int(tile), int(attr)] for tile, attr in sorted(set(zip(tiles.flat, attrs.flat)))],
            "field_palette_ids": sorted({int(attr) & 7 for attr in attrs.flat}),
            "hud_palette_ids": sorted({int(attr) & 7 for attr in hud[1].flat}),
        }
        evidence["visible_cue_pixels"] = {
            name: sum(slot["visible_pixels"] for slot in evidence["oam_slots"] if slot["tile"] == tile)
            for name, tile in CUE_TILES.items()
        }
        if row["scale"] == 3:
            world = self.labels["_probe_workspace"]
            roles, panel_cells = verify_metatiles(tiles, attrs, camera, row["panel"],
                                                  self.boy.memory[world:world + 20 * 64])
            evidence.update({"detail_role_tiles": roles, "panel_priority_cells": panel_cells})
        self.captures.append(evidence)
        require(count <= MAX_OAM and all(n <= MAX_SCANLINE for n in scanlines), f"{name}: OAM overflow")
        require(not overlaps, f"{name}: OBJ submitted over the HUD")
        require(different == 0, f"{name}: {different} pixels disagree with live VRAM/OAM and raster")
        return evidence

    def tap(self, name, buttons, accept, first_pixels=None, bound=100):
        self.scenario = name
        self.run_until(self.ready, bound, f"starting {name}")
        initial_state = self.frames[-1]
        initial_pixels = self.pixels()
        initial_reticle = self.reticle_pixels(initial_pixels)
        self.send(buttons, True)
        first_frame = published = sampled = None
        button_mask = sum(PAD_MASKS[button] for button in buttons)
        for elapsed in range(1, bound + 1):
            row = self.step()
            if sampled is None and (row["sampled_pad"] & button_mask) == button_mask:
                sampled = row["frame"]
                self.send(buttons, False)
            if sampled is None and elapsed == 4:
                self.send(buttons, False)
            if first_frame is None:
                current = self.pixels()
                if first_pixels is None:
                    # HUD or camera changes identify a response independently of moving freight.
                    changed = (np.any(current[FIELD_HEIGHT:] != initial_pixels[FIELD_HEIGHT:])
                               or row["raster_positions"] != initial_state["raster_positions"])
                    changed = changed and np.any(current != initial_pixels)
                else:
                    changed = first_pixels(initial_pixels, current, row, initial_reticle, initial_state)
                if changed:
                    first_frame = row["frame"]
            if self.ready(row) and accept(row, initial_state):
                if published is None:
                    published = row["frame"]
                if row["frame"] >= published + 1:
                    break
            else:
                published = None
        else:
            raise AssertionError(f"{name} failed to settle after {bound} frames: {self.frames[-1]}")
        start = initial_state["frame"]
        metrics = {
            "name": name, "buttons": list(buttons), "input_after_frame": start, "sampled_frame": sampled,
            "first_visible_frame": first_frame, "publish_frame": published, "settled_raster_frame": row["frame"],
            "first_visible_lcd_frames": first_frame - start if first_frame is not None else None,
            "from_sample_to_visible_lcd_frames": (first_frame - sampled + 1
                                                    if first_frame is not None and sampled is not None else None),
            "settle_lcd_frames": row["frame"] - start,
            "before": {key: initial_state.get(key) for key in ("scale", "x", "y", "cursor_x", "cursor_y", "generation")},
            "after": {key: row.get(key) for key in ("scale", "x", "y", "cursor_x", "cursor_y", "generation")},
        }
        self.taps.append(metrics)
        return row

    def measure_cadence(self, name, samples):
        self.scenario = name
        started = self.run_until(self.ready, 100, name)
        previous_tick = started["tick"]
        frames = []
        for _ in range((samples + 1) * 100):
            row = self.step()
            if row["tick"] == previous_tick:
                continue
            require(row["tick"] == previous_tick + 1, f"{name}: non-sequential tick readback")
            frames.append(row["frame"])
            previous_tick = row["tick"]
            if len(frames) == samples + 1:
                break
        require(len(frames) == samples + 1, f"{name}: insufficient simulation updates")
        staged = [event["fixture"] for event in self.present if event["kind"] == "view"
                  and frames[0] <= event["frame"] <= frames[-1]]
        loaded_positions = sorted({state["cart_x"] for state in staged if state["load"]})
        full = sum(bool(state["load"] and state["hot_threats"] == 3 and state["defence"]) for state in staged)
        self.cadence[name] = {**intervals([end - start for start, end in zip(frames, frames[1:])]),
                              "tick_change_lcd_frames": frames, "start_tick": started["tick"], "end_tick": previous_tick,
                              "publication_samples": len(staged), "simultaneous_load_threat_defence_samples": full,
                              "cart_positions_while_loaded": loaded_positions}


def run_scenarios(probe):
    def check(name, condition):
        probe.checks[name] = bool(condition)

    def movement_pixels(before, current, row, old_reticle, previous):
        current_reticle = probe.reticle_pixels(current)
        displayed = row["display_cursor_x"], row["display_cursor_y"]
        expected_scroll = [row["x"] * 8 % 256, row["y"] * 8 % 256, 0, FIELD_HEIGHT]
        raster_matches = row["raster_positions"] == [tuple(expected_scroll)]
        if displayed == site(previous) or not raster_matches or not current_reticle:
            return False
        return current_reticle != old_reticle or np.any(before != current)

    def move(name, buttons, dx, dy):
        def accepted(row, previous):
            x, y = site(previous)
            target = (x + dx, y + dy)
            return (site(row) == target and (row["display_cursor_x"], row["display_cursor_y"]) == target
                    and origin(row) == follow(origin(previous), target))

        return probe.tap(name, buttons, accepted, movement_pixels)

    probe.run_until(lambda row: probe.ready(row) and row["native_frame"] >= 2, 350, "boot")
    boot = probe.capture("01-overview")
    check("scratch starts at the gallery in overview", boot["scale"] == 1 and site(boot) == (10, 8))
    probe.tap("enter-detail", ("select",), lambda row, previous: row["scale"] == 3 and site(row) == site(previous)
              and origin(row) == center(site(row)),
              lambda before, current, row, *_: probe.transition_caption("17-preparing-detail", row, 46))
    crowded = probe.capture("02-detail-loaded-crowding")
    cues = crowded["visible_cue_pixels"]
    check("loaded detail renders all meaningful cues", all(cues[name] > 0 for name in
          ("reticle", "cargo", "threat_1", "threat_2", "threat_3", "defence")))
    fixture = crowded["fixture_at_publication"]
    check("crowding shed decorative entries", fixture["shed"] > 0 and fixture["hot_threats"] == 3
          and fixture["load"] > 0 and fixture["defence"] > 0)
    check("composed shared track and plant use a detailed metatile",
          any(role in crowded["detail_role_tiles"] for role in (8, 9, 10, 11)))
    probe.measure_cadence("detail_steady", 48)
    dense = probe.cadence["detail_steady"]
    check("detail cadence samples loaded freight moving under threat and defence",
          dense["simultaneous_load_threat_defence_samples"] > 0 and len(dense["cart_positions_while_loaded"]) > 1)

    probe.tap("open-panel", ("a",), lambda row, previous: row["panel"] and site(row) == site(previous),
              lambda before, current, row, *_: bool(row["panel"]) and np.any(before[40:104] != current[40:104]))
    panel = probe.capture("03-detail-panel-overlap")
    for _ in range(30):
        probe.step()
    check("the panel pauses the simulation", probe.frames[-1]["tick"] == panel["tick"])
    probe.tap("close-panel", ("a",), lambda row, previous: not row["panel"] and site(row) == site(previous),
              lambda before, current, row, *_: not row["panel"] and np.any(before[40:104] != current[40:104]))
    restored = probe.capture("04-detail-panel-restored")
    check("panel overlay restores its field entries", panel["panel_priority_cells"] > 0
          and restored["panel_priority_cells"] == 0 and origin(panel) == origin(restored))

    before = probe.capture("05-detail-before-dirty")
    probe.tap("dirty-site", ("b",), lambda row, previous: row["mutation"] != previous["mutation"]
              and row["generation"] != previous["generation"],
              lambda before, current, *_: np.any(before[:FIELD_HEIGHT] != current[:FIELD_HEIGHT]))
    dirty = probe.capture("06-detail-dirty-site")
    check("dirty cell changes the field at the same site and seed",
          site(dirty) == site(before) and dirty["seed"] == before["seed"]
          and (dirty["field_tile_sha256"], dirty["field_attribute_sha256"])
          != (before["field_tile_sha256"], before["field_attribute_sha256"]))
    probe.tap("new-seed", ("start", "b"), lambda row, previous: row["seed"] != previous["seed"]
              and site(row) == site(previous) and row["generation"] != previous["generation"],
              lambda before, current, *_: np.any(before[:FIELD_HEIGHT] != current[:FIELD_HEIGHT]))
    reseed = probe.capture("07-detail-reseed")
    check("seed change invalidates detail at the same selected site", reseed["seed"] != dirty["seed"]
          and site(reseed) == site(dirty) and reseed["field_tile_sha256"] != dirty["field_tile_sha256"])

    for x in range(11, 17):
        move(f"right-to-{x}", ("right",), 1, 0)
    horizontal = probe.capture("08-horizontal-partial-wrap")
    check("horizontal pan wraps and shows a partial column", horizontal["wrap_x"]
          and (horizontal["partial_cell_edges_tiles"][0] or horizontal["partial_cell_edges_tiles"][2]))
    for y in range(9, 15):
        move(f"down-to-{y}", ("down",), 0, 1)
    both = probe.capture("09-before-diagonal-wrap")
    check("both visible axes wrap with partial rows and columns", both["wrap_x"] and both["wrap_y"]
          and any(both["partial_cell_edges_tiles"][::2]) and any(both["partial_cell_edges_tiles"][1::2]))
    diagonal = move("diagonal-wrap", ("right", "down"), 1, 1)
    probe.capture("10-diagonal-wrap")
    check("diagonal pan crosses the physical wrap on both axes", origin(both) == (31, 29)
          and origin(diagonal) == (34, 32))

    probe.scenario = "fast-reversals"
    reversals = [("right", "down"), ("left", "up")] * 3
    accepted_reversals = []
    for ordinal, buttons in enumerate(reversals):
        mask = sum(PAD_MASKS[button] for button in buttons)
        target = (18, 16) if ordinal % 2 == 0 else (17, 15)
        probe.send(buttons, True)
        accepted = probe.run_until(lambda row: (row["sampled_pad"] & mask) == mask and site(row) == target,
                                   30, f"reversal input {ordinal + 1}")
        accepted_reversals.append({"site": target, "frame": accepted["frame"], "generation": accepted["requested_generation"],
                                   "state_when_sampled": accepted["state"]})
        probe.send(buttons, False)
        probe.run_until(lambda row: row["sampled_pad"] == 0, 30, "reversal release")
    probe.run_until(lambda row: probe.ready(row) and site(row) == (17, 15), 100, "fast reversals")
    probe.step()
    burst = probe.capture("11-fast-reversals")
    burst["accepted_reversals"] = accepted_reversals
    check("fast reversal burst resolves to the last requested site", site(burst) == (17, 15)
          and burst["generation"] != diagonal["generation"])

    probe.tap("jump-bedrock", ("start",), lambda row, _: site(row) == (19, 63) and origin(row) == center(site(row)))
    deep = probe.capture("12-jump-to-bedrock")
    check("large reposition reaches the right edge and bedrock", origin(deep) == (40, 176))
    probe.tap("forced-fallback", ("select", "b"), lambda row, previous: row["scale"] == 1
              and row["reason"] == 5 and site(row) == site(previous) and origin(row) == (0, 48),
              lambda before, current, row, *_: probe.transition_caption("18-overview-restored-caption", row, 58))
    fallback = probe.capture("13-overview-fallback")
    check("fallback restored 1× at the same site with a reason", fallback["scale"] == 1
          and site(fallback) == (19, 63) and fallback["reason"] == 5 and fallback["seed"] == reseed["seed"])

    probe.tap("reenter-detail", ("select",), lambda row, previous: row["scale"] == 3 and site(row) == site(previous))
    probe.capture("14-detail-after-fallback")
    probe.tap("jump-surface", ("start",), lambda row, _: site(row) == (0, 0) and origin(row) == (0, 0))
    surface = probe.capture("15-jump-to-surface")
    check("large reposition reaches the left edge and surface", origin(surface) == (0, 0))
    prior_palette = bytes(probe.palette_ram[0][48:56])
    phases = [surface]
    probe.scenario = "surface_day_cycle"
    for phase in range(1, 4):
        probe.run_until(lambda row: probe.ready(row) and bytes(probe.palette_ram[0][48:56]) != prior_palette,
                        110, "surface palette day phase")
        prior_palette = bytes(probe.palette_ram[0][48:56])
        probe.step()
        probe.step()
        phases.append(probe.capture(f"{18 + phase:02}-detail-surface-phase-{phase}"))
    check("four surface day phases change native palette and sky pixels",
          len({tuple(phase["bg_palette_6_rgb555"]) for phase in phases}) == 4
          and len({phase["sky_region_pixel_sha256"] for phase in phases}) == 4)
    check("top-clipped sun consumes real OAM scanline slots and remains visible", any(
        sprite["tile"] == CUE_TILES["cargo"] and sprite["y"] < 0 and sprite["visible_pixels"] > 0
        and all(phase["oam_scanlines"][line] > 0 for line in range(8 + sprite["y"]))
        for phase in phases for sprite in phase["oam_slots"]))

    probe.tap("exit-detail", ("select",), lambda row, previous: row["scale"] == 1 and site(row) == site(previous))
    probe.capture("16-overview-normal-exit")
    probe.measure_cadence("overview_steady", 28)

    probe.scenario = "panel-during-switch"
    before_switch = probe.frames[-1]
    probe.send(("select",), True)
    probe.run_until(lambda row: row["sampled_pad"] & PAD_MASKS["select"], 10, "overlap mode request")
    probe.send(("select",), False)
    old_mode = probe.run_until(lambda row: not row["sampled_pad"] and row["state"] == 2, 10, "active mode transition")
    probe.send(("a",), True)
    sampled_panel = probe.run_until(lambda row: row["sampled_pad"] & PAD_MASKS["a"], 20, "panel request in transition")
    probe.send(("a",), False)
    probe.run_until(lambda row: probe.ready(row) and row["scale"] == 3 and row["panel"], 60, "overlap settlement")
    probe.step()
    overlap = probe.capture("22-detail-panel-during-switch")
    overlap["panel_request_lcd_frame"] = sampled_panel["frame"]
    overlap["old_display_generation"] = old_mode["generation"]
    check("panel request during switch publishes with the new scale and the original site",
          sampled_panel["state"] == 2 and overlap["generation"] != old_mode["generation"]
          and site(overlap) == site(before_switch) and overlap["panel_priority_cells"] > 0)
    check("settled HUD map and gauges match at both scales and through panel and fallback",
          len({capture["hud_tile_and_attribute_sha256"] for capture in probe.captures}) == 1
          and len({capture["hud_pixel_sha256"] for capture in probe.captures}) == 1)
    captions = {capture["name"]: capture["caption_pixel_sha256"] for capture in probe.transition_captures}
    check("fallback has its own visible acknowledgement before overview settles", len(set(captions.values())) == 2)


def repeat_captures(probe):
    """Play the recorded button timeline on a second cold boot without opcode hooks."""
    replay = Probe(probe.rom, probe.out, instrument=False)
    actions = defaultdict(list)
    for action in probe.actions:
        actions[action["after_lcd_frame"]].append(action)
    captures = defaultdict(list)
    for capture in probe.captures + probe.transition_captures:
        captures[capture["frame"]].append(capture)
    results = []
    try:
        for frame in range(probe.frame):
            for action in actions[frame]:
                replay.send((action["button"],), action["pressed"])
            require(replay.boy.tick(1, True, False), "cold replay stopped")
            for capture in captures[frame + 1]:
                checks = {"framebuffer": hash_bytes(replay.screenshot().tobytes()) == capture["pixel_sha256"]}
                if "oam_sha256" in capture:
                    checks.update({
                        "oam": hash_bytes(replay.read_oam()) == capture["oam_sha256"],
                        "vram": [hash_bytes(bank) for bank in replay.read_vram()] == capture["vram_sha256_by_bank"],
                        "readback": all(capture[key] == value for key, value in (replay.registers() | replay.state()).items()),
                    })
                results.append({"name": capture["name"], "frame": frame + 1, **checks})
    finally:
        replay.boy.stop(save=False)
    return results


def compact_writes(counts):
    result = defaultdict(dict)
    for (kind, mode), count in counts.items():
        result[kind][str(mode)] = count
    return dict(result)


def write_results(probe, repeats, error):
    rows = probe.frames
    active = [row for row in rows if row["scale"] in (1, 3) and row["lcdc"] & 0x80 and row["native_frame"] >= 2]
    active_writes = {frame: sum(count for (_, mode), count in counts.items() if mode != "off")
                     for frame, counts in probe.writes.items()}
    totals = Counter()
    for counts in probe.writes.values():
        totals.update(counts)
    peak_oam = max((row["oam"] for row in active), default=0)
    peak_scanline = max((row["peak_scanline"] for row in active), default=0)
    static_end = max(probe.labels.get(f"s__{name}", 0) + probe.labels.get(f"l__{name}", 0)
                     for name in ("DATA", "INITIALIZED", "BSS"))
    stack_top = probe.labels[".STACK"]
    stack_floor = min(probe.stack, probe.hook_stack)
    overrun_events = [{"frame": row["frame"], "scenario": row["scenario"], "counter": row["overrun"]}
                      for previous, row in zip(rows, rows[1:]) if row["overrun"] != previous["overrun"]]
    late_publication_stores = [event for event in probe.register_stores if event["lcd_on"] and event["mode"] != 1
                               and (event["changed"] or event["address"] == "0xff46")]
    by_scenario = defaultdict(list)
    for row in rows:
        by_scenario[row["scenario"]].append(row)
    maximum_pending = max((row["pending"] for row in active), default=0)
    reticle_taps = [tap for tap in probe.taps if set(tap["buttons"]) <= {"left", "right", "up", "down"}]
    switch_taps = [tap for tap in probe.taps if "select" in tap["buttons"]]
    pan_taps = [tap for tap in reticle_taps if (tap["before"]["x"], tap["before"]["y"])
                != (tap["after"]["x"], tap["after"]["y"])]
    jumps = [tap for tap in probe.taps if tap["buttons"] == ["start"]]
    panel_taps = [tap for tap in probe.taps if tap["buttons"] == ["a"]]
    timing_cases = reticle_taps + switch_taps + jumps + panel_taps
    verdicts = {
        **probe.checks,
        "cold_replay_matches_with_hooks_removed": len(repeats) >= 22 and all(
            all(value for name, value in row.items() if name not in ("name", "frame")) for row in repeats),
        "frame_and_scanline_oam_limits": bool(active) and peak_oam <= MAX_OAM and peak_scanline <= MAX_SCANLINE,
        "lcd_writes_are_safe": bool(max(active_writes.values(), default=0)) and not probe.unsafe_writes
        and not probe.bad_targets,
        "hud_window_stays_fixed": bool(active) and all((row["wx"], row["wy"]) == (7, FIELD_HEIGHT)
                                                       for row in active),
        "lcd_has_no_mixed_camera_scanlines": bool(active)
        and all(len(row["raster_positions"]) == 1 for row in active),
        "fast_reversal_scanouts_keep_the_displayed_generation_coherent": bool(probe.fast_scanout)
        and all(row["coherent"] for row in probe.fast_scanout),
        "publications_start_in_vblank": bool(probe.present)
        and all(not event["lcd_on"] or event["stat_mode"] == 1 for event in probe.present),
        "changing_lcd_register_writes_and_oam_dma_complete_in_vblank": bool(probe.register_stores)
        and not late_publication_stores and not overrun_events,
        "native_cgb_double_speed": bool(active) and all(row["key1"] & 0x80 for row in active),
        "stack_and_fixed_wram_stay_in_banks": static_end < FIXED_END < stack_floor <= stack_top,
        "input_first_visible_at_most_6_frames": bool(timing_cases) and all(
            tap["sampled_frame"] is not None and tap["first_visible_lcd_frames"] is not None
            and tap["first_visible_lcd_frames"] <= INPUT_LIMIT for tap in timing_cases),
        "steady_tick_p95_at_most_24_frames": len(probe.cadence) == 2 and all(
            profile["samples"] and profile["p95_lcd_frames"] <= TICK_LIMIT for profile in probe.cadence.values()),
        "binding_is_unchanged": digest(probe.rom) == probe.identity["rom_sha256"]
        and digest(probe.noi) == probe.identity["noi_sha256"],
    }
    report = {
        "feature": "ONO-040", "probe": "native zoom capacity scratch", "schema_version": 1,
        "result": "pass" if not error and all(verdicts.values()) else "hold", "error": error,
        "identity": probe.identity,
        "runtime": {"pyboy": version("pyboy"), "python": sys.version.split()[0], "input": "native pad via PyBoy",
                    "cartridge_memory_writes_from_harness": 0,
                    "frame_labels": "PyBoy LCD tick numbers counted from cold reset"},
        "verdicts": verdicts,
        "budgets": {"active_input_lcd_frames": INPUT_LIMIT, "steady_tick_p95_lcd_frames": TICK_LIMIT,
                    "frame_oam": MAX_OAM, "scanline_oam": MAX_SCANLINE},
        "timing": {
            "steady_cadence": probe.cadence,
            "visible_inputs": probe.taps,
            "pan_settle_observed": intervals([tap["settle_lcd_frames"] for tap in pan_taps]),
            "switch_settle_observed": intervals([tap["settle_lcd_frames"] for tap in switch_taps]),
            "jump_settle_observed": intervals([tap["settle_lcd_frames"] for tap in jumps]),
            "panel_first_visible_observed": intervals([tap["first_visible_lcd_frames"] for tap in panel_taps
                                                       if tap["first_visible_lcd_frames"] is not None]),
        },
        "oam": {"peak": peak_oam, "scanline_peak": peak_scanline,
                "peak_frames": [row["frame"] for row in active if row["peak_scanline"] == peak_scanline],
                "hud_overlap_frames": [row["frame"] for row in active if row["hud_overlap_slots"]]},
        "wram": {"data_start": probe.labels["s__DATA"], "fixed_static_end_exclusive": static_end,
                 "fixed_wram_free_bytes": FIXED_END - static_end, "shadow_oam_start": probe.labels["_shadow_OAM"],
                 "shadow_oam_bytes": MAX_OAM * 4, "stack_top": stack_top, "lowest_frame_sp": probe.stack,
                 "lowest_hook_sp": probe.hook_stack, "observed_stack_used_bytes": stack_top - stack_floor,
                 "observed_stack_margin_bytes": stack_floor - FIXED_END,
                 "frame_samples": probe.stack_samples, "hook_samples": probe.hook_stack_samples},
        "transfer": {
            "instruction_hooks": probe.hooks, "bytes_by_destination_and_lcd_mode": compact_writes(totals),
            "unsafe_mode_3_writes": probe.unsafe_writes, "unexpected_targets": probe.bad_targets,
            "peak_active_lcd_bytes_per_frame": max(active_writes.values(), default=0),
            "peak_write_span_cpu_cycles": max((last - first for first, last in probe.write_spans.values()), default=0),
            "peak_writes_per_ly": max((max(per_y.values()) for per_y in probe.write_lines.values()), default=0),
            "pending_entries_high_water_observed": maximum_pending,
            "max_spans": max((row["spans"] for row in active), default=0),
            "max_patterns": max((row["patterns"] for row in active), default=0),
            "vblank_completion_counter_events": overrun_events,
            "late_changed_lcd_registers_or_dma": late_publication_stores,
            "atomic_packet_writes": [{
                "frame": frame, "scenario": rows[frame - 1]["scenario"], "bytes": len(writes),
                "first_store_ly": writes[0][1], "last_store_ly": writes[-1][1],
                "cpu_cycles_between_first_and_last_store": writes[-1][0] - writes[0][0],
                "mode_histogram": histogram([entry[2] for entry in writes]),
            } for frame, writes in probe.atomic_writes.items()],
            "unique_pattern_bytes_written_by_vram_bank": [len(addresses) for addresses in probe.pattern_addresses],
            "palette_bytes_written_by_type": [len(addresses) for addresses in probe.palette_addresses],
            "vram_bank_capacity_bytes": 8192, "map_storage_per_bank_bytes": 2048,
        },
        "scenarios": {name: {
            "first_frame": group[0]["frame"], "last_frame": group[-1]["frame"],
            "peak_active_vram_writes": max((active_writes.get(row["frame"], 0) for row in group), default=0),
            "peak_pending_entries": max(row["pending"] for row in group),
            "peak_oam": max(row["oam"] for row in group), "peak_scanline": max(row["peak_scanline"] for row in group),
        } for name, group in by_scenario.items()},
        "captures": probe.captures, "transition_captures": probe.transition_captures, "cold_replay": repeats,
    }
    frame_fields = list(rows[0]) if rows else []
    raw = {"pad_timeline": probe.actions, "frame_fields": frame_fields, "frames": [[row[key] for key in frame_fields] for row in rows],
           "publications": probe.present, "hardware_publication_stores": probe.register_stores,
           "reversal_scanouts": probe.fast_scanout,
           "atomic_writes": probe.atomic_writes, "writes_by_lcd_frame": [
        {"frame": frame, "writes": compact_writes(counts), "active_lcd_writes_by_ly": probe.write_lines.get(frame, {}),
         "active_write_cpu_cycle_span": probe.write_spans.get(frame)} for frame, counts in probe.writes.items()
    ]}
    for name, value, indent in (("native-results.json", report, 2), ("native-raw.json", raw, None)):
        separators = (",", ":") if indent is None else None
        (probe.out / name).write_text(json.dumps(value, indent=indent, separators=separators) + "\n")
    print(json.dumps({"result": report["result"], "error": error, "verdicts": verdicts,
                      "peak_oam": peak_oam, "peak_scanline": peak_scanline,
                      "unsafe_write_count": len(probe.unsafe_writes), "report": str(probe.out / "native-results.json")},
                     indent=2))
    return report["result"] == "pass"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=DEFAULT_OUT / "zoom-capacity.gbc")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--expected-sha256", help="verify the scratch ROM against its recorded hash before boot")
    parser.add_argument("--expected-noi-sha256", help="verify the scratch linker symbols before boot")
    args = parser.parse_args()
    if args.expected_sha256 is not None:
        require(digest(args.rom) == args.expected_sha256, "ROM SHA-256 differs from the admitted scratch candidate")
    if args.expected_noi_sha256 is not None:
        require(digest(args.rom.with_suffix(".noi")) == args.expected_noi_sha256, "linker symbol SHA-256 differs")
    rom = args.rom.read_bytes()
    require(rom[0x143] == 0xC0 and rom[0x147] == 0x19,
            "expected a CGB-only MBC5 probe")
    args.out.mkdir(parents=True, exist_ok=True)
    probe = Probe(args.rom, args.out)
    repeats, error = [], None
    try:
        run_scenarios(probe)
        repeats = repeat_captures(probe)
    except AssertionError as failure:
        error = str(failure)
    finally:
        probe.boy.stop(save=False)
    return 0 if write_results(probe, repeats, error) else 1


if __name__ == "__main__":
    sys.exit(main())
