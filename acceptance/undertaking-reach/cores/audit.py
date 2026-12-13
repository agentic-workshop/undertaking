#!/usr/bin/env python3
"""Replay the Reach from a ModRetro boot on a monitored SameBoy CGB-E."""

from argparse import ArgumentParser
from contextlib import ExitStack
import ctypes as ct
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
from PIL import Image

REACH = Path(__file__).resolve().parents[1]
ROOT = REACH.parents[1]
sys.path[:0] = [
    str(ROOT / "mine/campaign"),
    str(REACH / "rail"),
    str(REACH / "town"),
    str(REACH / "atlas"),
    str(REACH / "frontier"),
    str(REACH.parent / "undertaking-campaign/hardware"),
    str(REACH.parent / "undertaking-campaign/secondcore"),
]
import playtest
import commission
import enterprise
import panorama
import pans
import saturation
from compare import EXTRA, Native
from sameboy import BOOT_HASH, FIELDS, KEYS


APU = "apu_writes power_down triggers empty_obj_switches".split()
GUARD = playtest.STACK_FLOOR
BUTTONS = ("rail", "services", "panorama", "pans", "freight", "saturation")
PAGES = {"LINK", "LINES", "RIDE", "WORLD", "TOWN", "SERVICE", "ROLL", "RANGE", "SHIFT", "BLOCK"}


class Monitored(Native):
    """The existing monitor watches every post-boot SM83 instruction and
    checks the PPU gates at the instant of each write. Sample the actual
    LCD, OAM slots and cumulative stack low at every subsequent VBlank.
    """

    def __init__(self, lib, boot, *args, **kwargs):
        super().__init__(lib, boot, *args, **kwargs)
        lib.watch_audio()
        self.raw = np.empty((144, 160, 4), dtype=np.uint8)
        self.address = ct.c_void_p(self.raw.ctypes.data)
        self.started = None
        self.live = None
        self.stage = "power on"
        self.controls = {}
        self.watermarks, self.uniform, self.disabled = [], [], []
        self.objects = self.per_line = 0
        self.low = 0xe000
        self.cpu = (ct.c_uint32 * len(FIELDS))()

    @property
    def ndarray(self):
        # Expose RGB555 the way the cartridge's other LCD reader does.
        return self.raw & np.array([248, 248, 248, 255], dtype=np.uint8)

    @property
    def image(self):
        return Image.fromarray(self.ndarray)

    def button(self, name, delay):
        # Simultaneous A+B and staggered release need independent timers.
        self.controls[KEYS.index(name)] = delay

    def stats(self):
        result = {}
        for call, fields in ((self.lib.read_stats, FIELDS),
                             (self.lib.extra_stats, EXTRA),
                             (self.lib.apu_stats, APU)):
            words = (ct.c_uint32 * len(fields))()
            call(words)
            result.update(zip(fields, words))
        return result

    def inspect(self):
        lcdc = self.lib.peek(0xff40, 0)
        if not lcdc & 128:
            self.disabled.append(self.frame_count)
        if not (self.raw.view(np.uint32) != self.raw[0, 0].view(np.uint32)[0]).any():
            self.uniform.append(self.frame_count)
        if lcdc & 2:
            # Offscreen X still consumes a hardware slot. Count all 40 Y
            # entries and find the largest stack of intersecting sprites.
            height = 16 if lcdc & 4 else 8
            yy = (self.lib.peek(at, 0) for at in range(0xfe00, 0xfea0, 4))
            ys = sorted(y for y in yy if 16-height < y < 160)
            self.objects = max(self.objects, len(ys))
            first = 0
            for last, y in enumerate(ys):
                while ys[first] <= y-height:
                    first += 1
                self.per_line = max(self.per_line, last-first+1)
        self.lib.read_stats(self.cpu)
        if self.cpu[0] < self.low:
            self.low = self.cpu[0]
            self.watermarks.append(dict(frame=self.frame_count, sp=hex(self.low), input=self.stage))

    def tick(self, frames, *args):
        for _ in range(frames):
            self.lib.tick(sum(1 << k for k in self.controls))
            self.controls = {k: n-1 for k, n in self.controls.items() if n > 1}
            self.frame_count += 1
            self.lib.copy_pixels(self.address)
            if self.frame_count == 200:
                self.started = self.stats()
            elif self.frame_count > 200:
                self.inspect()

    def stop(self, save=False, ram_file=None):
        try:
            end = self.stats()
            data = ct.create_string_buffer(8192)
            if save:
                assert self.lib.save_image(data) == 0
                ram_file.write(data.raw)
            self.observation = dict(
                frames=self.frame_count, monitored_scanouts=self.frame_count-200,
                stack_floor=hex(GUARD), lowest_sp=hex(end["lowest_sp"]),
                reserve=end["lowest_sp"]-GUARD, new_lows=self.watermarks,
                max_visible_objects=self.objects, max_per_line=self.per_line,
                disabled=self.disabled, uniform=self.uniform, entered=self.live, counters=end,
                startup=self.started,
            )
        finally:
            self.lib.finish()


def check(result):
    stats = result["counters"]
    assert result["reserve"] >= 0 and result["max_visible_objects"] <= 40
    assert 0 < result["max_per_line"] <= 10
    # The handoffs during sign-up can use three uniform frames apiece.
    # From the first campaign page or restored journal onward no blank
    # screen is expected, even during a fresh map redraw.
    assert not result["disabled"] and result["entered"]
    uniform = result["uniform"]
    assert len(uniform) <= 9 and all(n < result["entered"] for n in uniform), uniform
    assert all(b-a > 3 for a, b in zip(uniform, uniform[3:])), uniform
    assert stats["double_speed"] and not stats["ram_enabled"]
    assert 0 < stats["rom_bank_max"] < 64
    assert stats["vram_writes"] and stats["palette_writes"] and stats["dma"]
    assert stats["lowest_sp"] >= GUARD
    for key in ("blocked_vram", "blocked_palette", "blocked_oam", "active_scroll",
                "active_dma", "clipped"):
        assert stats[key] == 0, (key, stats[key])
    assert stats["lcd_off"] == result["startup"]["lcd_off"]
    assert stats["active_lcdc"] == stats["empty_obj_switches"], stats


def busiest(folder, rom):
    """One completely paid network, all twelve orders, two journal slots."""
    lines, readings = {}, {}

    def build(t):
        t.launch(note=1, seed=0x51a7)
        t.travel(enterprise.CITY)
        t.shifts(earn=350)
        saturation.round_trip(t, lines, False)

    def contracts(t):
        t.check("TOWN")
        t.shifts(earn=325)
        for n in range(8, 20):
            h = t.station(n)
            enterprise.registered(t, n)
            t.nav("RIDE", h)
            t.act("TRAVEL", h)
            t.check("RANGE")
            t.pick(playtest.E["OP_ACTION"] + playtest.E["ACT_EXPLORE"], h, "NEWS")
            t.nav("SERVICE", n)
            t.act("CHARTER", n)
            assert "Every 3 shifts" in t.lines()[11]
        t.travel(enterprise.CITY)
        t.district(6)
        t.act("STUDY")
        t.obtain(enterprise.TONIC, 3)
        t.obtain(enterprise.COIL, 3)
        for n in (11, 12, 13, 17, 18, 19):
            enterprise.registered(t, n)
            t.act("SERVICE", n)
            assert "Running" in t.lines()[12]
        t.desk()
        t.nav("SHIFT")
        t.leaf(2)
        commission.stamp(t, "all-orders")
        before = readings["loaded"] = enterprise.record(t)
        assert before["contracts"] == before["freight"] == 0xfff
        assert before["rail"] == (1 << 190) - 1
        t.save("all-twelve")

    def dispatch(t):
        before = readings["loaded"]
        assert enterprise.record(t) == before
        saturation.review(t, lines, True)
        t.shifts(3)
        after = readings["delivered"] = enterprise.record(t)
        assert after["turn"] == before["turn"] + 3
        for good in (0, 1, 2):
            assert after["stock"][good] == min(99, before["stock"][good] + 1)
        for good in (enterprise.TONIC, enterprise.COIL):
            assert after["stock"][good] == before["stock"][good] - 3
        assert after["insight"] == min(before["insight"] + 3, 9)
        assert after["agitation"] >= min(before["agitation"] + 3, 255)
        # Each shift pays $9 fares, $4 for timber and both export
        # premiums, plus market prices that can move between shifts.
        assert after["receipts"] - before["receipts"] >= 3 * (9 + 4 + 10 + 13)
        # Recalculate the first removal on a dense graph with every
        # standing order still enabled, including those now out of stock.
        commission.atlas(t)
        t.point(t.station(18))
        t.key("a", "RIDE")
        t.pick("OP_PLAN", 18, "WORLD")
        t.point(t.station(17))
        edge = commission.pair(17, 18)
        t.key("a", "LINK")
        assert t.u("ref") == edge
        t.act("LIFT_LINE", edge)
        assert t.r("rail_data", 10) == 189
        assert enterprise.record(t)["freight"] == 0xfff

    proof = commission.cold_boots(folder, rom, False, build, contracts, dispatch)
    return dict(proof, **readings)


def exercise(case, folder, rom):
    if case == "rail":
        return commission.qualify(folder, rom=rom)
    if case == "services":
        with patch.object(enterprise, "ROM", rom):
            return enterprise.qualify(folder)
    if case == "panorama":
        return panorama.qualify(folder, rom=rom)
    if case == "pans":
        pans.verify(folder, rom)
        return json.loads((folder / "pans.json").read_text())
    if case == "saturation":
        return saturation.qualify(folder, rom=rom)
    if case == "freight":
        return busiest(folder, rom)
    raise ValueError(case)


def run(case, folder, rom, lib, boot, pyboot=None):
    folder.mkdir(parents=True, exist_ok=True)
    machines, pad, shots, journals = [], [], {}, []
    pyboy = playtest.PyBoy

    def start(*args, **kwargs):
        if pyboot:
            return pyboy(*args, bootrom=str(pyboot), **kwargs)
        core = Monitored(lib, boot, *args, **kwargs)
        machines.append(core)
        return core

    class Trace:
        command = ""

        def __init__(self, *args, **kwargs):
            kwargs["rom"] = rom
            super().__init__(*args, **kwargs)
            pad.append(self.buttons)

        def advance(self, frames):
            # The first press initializes HouseVideo. Its invalid flag
            # is undefined before that press. The C monitor stays live.
            if self.p.frame_count == 200:
                self.p.tick(frames)
            elif not pyboot and getattr(self, "frames", None) is not None:
                # SameBoy pauses as VBlank starts. The OBJ table still
                # describes this LCD image. PyBoy exposes the next scan's
                # objects, which is why Survey uses its pre-tick sample.
                for _ in range(frames):
                    super().advance(1)
                    self.frames[-1] = self.frames[-1][0], self.m[0xfe00:0xfea0]
            else:
                super().advance(frames)

        def key(self, button, *args, **kwargs):
            if not pyboot:
                self.p.stage = f"{self.page} {button} {self.command}".strip()
            return super().key(button, *args, **kwargs)

        def tap(self, button, *args, **kwargs):
            if not pyboot:
                self.p.stage = f"{self.page} {button}"
            return super().tap(button, *args, **kwargs)

        def act(self, action, arg=0, error=None):
            self.command = f"{action}({arg})"
            try:
                return super().act(action, arg, error)
            finally:
                self.command = ""

        def overlay(self, *args, **kwargs):
            if not pyboot:
                self.p.stage = f"{self.page} A+B"
            return super().overlay(*args, **kwargs)

        def stop(self):
            record, battery = super().stop()
            journals.append(record["journal_records"])
            (self.out / "journal.sav").write_bytes(battery)
            return record, battery

        def capture(self, name):
            super().capture(name)
            if not pyboot and name in ("welcome", "restored"):
                self.p.live = self.p.frame_count
            if self.page in PAGES:
                key = str((self.out / (name + ".png")).relative_to(folder))
                shots[key] = dict(page=self.page, frame=self.p.frame_count,
                                  oam=list(self.m[0xfe00:0xfe1c]))

    with ExitStack() as stack:
        stack.enter_context(patch.object(playtest, "PyBoy", start))
        module, cls = {
            "rail": (commission, "Run"), "services": (enterprise, "Run"),
            "panorama": (panorama, "Survey"), "pans": (pans, "AtlasRun"),
            "saturation": (commission, "Run"),
            "freight": (commission, "Run"),
        }[case]
        watch = type("Watching", (Trace, getattr(module, cls)), {})
        stack.enter_context(patch.object(module, cls, watch))
        proof = exercise(case, folder, rom)
    if not pyboot:
        proof.pop("pyboy", None)
    (folder / "shots.json").write_text(json.dumps(shots, indent=2) + "\n")
    (folder / "route.json").write_text(json.dumps(proof, indent=2) + "\n")
    (folder / "pad.json").write_text(json.dumps(pad) + "\n")
    observations = [machine.observation for machine in machines]
    (folder / "monitor.json").write_text(json.dumps(observations, indent=2) + "\n")
    for sample in observations:
        check(sample)
    return dict(boots=observations, buttons=[[press[1:] for press in seq] for seq in pad],
                shots=shots, journals=journals)


def rgb555(path):
    with Image.open(path) as image:
        assert image.size == (160, 144)
        return np.asarray(image.convert("RGB")) >> 3


def compare_lcd(folder, key, py):
    native = rgb555(folder/"sameboy"/key)
    other = rgb555(folder/"pyboy"/key)
    y, x = np.where(np.any(native != other, axis=2))
    result = dict(page=py["page"], changed=len(x))
    if not len(x):
        return result

    # A different number of VBlanks can elapse before a page settles.
    # On the wide chart the running light can advance one pixel. Check
    # the exact five coloured samples at both ends. No rectangular mask.
    row, col, tile, attr = py["oam"][24:28]
    assert py["page"] == "WORLD" and tile == 26 and attr & 7 == 3, key
    cx, cy = col - (4 if attr & 32 else 5), row - 13

    def light(image, u, v):
        if not (0 < u < 159 and 0 < v < 143):
            return set()
        ring = {(u-1, v), (u+1, v), (u, v-1), (u, v+1)}
        if tuple(image[v, u]) == (31, 30, 21) and all(
                tuple(image[j, i]) == (3, 1, 4) for i, j in ring):
            return ring | {(u, v)}
        return set()

    first = light(other, cx, cy)
    assert first, key
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if not (dx or dy):
                continue
            second = light(native, cx+dx, cy+dy)
            if second and set(zip(x, y)) <= first | second:
                return dict(result, train_step=[dx, dy])
    raise AssertionError(("LCD difference beyond a train step", key, len(x)))


def compare(folder, py, native):
    assert py.keys() == native.keys()
    result = {}
    for key in py:
        assert py[key]["page"] == native[key]["page"]
        result[key] = compare_lcd(folder, key, py[key])
    (folder/"comparison.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions to run the qualification")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("monitor", type=Path)
    parser.add_argument("vmem", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--rom", type=Path, default=playtest.ROM)
    parser.add_argument("--cases", nargs="+", choices=BUTTONS, default=BUTTONS)
    parser.add_argument("--native-only", action="store_true")
    args = parser.parse_args()
    boot = bytes.fromhex(args.vmem.read_text())
    assert sha256(boot).hexdigest() == BOOT_HASH
    lib = ct.CDLL(str(args.monitor.resolve()))
    rom = args.rom.resolve()
    header = rom.read_bytes()
    assert len(header) == 1 << 20 and header[0x147:0x14a] == bytes((0x1b, 5, 2))
    assert playtest.read_symbols(rom.with_suffix(".noi"))["_reading"] + 64 <= GUARD
    report = dict(rom_sha256=playtest.digest(rom),
                  symbols_sha256=playtest.digest(rom.with_suffix(".noi")),
                  monitor_sha256=playtest.digest(args.monitor), boot_sha256=BOOT_HASH,
                  sameboy="1.0.5 CGB-E", pyboy=version("pyboy"), cases={})
    with TemporaryDirectory() as temp:
        pyboot = Path(temp) / "boot.bin"
        pyboot.write_bytes(boot + bytes([255])*256)
        for case in args.cases:
            dest = args.folder / case
            print("Running", case, flush=True)
            native = run(case, dest/"sameboy", rom, lib, boot)
            boots = native["boots"]
            entry = report["cases"][case] = dict(boots=boots, journals=native["journals"],
                                                 presses=sum(map(len, native["buttons"])))
            if not args.native_only:
                py = run(case, dest/"pyboy", rom, lib, boot, pyboot)
                assert py["buttons"] == native["buttons"]
                assert py["journals"] == native["journals"]
                entry["images"] = compare(dest, py["shots"], native["shots"])
            assert playtest.digest(rom) == report["rom_sha256"]
            assert playtest.digest(rom.with_suffix(".noi")) == report["symbols_sha256"]
            (args.folder/"audit.json").write_text(json.dumps(report, indent=2) + "\n")
            print("PASS", case, sum(b["frames"] for b in boots), "frames,",
                  min(b["reserve"] for b in boots), "bytes spare", flush=True)


if __name__ == "__main__":
    main()
