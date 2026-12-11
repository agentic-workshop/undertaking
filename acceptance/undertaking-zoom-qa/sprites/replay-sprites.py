#!/usr/bin/env python3
"""Diagnose compact and expanded OBJ custody on the exact Player 01 ROM."""

import argparse
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import re
from struct import unpack
import sys
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.dont_write_bytecode = True

sys.path.insert(0, str(ROOT / "mine/tools/replay"))
from zoom_atlas import Atlas, records

ROM_SHA = "18b33391c2844767f9f2797799ba3c5711c41ed2264173a4fbb9829c2f7debc1"
NOI_SHA = "79159f25d8f34a9d557e6cf589cb4b3ae92063d82d36177c550bd63084a42e8a"
SOURCE_SHA = "31c33843c6f092e20e9c5abc60f5df91b4ada7d29c9a0df5f6cae1baaaa3d08f"
QUALIFIED = ROOT / "acceptance/undertaking-zoom"
CARTRIDGE = QUALIFIED / "cartridge/ono-sendai-mine.gbc"
SOURCE_ARCHIVE = QUALIFIED / f"source-{ROM_SHA}.tar.gz"
FIELD_WIDTH, FIELD_HEIGHT, SLOT_COUNT = 160, 128, 40


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def field_ink(pixels):
    return {pos: color for pos, color in pixels.items()
            if 0 <= pos[0] < FIELD_WIDTH and 0 <= pos[1] < FIELD_HEIGHT}


class Probe:
    def __init__(self, replay, atlas, out):
        from native import WORD_FIELDS

        self.replay, self.boy, self.atlas, self.out = replay, replay.boy, atlas, out
        self.presents = {}
        self.events = []
        self.phase = None
        self.samples = []
        self.witnesses = []
        self.shaft_phases = {}
        # Read private WRAM through addresses in the exact linked functions.
        base = replay.rom_span("_zoom_sprites_base", 14)
        require(base == bytes.fromhex("fa34d8ead0cfeacecfafeacfcfc9"), "private OAM layout changed")
        self.count, self.base_count = unpack("<H", base[1:3])[0], unpack("<H", base[7:9])[0]
        self.expansion_slot = unpack("<H", base[11:13])[0]
        code = replay.rom_span("_zoom_sprites_expand", 100)
        role_pointer = re.findall(rb"\x21(.\xcf)\x16\x00\x19\x7e\xf8\x01\x77", code, flags=re.S)
        require(len(role_pointer) == 1, "private role address not unique in linked expansion code")
        self.role_address = unpack("<H", role_pointer[0])[0]
        self.stage = self.count + 1 + FIELD_HEIGHT
        self.tags = replay.labels["_mine_zoom_oam_roles"]
        self.tick_address = replay.labels["_mine_sim"] + 2 * WORD_FIELDS.index("tick")
        self.hook("render_ambient", self.ambient)
        self.hook("zoom_sprites_base", self.base)
        self.hook("zoom_sprites_expand", self.expand)
        self.hook("zoom_sprites_present", self.present)

    def hook(self, label, callback):
        from native import rom_location

        self.boy.hook_register(*rom_location(self.replay.labels["_" + label]), callback, None)

    def ambient(self, _):
        # The banked SDCC ABI leaves the first argument six bytes above SP.
        self.phase = self.boy.memory[self.boy.register_file.SP + 6]

    def event(self, name, **values):
        self.events.append({"lcd_frame": self.replay.frame + 1, "ly": self.boy.memory[0xFF44],
                            "event": name, **values})

    def base(self, _):
        self.phase = None
        self.event("fresh compact base", count=self.boy.memory[self.count])

    def expand(self, _):
        self.event("expand", subframe=self.phase, limit=self.boy.memory[self.boy.register_file.SP + 6],
                   next_base_slot=self.boy.memory[self.expansion_slot])

    def present(self, _):
        memory = self.boy.memory
        count = memory[self.count]
        key = bytes(memory[self.stage:self.stage + 4 * count]).ljust(SLOT_COUNT * 4, b"\x00")
        roles = bytes(memory[self.role_address:self.role_address + count])
        tags = bytes(memory[self.tags:self.tags + count])
        tick = unpack("<H", bytes(memory[self.tick_address:self.tick_address + 2]))[0]
        self.presents[key] = (self.replay.frame + 1, tick, self.phase, memory[self.base_count], roles, tags)

    def picture(self, name, count):
        for _ in range(count):
            memory = self.boy.memory
            # LCD lines rendered by the next tick use the *prior* end-of-frame
            # OAM. At the end of that tick VBlank may already upload the next OAM.
            old = bytes(memory[0xFE00:0xFEA0])
            if old in self.presents:
                self.sample(name, old)
            else:
                self.replay.frame_advance(render=True)

    def sample(self, name, old_oam):
        replay, atlas, memory = self.replay, self.atlas, self.boy.memory
        producer_frame, producer_tick, subframe, base_count, roles, tags = self.presents[old_oam]
        prior_view = replay.view()
        old_objects = []
        for slot, (y, x, tile, flags) in enumerate(records(old_oam, 4)[:len(roles)]):
            addr = 0x8000 + 16 * tile
            old_objects.append((x - 8, y - 16, flags, bytes(memory[(flags >> 3) & 1, addr:addr + 16])))
        replay.frame_advance(render=True)
        image = self.boy.screen.image.convert("RGB")
        view = replay.view()
        if (prior_view.scale != 3 or prior_view.panel_phase or prior_view.camera != view.camera or
                producer_tick != prior_view.tick or
                list(map(tuple, self.boy.screen.tilemap_position_list[:FIELD_HEIGHT])) !=
                [(prior_view.scx, prior_view.scy, 0, FIELD_HEIGHT)] * FIELD_HEIGHT):
            return

        objects = []
        for slot in range(base_count):
            role = roles[slot]
            _, _, compact = atlas.stamps[role]
            if compact == 255:
                continue
            x, y, flags, pattern = old_objects[slot]
            _, _, local_flags, _ = next(atlas.stamp(compact))
            flip = (flags ^ local_flags) & 0x60
            local_x, local_y, *_ = next(atlas.stamp(compact, flip=flip))
            anchor = x - local_x, y - local_y
            compact_entries = list(atlas.stamp(compact, anchor, flip))
            if old_objects[slot][:2] + (flags & 0x6F, pattern) != compact_entries[0]:
                continue
            reference_full = list(atlas.stamp(role, anchor, flip))
            fringe = [(i, ob) for i, ob in enumerate(old_objects[base_count:], base_count)
                      if roles[i] == role and ob[:2] + (ob[2] & 0x6F, ob[3]) in reference_full]
            compact_ink = field_ink(atlas.ink(compact_entries))
            full_ink = field_ink(atlas.ink(reference_full))
            fringe_ink = field_ink(atlas.ink(ob for _, ob in fringe))
            unique_compact = {pos: color for pos, color in compact_ink.items() if full_ink.get(pos) != color}
            unique_full = {pos: color for pos, color in fringe_ink.items() if compact_ink.get(pos) != color}
            # Require positive pixel matches for fringe. Archive how much was
            # visible so co-located objects and equal terrain colors stay visible
            # in the data rather than being mistaken for authored fidelity.
            def onscreen(pixels):
                return sum(image.getpixel(pos) == color for pos, color in pixels.items())

            def witness(pixels):
                return next(([list(pos), list(color)] for pos, color in pixels.items()
                             if image.getpixel(pos) == color), None)

            representation = "hybrid" if fringe and onscreen(unique_full) and onscreen(unique_compact) else (
                "compact" if not fringe and onscreen(compact_ink) else "obscured-or-unresolved")
            objects.append({
                "tag": atlas.art[tags[slot]] if tags[slot] < len(atlas.art) else f"ART_ROLE_{tags[slot]}",
                "atlas_role": atlas.names[role], "compact_role": atlas.names[compact],
                "anchor": anchor, "flip": flip, "compact_slot": slot,
                "fringe_slots": [i for i, _ in fringe], "representation": representation,
                "compact_lcd_matches": [onscreen(compact_ink), len(compact_ink)],
                "fringe_lcd_matches": [onscreen(fringe_ink), len(fringe_ink)],
                "full_lcd_matches": [onscreen(full_ink), len(full_ink)],
                "compact_ink_absent_in_authored_full": [onscreen(unique_compact), len(unique_compact)],
                "authored_fringe_ink_absent_in_compact": [onscreen(unique_full), len(unique_full)],
                "compact_witness": witness(unique_compact), "fringe_witness": witness(unique_full),
                "compact_ink_bounds": bounds(compact_ink),
                "authored_full_ink_bounds": bounds(full_ink),
                "hybrid_ink_bounds": bounds(compact_ink | fringe_ink),
            })
        sample = {
            "scene": name, "lcd_frame": replay.frame, "producer_frame": producer_frame,
            "producer_tick": producer_tick, "ambient_subframe": subframe,
            "view_before": asdict(prior_view), "view_after": asdict(view),
            "oam_on_lcd": old_oam.hex(), "oam_after_lcd": bytes(memory[0xFE00:0xFEA0]).hex(),
            "lcd_pixels_sha256": sha256(image.tobytes()).hexdigest(), "objects": objects,
        }
        self.samples.append(sample)
        self.save_witness(sample, image)

    def save_witness(self, sample, image):
        if not sample["objects"]:
            return
        kinds = {item["representation"] for item in sample["objects"]}
        case = sample["scene"]
        if case == "shaft":
            pair = tuple(item["representation"] for item in sample["objects"]
                         if item["anchor"] in ((72, 8), (96, 8)))
            if pair in (("compact", "compact"), ("hybrid", "compact"), ("hybrid", "hybrid")):
                self.shaft_phases.setdefault(sample["producer_tick"], {}).setdefault(pair, (sample, image))
        if kinds >= {"compact", "hybrid"}:
            case += "-simultaneous"
        elif kinds == {"compact"}:
            case += "-compact"
        elif kinds == {"hybrid"}:
            case += "-hybrid"
        else:
            return
        if case in {item["case"] for item in self.witnesses}:
            return
        path = self.out / f"{case}.png"
        image.save(path)
        self.witnesses.append({"case": case, "file": path.name, "sha256": digest(path), **sample})


def bounds(pixels):
    if not pixels:
        return None
    xs, ys = zip(*pixels)
    return [min(xs), min(ys), max(xs) + 1, max(ys) + 1]


def comparison_strip(out, atlas, compact, mixed, expanded):
    """Select three LCD phases at the same site, plus ROM-authored references."""
    cases = [("LCD, all compact", compact), ("LCD, mixed", mixed), ("LCD, expanded", expanded),
             ("Authored compacts", None), ("Authored full stamps", None)]
    cell_width, scale = 216, 4
    strip = Image.new("RGB", (cell_width * len(cases), 172), (22, 25, 35))
    caption = ImageDraw.Draw(strip)
    positions = [(72, 8), (96, 8)]
    for index, (label, phase) in enumerate(cases):
        column = index * cell_width
        caption.text((column + 8, 7), label, fill="white")
        if phase:
            caption.text((column + 8, 22), f'Frame {phase["lcd_frame"]}   Tick {phase["view_before"]["tick"]}', fill="white")
            with Image.open(out / phase["file"]) as screen:
                card = screen.crop((72, 8, 120, 32))
        else:
            card = Image.new("RGB", (48, 24), (38, 40, 49))
            for x, y in positions:
                obj = next(item for item in expanded["objects"] if item["anchor"] == (x, y))
                role = atlas.names.index(obj["compact_role" if index == 3 else "atlas_role"])
                for position, color in atlas.ink(atlas.stamp(role, (x - 72, y - 8), obj["flip"])).items():
                    card.putpixel(position, color)
        strip.paste(card.resize((48 * scale, 24 * scale), Image.Resampling.NEAREST), (column + 8, 46))
        caption.text((column + 8, 149), "Lift cage", fill="white")
        caption.text((column + 105, 149), "Crane worker", fill="white")
    strip.save(out / "shaft-sprite-comparison.png")


def run_routes(args, source):
    sys.path.insert(0, str(source / "mine/tools/replay"))
    from zoom_stress import ZoomStress, paid_setup, scene_anchors

    witnesses, samples, events, pad = [], [], [], {}
    for route in ("opening", "paid"):
        replay = ZoomStress(args.rom, args.out)
        atlas = Atlas(replay, source / "mine/src")
        probe = Probe(replay, atlas, args.out)
        try:
            replay.enter_field()
            if route == "opening":
                replay.switch_zoom(3)
                probe.picture("surface", 45)
                replay.move_detail("y", 8)
                probe.picture("shaft", 56)
                phases = (("compact", "compact"), ("hybrid", "compact"), ("hybrid", "hybrid"))
                common_tick = next((pair for pair in probe.shaft_phases.values()
                                    if all(phase in pair for phase in phases)), None)
                require(common_tick is not None, "shaft comparison phases crossed simulation ticks")
                trio = []
                for suffix, phase in zip(("compact", "simultaneous", "hybrid"), phases):
                    sample, image = common_tick[phase]
                    path = args.out / f"shaft-same-tick-{suffix}.png"
                    image.save(path)
                    case = {"case": path.stem, "file": path.name, "sha256": digest(path), **sample}
                    trio.append(case)
                comparison_strip(args.out, atlas, *trio)
                witnesses.extend(trio)
            else:
                replay.until_tick(54)
                paid_setup(replay)
                replay.maintain_paid_workload()
                replay.switch_zoom(3)
                replay.render_settled()
                probe.picture("deep", 90)
                outside = [anchor for anchor in scene_anchors(replay.previous, replay.view())
                           if anchor["kind"] == "threat" and not anchor["overlaps_field"]]
                require(outside, "paid route lacks upper threats")
                x, y = min(outside, key=lambda anchor: anchor["site"][1])["site"]
                replay.move_detail("x", x)
                replay.move_detail("y", max(0, y - 1))
                replay.render_settled()
                probe.picture("upper", 75)
            for case in probe.witnesses:
                witnesses.append(case)
            samples.extend(probe.samples)
            events.extend({"route": route, **event} for event in probe.events)
            pad[route] = replay.steps
        finally:
            replay.boy.stop(save=False)
    by_case = {case["case"]: case for case in witnesses}
    require("surface-simultaneous" in by_case and "shaft-simultaneous" in by_case,
            "native LCD compact and expanded gameplay roles no longer overlap")
    require(any(item["representation"] == "hybrid" and "CART_" in item["atlas_role"]
                for sample in samples for item in sample["objects"]), "paid route lacks a hybrid loaded cart")
    report = {"result": "reproduced", "rom_sha256": ROM_SHA, "noi_sha256": NOI_SHA, "source_archive_sha256": SOURCE_SHA,
              "pyboy": version("pyboy"), "pillow": version("Pillow"), "memory_writes": 0,
              "lcd_samples": samples, "renderer_events": events, "native_captures": witnesses,
              "pad_trace": pad,
              "represented_frames_by_scene": dict(Counter(sample["scene"] for sample in samples))}
    (args.out / "sprite-qa.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"{len(samples)} LCD/OAM samples, {len(witnesses)} native captures")


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=CARTRIDGE)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    require((digest(args.rom), digest(args.rom.with_suffix(".noi"))) == (ROM_SHA, NOI_SHA), "wrong flashed artifact")
    require(digest(SOURCE_ARCHIVE) == SOURCE_SHA, "wrong archived replay sources")
    args.out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="undertaking-sprite-qa-") as directory:
        source = Path(directory)
        with tarfile.open(SOURCE_ARCHIVE, "r:gz") as archive:
            archive.extractall(source, filter="data")
        run_routes(args, source)


if __name__ == "__main__":
    run()
