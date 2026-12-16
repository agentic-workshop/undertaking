#!/usr/bin/env python3
"""Repeat the Hours qualification sky route with the pit dial in the Window."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys
from time import monotonic

import numpy as np

MINE = Path(__file__).resolve().parents[4] / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

import deep_test
from deep_test import Deep, Lens
from native import DISPATCH, FIELD
from playtest import Run, intro

SKIES = ("scarlet", "aurora", "violet", "copper")
SEEDS = (0x51A7, 0x11A7, 0xD1A7, 0x91A7)
PHASES = ("noon", "sunset", "night", "dawn")
DAY_STEPS = 192
BANDS = 10
BAND_HEIGHT = 4
PALETTE = 6
LCD_ON, BG_MAP_HIGH, WIN_ON, OBJ_ON = 0x80, 0x08, 0x20, 0x02

# A scanline needs at least 12 uncovered color-zero pixels to be judged.
# Compare 3/4 of them so an animated sprite or tile can cross a small part of a line.
MIN_PIXELS = 12
X = np.arange(160, dtype=np.int16)[None, :]


def read_linked(rom, symbols, name, length):
    value = symbols[name]
    bank, address = value >> 16, value & 0xFFFF
    assert bank and 0x4000 <= address and address + length <= 0x8000, (name, value)
    base = bank * 0x4000 + (address - 0x4000)
    span = rom[base:base + length]
    assert len(span) == length, name
    return span


def palette_data(rom, symbols):
    row_bytes = DAY_STEPS * (3 + BANDS) * 2
    colors = read_linked(rom, symbols, "_settlement_sky_colors", row_bytes)
    colors += read_linked(rom, symbols, "_weather_colors", row_bytes * 3)
    words = np.frombuffer(colors, "<u2").reshape(4, DAY_STEPS, 3 + BANDS)
    assert words.max() < 0x8000
    rgb = (words[..., None] >> np.arange(0, 15, 5)) & 31
    assert np.max(np.abs(rgb - np.roll(rgb, 1, axis=1))) == 1
    assert np.all(np.diff(rgb[:, :, 3:] @ [.299, .587, .114], axis=2) > 0)
    return words, sha256(colors).hexdigest()


def scanout_state(run):
    """Capture the map, patterns and OAM before this frame scans out.

    By the time tick returns, VBlank can have installed the next OAM
    while the LCD buffer still contains objects from the completed frame.
    """
    m = run.m
    vram = [np.frombuffer(bytes(m[bank, 0x8000:0x9C00]), np.uint8) for bank in (0, 1)]
    return m[0xFF40], vram, m[0xFE00:0xFEA0]


def exclude_opaque_objects(mask, vram, oam):
    """Remove only pixels where an opaque, selected OBJ covers BG color zero."""
    height = len(mask)
    selected = np.zeros(height, dtype=np.uint8)
    for oy, ox, tile, attr in zip(oam[0::4], oam[1::4], oam[2::4], oam[3::4]):
        top, left = oy - 16, ox - 8
        lines = np.arange(max(0, top), min(height, top + 8))
        visible = lines[selected[lines] < 10]
        selected[lines] += 1  # X clipping does not free a scanline slot.
        if not visible.size or not 0 < ox < 168:
            continue
        offsets = visible - top
        row = 7 - offsets if attr & 0x40 else offsets
        coords = np.arange(max(0, left), min(160, left + 8))
        columns = coords - left
        bits = columns if attr & 0x20 else 7 - columns
        bank = vram[(attr >> 3) & 1]
        address = tile * 16 + row * 2
        ink = bank[address] | bank[address + 1]
        mask[np.ix_(visible, coords)] &= ((ink[:, None] >> bits) & 1) == 0


def sky_pixels(run, scale, positions):
    """Return actual scanout and mask color zero of the weather BG palette.

    Read the signed CGB BG patterns, both tilemap planes, flips, window and
    OAM. Shade zero is the entry rewritten by the LYC interrupt each band.
    """
    lcdc, vram, oam = run.scanout
    assert not lcdc & (BG_MAP_HIGH | 0x10 | 0x04), ("mine map or tile mode", lcdc)
    height = min(len(positions), BANDS * BAND_HEIGHT * scale)
    y = np.arange(height, dtype=np.int16)[:, None]
    sx, sy, wx, wy = np.asarray(positions[:height], dtype=np.int16).T[:, :, None]
    px, py = (X + sx) & 255, (y + sy) & 255
    index = 0x1800 + (py // 8) * 32 + px // 8
    tile, attr = vram[0][index].astype(np.int16), vram[1][index]
    row = np.where(attr & 0x40, 7 - (py & 7), py & 7)
    bit = np.where(attr & 0x20, px & 7, 7 - (px & 7))
    offset = 0x800 + (tile ^ 0x80) * 16 + row * 2
    ink0 = vram[0][offset] | vram[0][offset + 1]
    ink1 = vram[1][offset] | vram[1][offset + 1]
    ink = np.where(attr & 8, ink1, ink0)
    band = (y + sy) // (BAND_HEIGHT * scale)
    mask = ((attr & 7) == PALETTE) & (((ink >> bit) & 1) == 0) & (band < BANDS)
    if lcdc & WIN_ON:
        mask &= (y < wy) | (X < wx)
    if lcdc & OBJ_ON:
        exclude_opaque_objects(mask, vram, oam)
    rgb = run.p.screen.ndarray[:height, :, :3].astype(np.uint16) >> 3
    pixels = (rgb << np.arange(0, 15, 5, dtype=np.uint16)).sum(axis=2, dtype=np.uint16)
    return pixels, mask, np.minimum(band, BANDS - 1)[:, 0]


def timing(intervals):
    if not intervals:
        return dict(count=0)
    intervals = sorted(intervals)
    return dict(count=len(intervals), min=intervals[0],
                p95=intervals[(len(intervals) * 95 - 1) // 100], max=intervals[-1])


class Probe(Deep):
    def __init__(self, out, rom, seed):
        self.watch = False
        self.stage = "opening"
        self.result = dict(seed=f"{seed:04X}", district=SKIES[(seed >> 14) ^ 1], stages={})
        self.previous = None
        self.tick_edge = None
        self.intervals = {}
        self.steps = {}
        self.scrolls = {}
        self.issues = []
        self.checkpoints = {}
        self.detail_pixels = {}
        Run.__init__(self, out, rom=rom)
        deep_test.ROM = rom
        self.lens = Lens(self)
        self.colors, self.palette_digest = palette_data(rom.read_bytes(), self.s)
        self.district = (seed >> 14) ^ 1

    def capture(self, _name):
        # The shared guided opening route also requests screenshots.
        pass

    def stage_counts(self):
        return self.result["stages"].setdefault(self.stage, Counter())

    def record_issue(self, scale, tick, positions, step, bad, counts, hits, pixels, mask, band):
        count = int(bad.sum())
        self.stage_counts().update(bad_frames=1, bad_lines=count)
        if any(issue["stage"] == self.stage for issue in self.issues):
            return
        scanlines = []
        for line in np.flatnonzero(bad):
            actual = Counter(int(color) for color in pixels[line, mask[line]])
            scanlines.append(dict(y=int(line), expected=f"{self.colors[self.district, step, 3 + band[line]]:04X}",
                                  actual={f"{color:04X}": n for color, n in actual.most_common(4)},
                                  checked=int(counts[line]), matching=int(hits[line])))
        name = f"{self.stage}-first-line-mismatch.png"
        image = self.out / name
        self.p.screen.image.save(image)
        self.issues.append(dict(stage=self.stage, scale=scale, frame=self.p.frame_count,
                                tick=tick, scroll=positions[0][:2], step=int(step),
                                cursor=self.m[self.ui:self.ui + 2], image=name,
                                png_sha256=intro.digest(image), scanlines=scanlines))

    def observe_sky(self, scale, tick, positions):
        pixels, mask, band = sky_pixels(self, scale, positions)
        counts = mask.sum(axis=1)
        checked = counts >= MIN_PIXELS
        stats = self.stage_counts()
        if not checked.any():
            stats.update(occluded_frames=1)
            return
        # The ROM advances 3 ramp steps per 4 simulation ticks. LCD latching
        # and the subframe can place scanout just to either side of that tick.
        base = (tick & 255) * 3 // 4
        options = (base + np.array([0, -1, 1, -2, 2])) % DAY_STEPS
        expected = self.colors[self.district, options[:, None], band + 3]
        hits = ((pixels[None, :, :] == expected[:, :, None]) & mask).sum(axis=2)
        best = int(np.argmax(hits[:, checked].sum(axis=1)))
        step, hits = int(options[best]), hits[best]
        bad = checked & (hits * 4 < counts * 3)
        stats.update(checked_frames=1, checked_lines=int(checked.sum()),
                     checked_pixels=int(counts[checked].sum()))
        self.steps.setdefault(self.stage, set()).add(step)
        for b in np.unique(band[checked]):
            stats[f"band_{b}_lines"] += int((checked & (band == b)).sum())
        if bad.any():
            self.record_issue(scale, tick, positions, step, bad, counts, hits, pixels, mask, band)

    def observe_frame(self):
        stats = self.stage_counts()
        stats.update(lcd_frames=1)
        lcdc = self.scanout[0]
        assert lcdc & LCD_ON, ("LCD off", self.stage, self.p.frame_count)
        tick = self.state(intro.CLOCK)
        scale = self.lens.view()["scale"]
        field = not self.house(intro.PAGE)
        active = field and self.m[self.ui + 5] == FIELD and not lcdc & BG_MAP_HIGH
        key = (self.stage, scale)
        if self.previous == (key, tick - 1) and active:
            if self.tick_edge is not None:
                self.intervals.setdefault(self.stage, []).append(self.p.frame_count - self.tick_edge)
            self.tick_edge = self.p.frame_count
        elif not active or self.previous is None or self.previous[0] != key:
            self.tick_edge = None
        self.previous = (key, tick) if active else None
        if not field:
            stats.update(house_frames=1)
            return
        positions = self.p.screen.tilemap_position_list
        sx, sy, _, wy = positions[0]
        if lcdc & BG_MAP_HIGH:
            stats.update(shutter_frames=1)
            return
        if scale != 1 or self.m[self.s["_mine_zoom_switching"]] or wy != 128:
            return
        self.scrolls.setdefault(self.stage, set()).add(sy)
        if sy >= BANDS * BAND_HEIGHT:
            stats.update(below_sky_frames=1)
            return
        assert sx == 0 and sy % 8 == 0, (self.stage, self.p.frame_count, positions[0])
        self.observe_sky(1, tick, positions)

    def advance(self, frames):
        if not self.watch:
            return Run.advance(self, frames)
        for _ in range(frames):
            self.scanout = scanout_state(self)
            Run.advance(self, 1)
            self.observe_frame()

    def ready(self, scale):
        return self.settled_mine() and self.lens.view()["scale"] == scale

    def button(self, key, frames=4):
        self.buttons.append((self.p.frame_count, key, frames))
        self.p.button(key, delay=frames)

    def hold(self, key, frames):
        self.button(key, frames)
        self.advance(frames + 5)
        self.wait(lambda: self.ready(1), 90)

    def zoom_at_surface(self, scale):
        start = self.p.frame_count
        self.button("a")
        self.button("b")
        self.advance(5)
        self.wait(lambda: self.ready(scale), 180)
        elapsed = self.p.frame_count - start
        assert self.m[self.ui:self.ui + 2] == [10, 0]
        self.advance(4)
        return elapsed

    def route(self, seed):
        self.launch(seed=seed)
        self.enter()
        assert self.state(intro.SEED) == seed
        self.goto(10, 0)
        self.watch = True

        self.stage = "hold-and-tap"
        self.hold("left", 25)
        assert self.m[self.ui] <= 8
        self.hold("right", 25)
        self.goto(10, 0)

        self.stage = "scroll"
        self.goto(10, 15)
        self.hold("down", 70)
        assert self.p.screen.tilemap_position_list[0][1] >= 40
        # Below the sky, only the dial may have a raster event pending.
        expected = (3, 103) if "_shift_dial_draw" in self.s else (0xFF,)
        assert self.m[0xFF45] in expected
        self.hold("up", 150)
        self.goto(10, 0)
        assert self.p.screen.tilemap_position_list[0][1] == 0
        assert self.m[0xFF45] == 3
        assert {0, 8, 16, 24, 32, 40} <= self.scrolls["scroll"]

        self.stage = "mine-command"
        # Release the held direction and press Select on that same LCD frame.
        self.buttons.append((self.p.frame_count, "left", 20))
        self.p.button_press("left")
        self.advance(20)
        start = self.p.frame_count
        self.p.button_release("left")
        self.button("select")
        self.wait(lambda: self.ready(1) and self.m[self.ui + 5] == DISPATCH, 90)
        opening_frames = self.p.frame_count - start
        text = self.lens.menu_text()
        assert text[0].strip() == "MINE COMMAND", text
        tick = self.state(intro.CLOCK)
        self.advance(12)
        assert tick == self.state(intro.CLOCK), "mine clock advanced inside Mine Command"
        start = self.p.frame_count
        self.button("select")
        self.wait(lambda: self.ready(1) and self.m[self.ui + 5] == FIELD, 90)
        self.checkpoints["mine-command"] = dict(open_frames=opening_frames,
                                               close_frames=self.p.frame_count - start,
                                               pause_tick=tick, title=text[0].strip())
        self.goto(10, 0)

        # Cross each lighting boundary. Fixed field ticks align the emulators
        # even when the guided opening or cursor route takes a different frame count.
        begin_tick = self.state(intro.CLOCK)
        first = (begin_tick // 64 + 1) * 64
        for target in range(first, first + 256, 64):
            phase = PHASES[(target // 64) % len(PHASES)]
            self.stage = f"fade-into-{phase}"
            self.tick(target + 3)
            assert len(self.steps[self.stage]) >= 40, self.stage
            self.stage = f"lens-{phase}"
            into = self.zoom_at_surface(3)
            self.stage = f"detail-{phase}"
            detail = self.detail_pixels[phase] = []
            for sample_tick in range(target + 3, target + 7):
                self.tick(sample_tick)
                self.advance(2)
                self.wait(lambda: self.ready(3), 60)
                tick = self.state(intro.CLOCK)
                assert tick == sample_tick, (self.stage, sample_tick, tick)
                self.observe_sky(3, tick, self.p.screen.tilemap_position_list)
                frame = self.p.screen.ndarray.copy()
                frame[4:28, 136:] = frame[104:128, 136:] = 0
                detail.append(dict(tick=tick, lcd_sha256=sha256(frame.tobytes()).hexdigest()))
            assert self.stage_counts()["checked_frames"] == len(detail), self.stage
            self.stage = f"lens-{phase}"
            out = self.zoom_at_surface(1)
            assert self.stage_counts()["shutter_frames"] >= 2
            self.checkpoints[self.stage] = dict(to_3x_frames=into, to_1x_frames=out)
        self.watch = False
        for stage in ("hold-and-tap", "scroll", "mine-command"):
            assert self.result["stages"][stage]["checked_frames"] > 20, stage

    def report(self):
        for stage, stats in self.result["stages"].items():
            stats["steps_observed"] = len(self.steps.get(stage, ()))
            if stage in self.scrolls:
                stats["scroll_y"] = sorted(self.scrolls[stage])
            if stage in self.intervals:
                stats["active_tick_frames"] = timing(self.intervals[stage])
        pads = [dict(frame=frame, button=button, hold_frames=duration[0] if duration else 4)
                for frame, button, *duration in self.buttons]
        return dict(**self.result, palette_sha256=self.palette_digest, detail_pixels=self.detail_pixels,
                    checkpoints=self.checkpoints, first_line_mismatches=self.issues, pad_events=pads)


def exercise(rom, out):
    started = monotonic()
    routes = []
    for seed in SEEDS:
        run = Probe(out / f"{seed:04X}", rom, seed)
        route_error = None
        try:
            run.route(seed)
        except AssertionError as error:
            route_error = str(error)
        finally:
            routes.append(dict(**run.report(), route_error=route_error))
            run.p.stop(save=False)
        print(f"{rom.parent.name} {seed:04X}: {len(run.issues)} stage(s) with a line mismatch"
              + (f"; {route_error}" if route_error is not None else ""), flush=True)
    return dict(rom_sha256=intro.digest(rom), symbols_sha256=intro.digest(rom.with_suffix(".noi")),
                duration_seconds=round(monotonic() - started, 2), routes=routes)


def changes(control, candidate):
    errors = []
    for before, after in zip(control["routes"], candidate["routes"]):
        seed = after["seed"]
        for role, route in (("baseline", before), ("candidate", after)):
            if route["route_error"] is not None:
                errors.append([seed, role, route["route_error"]])
        if before["palette_sha256"] != after["palette_sha256"]:
            errors.append([seed, "linked palette bytes changed"])
        if before["detail_pixels"] != after["detail_pixels"]:
            errors.append([seed, "paired 3× LCD snapshots differ outside the dial"])
        for stage, current in after["stages"].items():
            prior = before["stages"].get(stage, {})
            for measure in ("bad_frames", "bad_lines"):
                if current.get(measure, 0) > prior.get(measure, 0):
                    errors.append([seed, stage, measure, prior.get(measure, 0), current[measure]])
            prior_timing = prior.get("active_tick_frames", {})
            current_timing = current.get("active_tick_frames", {})
            for measure in ("p95", "max"):
                if current_timing.get(measure, 0) > prior_timing.get(measure, 0):
                    errors.append([seed, stage, "tick " + measure,
                                   prior_timing.get(measure), current_timing[measure]])
        for label, check in after["checkpoints"].items():
            prior = before["checkpoints"].get(label, {})
            for measure, frames in check.items():
                if measure.endswith("_frames") and frames > prior.get(measure, 0):
                    errors.append([seed, label, measure, prior.get(measure), frames])
    return errors


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    for path in (args.baseline, args.rom):
        assert path.is_file() and path.with_suffix(".noi").is_file(), path
    control = exercise(args.baseline.resolve(), args.out / "baseline")
    candidate = exercise(args.rom.resolve(), args.out / "candidate")
    errors = changes(control, candidate)
    report = dict(edition="The House of Hours", pyboy=version("pyboy"),
                  baseline=control, candidate=candidate, exceptions=errors,
                  verdict="regression" if errors else "no regression observed")
    (args.out / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"{report['verdict']}: {args.out / 'comparison.json'}")
    return bool(errors)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled")
    sys.exit(main())
