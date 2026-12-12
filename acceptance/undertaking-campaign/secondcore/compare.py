#!/usr/bin/env python3
"""Play the developed shaft on PyBoy and SameBoy from cold boot using the pad."""
from argparse import ArgumentParser
from contextlib import redirect_stdout
import ctypes as ct
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hardware"))
from sameboy import BOOT_HASH, Console, playtest
from campaign.deep_test import Deep, DISPATCH

EXTRA = ("samples peak clipped lcd_off direct_oam blocked_oam active_scroll "
         "dma active_dma active_lcdc").split()
# The tutorial now runs to tick 32 even if we leave at once. Allow both
# cores to complete their orders before comparing a full, settled frame.
SYNC_TICK = 112
SCENES = ("eight", "east", "twelve", "twelve-detail", "synchronized")


class Native(Console):
    """Read either VRAM plane to decode the menu and gauges from cartridge tiles."""

    def __init__(self, lib, boot, *a, **kw):
        super().__init__(lib, boot, False, *a, **kw)
        lib.monitor()

    def __getitem__(self, key):
        if isinstance(key, tuple) and isinstance(key[1], slice):
            bank, bounds = key
            assert bank in (0, 1) and 0x8000 <= bounds.start <= bounds.stop <= 0xa000
            buf = ct.create_string_buffer(bounds.stop-bounds.start)
            self.lib.read_vram(buf, bank, bounds.start, len(buf))
            return list(buf.raw)
        return super().__getitem__(key)

    def stats(self):
        values = (ct.c_uint32*len(EXTRA))()
        self.lib.extra_stats(values)
        return {**super().stats(), **dict(zip(EXTRA, values))}


class Route(Deep):
    def __init__(self, folder):
        super().__init__(folder)
        self.native = isinstance(self.p, Native)
        self.windows = []
        self.window = None
        self.in_mine = False

    def capture(self, name):
        if name in SCENES:
            super().capture(name)

    def advance(self, frames):
        if self.p.frame_count == 200 and self.native:
            # The transient HouseVideo bytes before its first initialization
            # are undefined. The C observer still watches the PPU here.
            self.p.tick(frames)
            return
        if not self.in_mine:
            return super().advance(frames)
        for _ in range(frames):
            super().advance(1)
            assert self.m[0xff40] & 128 and not self.m[self.s["_mine_zoom_failure"]]
            self.oam()
            if self.window is not None:
                self.inspect_switch()

    def inspect_switch(self):
        w = self.window
        image = self.p.screen.image
        elapsed = self.p.frame_count-w["start"]
        assert elapsed < 80, w
        # Check actual scanout. The first latched map is sometimes one
        # VBlank ahead of the picture returned by the emulator.
        blank = len(image.crop((0, 0, 160, 128)).getcolors(32768)) == 1
        if blank:
            assert len(image.crop((0, 128, 160, 144)).getcolors(32768)) > 1
            w["uniform_field_frames"].append(elapsed)
        if self.lens.view()["scale"] == w["target"] and not blank:
            if "first_visible" not in w:
                w["first_visible"] = elapsed
                path = self.out / f"switch-{len(self.windows)}.png"
                image.save(path)
                w["sha256"] = playtest.digest(path)
                return
            assert not w["uniform_field_frames"] or max(w["uniform_field_frames"]) < w["first_visible"]
            if self.native:
                w["pcm_peak"] = self.p.lib.take_peak()
            self.window = None

    def pad(self, button):
        zoom = (button == "a" and self.m[self.ui+5] == DISPATCH
                and self.m[self.ui+3] == 3)
        if zoom:
            assert self.window is None
            w = dict(start=self.p.frame_count, target=4-self.lens.view()["scale"], uniform_field_frames=[])
            self.window = w
            self.windows.append(w)
            if self.native:
                self.p.lib.take_peak()
        result = super().pad(button)
        if zoom:
            w["settled"] = self.p.frame_count-w["start"]
        return result

    def run(self):
        self.launch()
        self.capitalize(675)
        start = self.p.stats() if self.native else {}
        self.objects = self.scanline = 0
        self.in_mine = True
        for tech in ("EXTRACTION", "GUNNERY", "HAULAGE", "ARMOUR"):
            self.buy(tech)
        for item in (("ARMOUR LIFT", 10, 4), ("BOILER", 12, 4), ("TURRET", 9, 8),
                     ("ARC TURRET", 9, 8), ("HEAVY DRILL", 7, 8), ("RAIL", 7, 8),
                     ("FAST CART", 8, 8)):
            self.buy(*item)
        self.sink(12)
        self.drift(8, 11, 16, [12, 15], 15,
                   [(12, "DRILL"), (13, "BOILER"), (14, "HEAVY DRILL"), (15, "TURRET")])
        self.drift(8, 6, 2, [5, 2], 3,
                   [(6, "BOILER"), (5, "HEAVY DRILL"), (4, "TURRET"), (3, "DRILL")])
        self.goto(10, 6)
        self.shot("eight")
        self.zoom()
        self.goto(13, 9)
        self.shot("east")
        self.zoom()
        # The cores settle a shutter a frame apart. Start the last two
        # galleries on the same bell so the boiler and drills installed
        # there have worked the same number of ticks at comparison.
        self.tick(80)
        assert self.state(playtest.intro.CLOCK) == 80
        self.drift(12, 9, 3, [8, 4], 4, [(8, "TURRET"), (6, "BOILER"), (3, "HEAVY DRILL")])
        self.drift(12, 11, 15, [12, 15], 14, [(11, "TURRET"), (15, "HEAVY DRILL")])
        self.goto(10, 10)
        # Sample both gauges after the same fuel and payroll events.
        self.tick(106)
        self.shot("twelve")
        self.zoom()
        self.shot("twelve-detail")
        self.tick(SYNC_TICK)
        self.shot("synchronized")
        # Keep the cartridge running for two more scanouts of the same
        # tick to check whether the first comparison saw a pending redraw.
        self.advance(2)
        assert self.state(playtest.intro.CLOCK) == SYNC_TICK
        self.p.screen.image.save(self.out / "held.png")
        assert len(self.orders) == 75, len(self.orders)
        (self.out / "orders.json").write_text(json.dumps(self.orders)+"\n")
        assert [w["target"] for w in self.windows] == [3, 1, 3] and self.window is None
        assert len(self.mine_views["twelve-detail"]["machines"]) == 18
        assert self.mine_views["synchronized"]["mine"]["tick"] == SYNC_TICK
        report = dict(frames=self.p.frame_count, max_oam=self.objects,
                      max_sprites_per_line=self.scanline, switches=self.windows)
        if self.native:
            end = self.p.stats()
            delta = {k: end[k]-start[k] for k in
                     "vram_writes palette_writes dma direct_oam lcd_off blocked_vram blocked_palette "
                     "blocked_oam active_scroll active_dma active_lcdc samples clipped".split()}
            assert all(delta[k] == 0 for k in ("lcd_off", "blocked_vram", "blocked_palette",
                                               "blocked_oam", "active_scroll", "active_dma",
                                               "active_lcdc", "clipped")), delta
            assert delta["samples"] and 0 < end["peak"] < 32767
            report.update(field=delta, all_frames=end)
        return report


def pixel_delta(py, same, name):
    # Normalize the emulator output conventions to native RGB555.
    def read(run):
        with Image.open(run.out / (name+".png")) as image:
            return np.asarray(image)[:, :, :3] >> 3
    diff = np.any(read(py) != read(same), axis=2)
    return dict(field_pixels_different=int(diff[:128].sum()), hud_pixels_different=int(diff[128:].sum()),
                pyboy_sha256=playtest.digest(py.out/(name+".png")),
                sameboy_sha256=playtest.digest(same.out/(name+".png")))


def compare(py, same, name):
    a = py.mine_views[name]
    b = same.mine_views[name]
    for key in ("scale", "x", "y", "reticle", "hud", "fallback_reason"):
        assert a["view"][key] == b["view"][key], (name, key)
    assert a["depth"] == b["depth"] == 12
    assert a["mine"]["cash"] == b["mine"]["cash"]
    assert len(a["machines"]) == len(b["machines"])
    if name == "synchronized":
        assert a == b, {k:(a[k], b[k]) for k in a if a[k]!=b[k]}
    return dict(camera=a["view"]["scale"], origin=[a["view"]["x"], a["view"]["y"]],
                reticle=a["view"]["reticle"], machines=len(a["machines"]),
                simulation_equal=a == b, pyboy_tick=a["mine"]["tick"], sameboy_tick=b["mine"]["tick"],
                **pixel_delta(py, same, name))


def qualify(lib, boot, folder):
    assert sha256(boot).hexdigest() == BOOT_HASH
    result = dict(rom_sha256=playtest.digest(playtest.ROM), boot_sha256=BOOT_HASH,
                  sameboy_version="1.0.5 CGB-E", pyboy_version=version("pyboy"))
    py = Route(folder/"pyboy")
    try:
        result["pyboy"] = py.run()
    finally:
        py.p.stop(save=False)
    with patch.object(playtest, "PyBoy", lambda *a, **kw: Native(lib, boot, *a, **kw)):
        same = Route(folder/"sameboy")
        try:
            result["sameboy"] = same.run()
        finally:
            lib.finish()
    assert [row[2:] for row in py.orders] == [row[2:] for row in same.orders]
    assert [b for _, b in py.buttons] == [b for _, b in same.buttons]
    pad = folder / "pad.csv"
    pad.write_text("pyboy_frame,sameboy_frame,button\n"+"".join(
        f"{left},{right},{button}\n" for (left, button), (right, _) in zip(py.buttons, same.buttons)))
    result.update(buttons=len(py.buttons), hold_frames=4, orders=len(py.orders), pad_sha256=playtest.digest(pad))
    result["captures"] = {name: compare(py, same, name) for name in SCENES}
    for name in ("switch-1", "switch-2", "switch-3", "held"):
        result["captures"][name] = pixel_delta(py, same, name)
    state = json.dumps(py.mine_views["synchronized"], sort_keys=True)
    result[f"matched_tick_{SYNC_TICK}_sha256"] = sha256(state.encode()).hexdigest()
    return result


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Replay requires Python assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("monitor", type=Path)
    parser.add_argument("vmem", type=Path)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    observer = ct.CDLL(str(args.monitor.resolve()))
    with redirect_stdout(sys.stderr):
        report = qualify(observer, bytes.fromhex(args.vmem.read_text()), args.folder)
    print(json.dumps(report, indent=2))
