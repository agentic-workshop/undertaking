#!/usr/bin/env python3
"""Build and trace the standalone native ONO-040 cold and strip tile writer."""

import argparse
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
import gzip
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from pyboy import PyBoy


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ART = ROOT / "references/undertaking-zoom/art-design"
MINE = ROOT / "mine"
OUT = ROOT / "acceptance/undertaking-zoom/capacity"
SDK = Path.home() / "Library/Application Support/modretro-chromatic/toolchain/.local/gbdk"
GROUPS = ("geology", "plant", "settlement")
WIDTH, HEIGHT, MAP_WIDTH, TILE_BYTES = 20, 16, 24, 16
COLD_COUNT, STRIP_COUNT, BATCH_SIZE = WIDTH * HEIGHT, 32, 20
HUD_TEXT = ("PROJECT ONO SENDAI", "CGB TILE RESIDENCY")
COLD_SENTINEL = bytes((0xA5,)) * TILE_BYTES
LCDC, STAT, SCY, SCX, LY, WY, WX, KEY1, VBK = (0xFF40, 0xFF41, 0xFF42, 0xFF43, 0xFF44,
                                             0xFF4A, 0xFF4B, 0xFF4D, 0xFF4F)
FRAME_TCYCLES_DOUBLE, FRAME_VBLANK_DOTS = 140448, 4560


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def json_file(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def color_rows():
    rows = []
    for line in (MINE / "assets/palettes.txt").read_text().splitlines():
        if line.startswith("BG "):
            rows.append([tuple(map(int, value.split(","))) for value in line.split()[2:]])
    return rows


def encode(pixels):
    return bytes(sum(((int(value) >> bit) & 1) << (7 - x)
                     for x, value in enumerate(row))
                 for row in pixels for bit in range(2))


def role_patterns(group):
    document = json.loads((ART / f"{group}.json").read_text())
    for name, role in document["roles"].items():
        if role.get("layer", "bg").lower() not in ("bg", "sky"):
            continue
        for index, (x, y) in enumerate((x, y) for y in (0, 8, 16) for x in (0, 8, 16)):
            tile = tuple(row[x:x + 8].replace(".", "0") for row in role["pixels"][y:y + 8])
            flips = [encode(rows) for vertical in (False, True) for horizontal in (False, True)
                     for rows in [tuple(row[::-1] if horizontal else row
                                       for row in (tile[::-1] if vertical else tile))]]
            palette = role.get("tile_palettes", [role["palette"]] * 9)[index]
            yield min(flips), flips[0], palette, (group, name, x, y)


def authored_patterns():
    sources = [iter(role_patterns(group)) for group in GROUPS]
    selected, seen = [], set()
    while len(selected) < COLD_COUNT + STRIP_COUNT:
        before = len(selected)
        for source in sources:
            for key, pattern, palette, role in source:
                if key in seen:
                    continue
                selected.append((pattern, palette, role))
                seen.add(key)
                break
            if len(selected) == COLD_COUNT + STRIP_COUNT:
                return selected
        check(len(selected) > before, "insufficient authored tile patterns")


def tile_location(tile):
    return 0x9000 + (tile if tile < 128 else tile - 256) * TILE_BYTES


def assign_slots():
    cold = [(0, tile) for tile in (*range(128, 256), *range(61), *range(63, 128))]
    cold += [(1, tile) for tile in range(160, 226)]
    strip = [(1, tile) for tile in range(224, 256)]
    check(len(cold) == COLD_COUNT and len(strip) == STRIP_COUNT, "wrong tile-slot profile")
    return cold, strip


def prepare_map(cold, strip):
    layout = list(range(COLD_COUNT - 2, COLD_COUNT)) + list(range(COLD_COUNT - 2))
    retiring = set(layout[:2])
    check(retiring == {318, 319}, "retired cold IDs must be the leftmost pair")
    rows = []
    for y in range(HEIGHT):
        line = layout[y * WIDTH:(y + 1) * WIDTH]
        rows.extend(line + line[2:4] + list(range(COLD_COUNT + y * 2, COLD_COUNT + y * 2 + 2)))
    return [cold[index] if index < COLD_COUNT else strip[index - COLD_COUNT] for index in rows], rows


def hud():
    glyphs = {}
    for line in (MINE / "assets/panel-font.txt").read_text().splitlines():
        if line.startswith('"'):
            character, rows = re.match(r'("(?:\\.|[^"\\])*")(.*)', line).groups()
            glyphs[json.loads(character)] = rows.split()
    tiles, tile_map = [], []
    for text in HUD_TEXT:
        text = text.center(40)
        for x in range(0, 40, 2):
            a, b = (glyphs[letter] for letter in text[x:x + 2])
            ink = ((left + "." + right + ".").replace(".", "0").replace("X", "3")
                   for left, right in zip(a, b))
            pixels = ("11111111", *ink, "11111111")
            pattern = encode(pixels)
            if pattern not in tiles:
                tiles.append(pattern)
            tile_map.append(128 + tiles.index(pattern))
    check(len(tiles) <= 29, "HUD footprint exceeds the reserved bank-1 range")
    return tiles, tile_map


def table(name, values, c_type="uint8_t", width=16):
    rows = ["    " + ", ".join(str(value) for value in values[i:i + width]) + ","
            for i in range(0, len(values), width)]
    return f"const {c_type} {name}[{len(values)}] = {{\n" + "\n".join(rows) + "\n};\n"


def batch_runs(slots, start=0):
    runs, first = [], [0]
    for batch in range(0, len(slots), BATCH_SIZE):
        index = batch
        limit = min(len(slots), batch + BATCH_SIZE)
        while index < limit:
            bank, tile = slots[index]
            destination = tile_location(tile)
            end = index + 1
            while end < limit and slots[end][0] == bank and tile_location(slots[end][1]) == destination + (end - index) * 16:
                end += 1
            runs.append((start + index, destination, bank, end - index))
            index = end
        first.append(len(runs))
    return runs, first


def batch_functions(name, runs, boundaries):
    functions, names = [], []
    for number, (begin, end) in enumerate(zip(boundaries, boundaries[1:])):
        fn = f"{name}_batch_{number}"
        names.append(fn)
        lines = [f"static void {fn}(void)", "{"]
        for index, dest, bank, count in runs[begin:end]:
            lines += [f"    VBK_REG = {bank}u;",
                      f"    copy_tiles({count}u, (uint8_t *)0x{dest:04x}u, cold_patterns + {index * TILE_BYTES}u);"]
        lines += ["    VBK_REG = 0u;", "}"]
        functions.append("\n".join(lines))
    functions.append(f"static void (*const {name}_batches[])(void) = {{\n    " + ",\n    ".join(names) + "\n};")
    return "\n\n".join(functions) + "\n"


def make_data(folder):
    authored = authored_patterns()
    cold, strip = assign_slots()
    slots, layout = prepare_map(cold, strip)
    hud_patterns, hud_map = hud()
    palettes = color_rows()
    values = {
        "cold_patterns": b"".join(row[0] for row in authored),
        "cold_hud": b"".join(hud_patterns),
        "cold_hud_map": hud_map,
        "cold_map_ids": [slot[1] for slot in slots],
        "cold_map_attrs": [(bank << 3) | authored[i][1] for (bank, _), i in zip(slots, layout)],
    }
    palette_values = [r | (g << 5) | (b << 10) for colors in palettes for r, g, b in colors]
    declarations = ["extern const uint16_t cold_palettes[32];"]
    declarations += [f"extern const uint8_t {name}[{len(data)}];" for name, data in values.items()]
    definitions = [table("cold_palettes", palette_values, "uint16_t", width=4)]
    definitions += [table(name, data) for name, data in values.items()]
    (folder / "cold_data.h").write_text("\n".join(declarations) + f"\n#define MAP_WIDTH {MAP_WIDTH}u\n"
                                       + f"#define HUD_TILE_COUNT {len(hud_patterns)}u\n")
    (folder / "cold_data.c").write_text("#pragma bank 7\n#include <stdint.h>\n" + "\n".join(definitions))
    cold_runs, cold_first = batch_runs(cold)
    strip_runs, strip_first = batch_runs(strip, COLD_COUNT)
    (folder / "cold_plan.inc").write_text(
        f"#define COLD_BATCHES {len(cold_first) - 1}u\n#define STRIP_BATCHES {len(strip_first) - 1}u\n"
        + batch_functions("cold", cold_runs, cold_first) + batch_functions("strip", strip_runs, strip_first))
    return authored, cold, strip, palettes, values


def build(output, sdk):
    compiler = sdk / "bin/lcc"
    with tempfile.TemporaryDirectory(prefix="ono-040-cold-") as work:
        folder = Path(work)
        (folder / "cold.c").write_bytes((HERE / "cold.c").read_bytes())
        fixture = make_data(folder)
        for source, flags in (("cold", []), ("cold_data", ["-Wf-bo7"])):
            subprocess.run([compiler, *flags, "-c", "-o", f"{source}.o", f"{source}.c"],
                           cwd=folder, check=True)
        subprocess.run([compiler, "-Wl-m", "-Wl-j", "-Wm-yC", "-Wm-ynONOCOLD", "-Wm-yt0x19",
                        "-Wm-yo8", "-o", "cold.gbc", "cold.o", "cold_data.o"], cwd=folder, check=True)
        for suffix in ("gbc", "noi", "map"):
            filename = f"cold.{suffix}"
            (output / filename).write_bytes((folder / filename).read_bytes())
        generated = {name: digest(folder / name) for name in ("cold_data.h", "cold_data.c", "cold_plan.inc")}
    return fixture, generated


def symbols(path):
    return {name: int(address, 16) for name, address in re.findall(
        r"^DEF (\S+) 0x([A-Fa-f0-9]+)$", path.read_text(), flags=re.M)}


def vram(boy, bank, start, size):
    return bytes(boy.memory[bank, start:start + size])


class Trace:
    STORE_FIELDS = ("frame", "cycles", "ly", "mode", "bank", "address", "value", "sp")
    LATCHES = {"cold_present": (LCDC, 0xE1), "strip_prepared": (SCX, 16), "strip_present": (SCX, 32)}

    def __init__(self, rom):
        self.boy = PyBoy(str(rom), window="null", log_level="ERROR")
        self.boy.set_emulation_speed(0)
        self.labels = symbols(rom.with_suffix(".noi"))
        self.frame, self.writes, self.events, self.frames = 0, [], [], []
        program = rom.read_bytes()
        address = self.labels["_cold_store_base"]
        for index in range(TILE_BYTES):
            pc = address + index * 3
            check(program[pc - 1:pc + 2] == bytes((0x2A, 0x12, 0x13)),
                  f"unexpected assembled tile-store sequence at {pc:#06x}")
            self.boy.hook_register(0, pc, self.store, None)
        for name in ("cold_blank_edge", "cold_request", "cold_present", "strip_prepared",
                     "strip_request", "strip_present"):
            pc = self.labels[f"_{name}"]
            if name in self.LATCHES:
                port, _ = self.LATCHES[name]
                check(program[pc:pc + 2] == bytes((0xE0, port & 0xFF)),
                      f"unexpected latch instruction for {name}")
            self.boy.hook_register(0, pc, self.event, name)

    def snapshot(self):
        m = self.boy.memory
        return dict(frame=self.frame, cycles=self.boy._cycles(), ly=m[LY], mode=m[STAT] & 3,
                    lcdc=m[LCDC], scx=m[SCX], scy=m[SCY], wx=m[WX], wy=m[WY], key1=m[KEY1],
                    bank=m[VBK] & 1, state=m[self.labels["_cold_state"]],
                    generation=m[self.labels["_cold_generation"]], batch=m[self.labels["_cold_batch"]])

    def event(self, name):
        event = {"event": name, **self.snapshot()}
        if name in self.LATCHES:
            port, value = self.LATCHES[name]
            check(self.boy.register_file.A == value, f"unexpected latch value for {name}")
            event.update(register=hex(port), value=value)
        self.events.append(event)

    def store(self, _):
        m, reg = self.boy.memory, self.boy.register_file
        self.writes.append((self.frame, self.boy._cycles(), m[LY], m[STAT] & 3, m[VBK] & 1,
                            reg.D << 8 | reg.E, reg.A, reg.SP))

    def tick(self):
        self.frame += 1
        check(self.boy.tick(1, True, False), "PyBoy stopped")
        state = self.snapshot()
        if state["lcdc"] & 0x80 and state["wx"] == 7 and state["wy"] == 128:
            self.frames.append({**state, **self.hud_signature()})
        return state

    def hud_signature(self):
        bounds = (0, HEIGHT * 8, WIDTH * 8, (HEIGHT + 2) * 8)
        image = self.boy.screen.image.convert("RGB")
        pixels = image.crop(bounds).tobytes()
        field = image.crop((0, 0, WIDTH * 8, HEIGHT * 8))
        return {"field_pixels_sha256": sha256(field.tobytes()).hexdigest(),
                "field_colors": len(field.getcolors(256)),
                "hud_pixels_sha256": sha256(pixels).hexdigest(),
                "hud_map_sha256": sha256(vram(self.boy, 0, 0x9C00, 64) + vram(self.boy, 1, 0x9C00, 64)).hexdigest(),
                "hud_patterns_sha256": sha256(vram(self.boy, 1, 0x8800, 29 * TILE_BYTES)).hexdigest()}

    def until(self, predicate, frames, label):
        for _ in range(frames):
            state = self.tick()
            if predicate(state):
                return state
        raise AssertionError(f"{label} did not settle in {frames} LCD frames")

    def capture(self, output, label):
        path = output / f"cold-{label}.png"
        self.boy.screen.image.convert("RGB").save(path)
        return {"file": path.name, "sha256": digest(path), **self.snapshot(), **self.hud_signature()}

    def event_named(self, name):
        hits = [event for event in self.events if event["event"] == name]
        check(len(hits) == 1, f"expected one {name} event")
        return hits[0]


def assert_contents(boy, authored, slots):
    for (pattern, _, role), (bank, tile) in zip(authored, slots):
        check(vram(boy, bank, tile_location(tile), TILE_BYTES) == pattern,
              f"readback mismatch for {role} in bank {bank} tile {tile}")


def assert_screen(trace, output, label, fixture, scroll):
    boy = trace.boy
    *_, palettes, values = fixture
    image = boy.screen.image.convert("RGB")
    col_offset = scroll // 8
    for y in range(HEIGHT):
        ids = vram(boy, 0, 0x9800 + 32 * y + col_offset, WIDTH)
        attrs = vram(boy, 1, 0x9800 + 32 * y + col_offset, WIDTH)
        first = MAP_WIDTH * y + col_offset
        check(ids == bytes(values["cold_map_ids"][first:first + WIDTH]), "visible tile map mismatch")
        check(attrs == bytes(values["cold_map_attrs"][first:first + WIDTH]), "visible attribute map mismatch")
        for x, (tile, attr) in enumerate(zip(ids, attrs)):
            pattern = vram(boy, (attr >> 3) & 1, tile_location(tile), TILE_BYTES)
            palette = palettes[attr & 7]
            for dy, (low, high) in enumerate(zip(pattern[::2], pattern[1::2])):
                for dx in range(8):
                    shift = 7 - dx
                    color = ((low >> shift) & 1) | (((high >> shift) & 1) << 1)
                    expected = tuple(channel << 3 for channel in palette[color])
                    check(image.getpixel((8 * x + dx, 8 * y + dy)) == expected,
                          f"{label} raster differs at ({8 * x + dx},{8 * y + dy})")
    return trace.capture(output, label)


def packets(trace, writes, slots, patterns, phase):
    expected = [(bank, tile_location(tile) + offset, byte)
                for (bank, tile), (pattern, _, _) in zip(slots, patterns)
                for offset, byte in enumerate(pattern)]
    check([write[4:7] for write in writes] == expected, f"{phase} destination or data sequence diverged")
    check(all(write[3] == 1 and 144 <= write[2] <= 153 for write in writes),
          f"{phase} encountered an active display scanline: " + str([w for w in writes if w[3] != 1][:10]))
    grouped = {}
    for write in writes:
        grouped.setdefault(write[0], []).append(write)
    result = []
    for frame, block in grouped.items():
        first, last = block[0], block[-1]
        # PyBoy ticks end at the frame boundary. Match the most recent native
        # VBlank edge by cycle, which also covers a hook near the boundary.
        edge = max((event for event in trace.events if event["event"] == "cold_blank_edge"
                    and event["cycles"] <= first[1]), key=lambda event: event["cycles"])
        check(edge["mode"] == 1 and edge["ly"] == 144 and edge["key1"] & 0x80,
              f"{phase} did not begin at the double-speed VBlank edge")
        # At most one 36-T-cycle STAT poll straddles the transition. The
        # successful poll reaches the hook within another 32 T-cycles.
        # Reserve 40 dots for both and 4 dots for the final store.
        elapsed = (last[1] - edge["cycles"] + 1) // 2
        upper_bound = elapsed + 40 + 4
        check(upper_bound < FRAME_VBLANK_DOTS, f"{phase} VBlank safety margin exhausted: {upper_bound}")
        result.append({"frame": frame, "patterns": len(block) // TILE_BYTES,
                       "bytes": len(block), "banks": dict(Counter(write[4] for write in block)),
                       "first_ly": first[2], "last_ly": last[2], "blank_edge_tcycle": edge["cycles"],
                       "first_store_tcycle": first[1], "last_store_tcycle": last[1],
                       "last_store_end_dot_upper_bound": upper_bound,
                       "vblank_dots_remaining_lower_bound": FRAME_VBLANK_DOTS - upper_bound})
    check(all(b["frame"] == a["frame"] + 1 for a, b in zip(result, result[1:])), f"{phase} upload skipped a frame")
    return result


def verify(output, sdk, fixture, generated):
    rom = output / "cold.gbc"
    data = rom.read_bytes()
    check(len(data) == 131072 and data[0x143] == 0xC0 and data[0x147:0x14A] == bytes((0x19, 2, 0)),
          "expected CGB-only 128 KiB MBC5 scratch cartridge with no external RAM")
    trace = Trace(rom)
    authored, cold, strip, _, values = fixture
    guard = bytes((0x55, 0xAA, 0xAA, 0x55) * 4)
    try:
        trace.until(lambda state: state["wx"] == 7 and state["wy"] == 128 and state["scy"] == 16
                    and any(event["event"] == "cold_blank_edge" for event in trace.events), 240, "masked ready screen")
        trace.tick()
        trace.tick()
        armed = trace.capture(output, "masked")
        signature = {key: value for key, value in armed.items() if key.startswith("hud_")}
        check(armed["field_colors"] == 1, "the transition field is not a uniform protected mask")
        for (pattern, _, role), (bank, tile) in zip(authored, cold + strip):
            check(pattern != COLD_SENTINEL and vram(trace.boy, bank, tile_location(tile), TILE_BYTES) == COLD_SENTINEL,
                  f"pattern {role} was resident before the upload")
        trace.boy.button_press("a")
        trace.until(lambda state: state["state"] == 1, 3, "cold request")
        trace.boy.button_release("a")
        trace.until(lambda state: state["generation"] == 1, 16, "cold completion")
        trace.tick()
        settled = assert_screen(trace, output, "settled", fixture, scroll=0)
        cold_writes = trace.writes[:]
        assert_contents(trace.boy, authored, cold)
        trace.boy.button_press("b")
        trace.until(lambda state: state["scx"] == 16, 3, "strip retirement")
        trace.boy.button_release("b")
        trace.tick()
        pending_strip = assert_screen(trace, output, "strip-pending", fixture, scroll=16)
        check(pending_strip["generation"] == 1, "strip published before its offscreen patterns were staged")
        trace.until(lambda state: state["generation"] == 2, 3, "strip completion")
        trace.tick()
        strip_capture = assert_screen(trace, output, "strip", fixture, scroll=32)
        check(vram(trace.boy, 0, tile_location(61), 16) == bytes(16) and
              vram(trace.boy, 0, tile_location(62), 16) == guard, "protected bank-0 pattern changed")
        assert_contents(trace.boy, authored[:-STRIP_COUNT - 2], cold[:-2])
        assert_contents(trace.boy, authored[-STRIP_COUNT:], strip)
        check(all({key: frame[key] for key in signature} == signature
                  for frame in trace.frames if frame["frame"] >= armed["frame"]), "HUD changed during upload")
        cold_batches = packets(trace, cold_writes, cold, authored[:COLD_COUNT], "cold")
        strip_batches = packets(trace, trace.writes[len(cold_writes):], strip, authored[COLD_COUNT:], "strip")
        first = trace.event_named("cold_request")
        present = trace.event_named("cold_present")
        strip_request = trace.event_named("strip_request")
        strip_present = trace.event_named("strip_present")
        for frame in trace.frames:
            if armed["frame"] <= frame["frame"] < present["frame"]:
                check(frame["field_colors"] == 1 and frame["field_pixels_sha256"] == armed["field_pixels_sha256"]
                      and frame["scx"] == 0 and frame["scy"] == 16 and frame["lcdc"] & 0x08,
                      "a cold upload frame exposed the incomplete field")
        visible_before_strip = {(attr >> 3 & 1, tile)
                                for y in range(HEIGHT)
                                for tile, attr in zip(values["cold_map_ids"][y * MAP_WIDTH + 2:y * MAP_WIDTH + 22],
                                                      values["cold_map_attrs"][y * MAP_WIDTH + 2:y * MAP_WIDTH + 22])}
        check(visible_before_strip.isdisjoint(strip), "strip upload includes slots visible in the old field")
        timing = {}
        for name, start, end, batches, limit in (("cold", first, present, cold_batches, 16),
                                                 ("strip", strip_request, strip_present, strip_batches, 2)):
            steps = end["frame"] - start["frame"] + 1
            check(steps == len(batches) and steps <= limit, f"{name} completion missed {limit} frames")
            check(start["mode"] == end["mode"] == 1 and end["cycles"] > start["cycles"],
                  f"{name} was requested or published outside VBlank")
            timing[name] = {"transfer_vblanks": steps, "request_to_publication_tcycles": end["cycles"] - start["cycles"],
                            "request_to_publication_lcd_frames": (end["cycles"] - start["cycles"]) / FRAME_TCYCLES_DOUBLE,
                            "patterns": sum(batch["patterns"] for batch in batches),
                            "pattern_bytes": sum(batch["bytes"] for batch in batches), "batches": batches}
        timing["strip"]["retirement_to_publication_lcd_frames"] = (
            strip_present["cycles"] - trace.event_named("strip_prepared")["cycles"]) / FRAME_TCYCLES_DOUBLE
        time_file = output / "cold-trace.json.gz"
        raw = {"store_fields": Trace.STORE_FIELDS, "stores": trace.writes,
               "events": trace.events, "frames": [frame for frame in trace.frames if frame["frame"] >= armed["frame"]]}
        time_file.write_bytes(gzip.compress(json.dumps(raw, separators=(",", ":")).encode(), mtime=0))
        evidence = {
            "method": "VBlank-only CPU writes at CGB double speed. Every VRAM store after setup was hooked at its actual SM83 opcode.",
            "scope": "Standalone cold capacity. Both field maps and fixed HUD are preprepared during LCD-off setup. The assembled renderer and simulation are measured by the companion candidate.",
            "toolchain": {"gbdk_version": re.search(r"__GBDK_VERSION\s+(\d+)",
                                                    (sdk / "include/gbdk/version.h").read_text())[1],
                          "python": sys.version.split()[0], "pyboy": version("pyboy"),
                          "sha256": {name: digest(sdk / name) for name in
                                     ("bin/lcc", "bin/sdcc", "bin/sdasgb", "bin/sdldgb", "lib/gb/crt0.o", "lib/gb/gb.lib")}},
            "sources": {str(path.relative_to(ROOT)): digest(path) for path in
                        [HERE / "cold.c", HERE / "cold.py", *(ART / f"{group}.json" for group in GROUPS),
                         MINE / "assets/palettes.txt", MINE / "assets/panel-font.txt"]},
            "generated_source_sha256": generated,
            "artifacts": {path.name: digest(path) for path in (rom, rom.with_suffix(".noi"), rom.with_suffix(".map"), time_file)},
            "rom_bytes": len(data),
            "replay": "pyboy-venv/bin/python mine/probes/zoom/cold.py",
            "art_by_group": dict(Counter(role[0] for _, _, role in authored[:COLD_COUNT])),
            "authored_sources": [dict(group=group, role=role, x=x, y=y) for _, _, (group, role, x, y) in authored],
            "raw_trace": time_file.name, "timing": timing,
            "protected_slots": {"bg0": [61, 62], "bg1_hud": [128, 156]},
            "masked_scy": 16, "field_map": "9800", "window_and_mask_map": "9c00",
            "strip_prepared": trace.event_named("strip_prepared"),
            "cold_slots_verified_empty": len(cold), "strip_slots_were_offscreen": len(strip),
            "captures": [armed, settled, pending_strip, strip_capture], "hud_constant": True,
            "cold_and_strip_raster_match": True, "stack_low_at_store": min(write[-1] for write in trace.writes),
        }
        json_file(output / "cold-measurements.json", evidence)
        print(json.dumps({name: {k: v for k, v in result.items() if k != "batches"} for name, result in timing.items()}))
    finally:
        trace.boy.stop(save=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--gbdk", type=Path, default=Path(os.environ.get("GBDK_HOME", SDK)))
    args = parser.parse_args()
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    fixture, generated = build(output, args.gbdk.resolve())
    verify(output, args.gbdk.resolve(), fixture, generated)


if __name__ == "__main__":
    main()
