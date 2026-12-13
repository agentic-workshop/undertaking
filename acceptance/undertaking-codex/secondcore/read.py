#!/usr/bin/env python3
"""Compare the illustrated reader on two CGB cores from power on. Pad input only."""

from argparse import ArgumentParser
from contextlib import redirect_stdout
import ctypes as ct
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image
from pyboy import PyBoy

campaign = Path(__file__).resolve().parents[2] / "undertaking-campaign"
sys.path[:0] = [str(campaign / "hardware"), str(campaign / "secondcore")]
from sameboy import BOOT_HASH, KEYS, playtest
from compare import Native

ROM = playtest.ROM
CATALOGUE = ROM.with_name("codex.json")
HOLD = 4
APU = ("apu_writes", "power_down", "triggers", "empty_obj_switches")
COUNTERS = (
    "vram_writes palette_writes direct_oam dma blocked_vram blocked_palette "
    "blocked_oam active_dma active_scroll active_lcdc empty_obj_switches lcd_off ram_writes ram_reads "
    "samples clipped apu_writes power_down triggers"
).split()


class Observed(Native):
    def __init__(self, monitor, boot, rom):
        super().__init__(monitor, boot, BytesIO(rom.read_bytes()), ram_file=None)
        monitor.watch_audio()

    def button(self, name, delay):
        self.mask = sum(1 << KEYS.index(k) for k in name.split("+"))
        self.hold = delay

    def stats(self):
        values = (ct.c_uint32 * len(APU))()
        self.lib.apu_stats(values)
        return dict(super().stats(), **dict(zip(APU, values)))


def change(a, b):
    return {key: b[key] - a[key] for key in COUNTERS}


def lcd(image):
    assert image.size == (160, 144)
    return np.asarray(image)[:, :, :3] >> 3


class Route:
    def __init__(self, player, folder, records, rom):
        self.p, self.m, self.out, self.records = player, player.memory, folder, records
        self.native = isinstance(player, Observed)
        self.s = playtest.read_symbols(rom.with_suffix(".noi"))
        self.ui = self.s["_ui"]
        self.album = self.s["_album"]
        self.stack_floor = playtest.STACK_FLOOR if "_reach_cell" in self.s else 0xDC40
        self.ids = {r["key"]: r["id"] for r in records}
        self.out.mkdir(parents=True, exist_ok=True)
        self.buttons, self.photos, self.peaks = [], {}, []
        self.playing = False
        self.lcd_disabled, self.blank = [], []
        self.objects = self.scanline = 0
        self.low = 0xE000
        self.p.set_emulation_speed(0)

    def advance(self):
        self.p.tick(1, True, True)
        if self.native:
            self.peaks.append(self.p.lib.take_peak())
        else:
            self.peaks.append(int(np.abs(self.p.sound.ndarray.astype(np.int16)).max(initial=0)))
        if not self.playing:
            return
        if not self.m[0xFF40] & 128:
            self.lcd_disabled.append(self.p.frame_count)
        if self.p.screen.image.getcolors(1):
            self.blank.append(self.p.frame_count)
        self.low = min(self.low, self.p.register_file.SP)
        assert self.low >= self.stack_floor
        # Sample the entire OAM, including off-edge objects that occupy a slot.
        if self.m[0xFF40] & 2:
            height = 16 if self.m[0xFF40] & 4 else 8
            y = self.m[0xFE00:0xFEA0][::4]
            rows = [0] * 144
            self.objects = max(self.objects, sum(16 - height < v < 160 for v in y))
            for v in y:
                for line in range(max(0, v - 16), min(144, v - 16 + height)):
                    rows[line] += 1
            self.scanline = max(self.scanline, max(rows))
            assert self.scanline <= 10 and self.objects <= 40, (self.scanline, self.objects)

    def title(self, row):
        return (
            (self.m[0xFF70] & 7 or 1) == 1
            and self.m[self.ui + 4] == 6
            and self.m[self.ui + 9] == row
            and self.m[self.ui + 8] == 0
            and self.m[self.s["_mine_frame_settled"]] == 1
        )

    def trail(self):
        if (
            (self.m[0xFF70] & 7) != 2
            or self.m[self.album] != playtest.E["PG_CODEX"]
            or self.m[self.album + 6] != 1
        ):
            return None
        address = self.s["_reading"]
        return tuple(self.m[address : address + 4])

    def press(self, button, target, predicate=None):
        start = self.p.frame_count
        before = self.p.screen.image.tobytes()
        first = ready = None
        pictures = []
        for key in [button] if self.native else button.split("+"):
            self.p.button(key, delay=HOLD)
        for elapsed in range(1, 181):
            self.advance()
            pictures.append(self.p.screen.image.tobytes())
            if first is None and pictures[-1] != before:
                first = elapsed
            if predicate() if predicate else self.trail() == target:
                if ready is None:
                    ready = elapsed
                # Wait for release and two complete scanouts past the ready flag.
                if elapsed >= max(HOLD + 3, ready + 3):
                    break
            else:
                ready = None
        else:
            raise AssertionError((button, target, self.trail(), self.p.frame_count, self.buttons[-3:]))
        complete = 1 + max((i + 1 for i, p in enumerate(pictures) if p != pictures[-1]), default=0)
        self.buttons.append(
            dict(frame=start, button=button, to=target, changed=first, ready=ready, complete=complete)
        )
        if not predicate:
            page, leaf, cursor, _ = target
            expected = self.records[page]["pages"][leaf]
            assert self.m[self.album + 1 : self.album + 4] == [page, cursor, len(expected["targets"])]
            assert not self.m[self.album + 8], ("invalid", target)
            assert self.m[self.s["_reading"] + 5] == 0, ("held", target)
            assert first is not None, ("no visible feedback", target)
            rows = [r["row"] for r in expected["runs"] if r["role"] in ("item", "link")]
            if rows:
                top = rows[cursor] * 8
                pointer = self.p.screen.image.crop((3, top, 11, top + 8))
                assert not pointer.getcolors(1), ("missing focus marker", target)
            self.state = target

    def shot(self, name, plate=None, art=None, reader=True):
        image = self.p.screen.image
        assert name not in self.photos and len(image.getcolors(32768)) > 3, name
        path = self.out / (name + ".png")
        image.save(path)
        record = dict(frame=self.p.frame_count, sha256=playtest.digest(path))
        if reader:
            page, leaf, cursor, depth = self.state
            assert self.trail() == self.state
            node = self.records[page]
            view = node["pages"][leaf]
            if plate:
                assert view["plate"] == plate
            if art:
                assert view["art"] == art
            record.update(
                topic=node["key"], leaf=leaf, row=cursor, depth=depth, plate=view["plate"], art=view["art"]
            )
        self.photos[name] = record

    def jump(self, key):
        page, leaf, cursor, depth = self.state
        dest = self.ids[key]
        pages = self.records[page]["pages"]
        chosen = next(i for i, p in enumerate(pages) if dest in p["targets"])
        while leaf != chosen:
            leaf = (leaf + 1) % len(pages)
            cursor = 0
            self.press("right", (page, leaf, cursor, depth))
        rows = pages[leaf]["targets"]
        target = rows.index(dest)
        step = 1 if (target - cursor) % len(rows) <= len(rows) // 2 else -1
        while cursor != target:
            cursor = (cursor + step) % len(rows)
            self.press("down" if step == 1 else "up", (page, leaf, cursor, depth))
        previous = self.state
        self.press("a", (dest, 0, 0, depth + 1))
        return previous

    def start(self):
        for _ in range(300):
            self.advance()
            if self.title(0):
                break
        else:
            raise AssertionError("Cold boot did not reach Enter")
        self.playing = True
        self.boot_frame = self.p.frame_count
        for _ in range(3):
            self.advance()
        self.shot("title", reader=False)
        if self.native:
            self.initial = self.p.stats()
        self.press("down", "Read Codex", lambda: self.title(1))
        self.shot("selected", reader=False)
        self.selected = lcd(self.p.screen.image).copy()

    def enter(self):
        self.first = self.p.stats() if self.native else None
        self.quiet_start = self.p.frame_count
        self.routing = self.m[0xFF25]
        self.open_reader(True)
        for _ in range(64):
            self.advance()
        self.listening = self.p.frame_count
        if self.records:
            assert self.trail() == (0, 0, 0, 0) and self.m[0xFF25] == 0

    def leave(self, button, name):
        end = self.p.stats() if self.native else None
        quiet = max(self.peaks[self.listening :], default=0)
        tail = max(self.peaks[self.quiet_start :], default=0)
        last = max((i for i, v in enumerate(self.peaks[self.quiet_start :], 1) if v > 1), default=0)
        assert quiet <= 1 and last <= 64, ("peak while reading", quiet, last)
        n = self.p.frame_count
        self.press(
            button,
            "Read Codex",
            lambda: self.title(1) and np.array_equal(self.selected, lcd(self.p.screen.image)),
        )
        self.shot(name, reader=False)
        for _ in range(48):
            self.advance()
        assert self.title(1) and self.m[0xFF25] == self.routing
        result = dict(
            quiet_frames=n - self.listening,
            quiet_peak=quiet,
            opening_peak=tail,
            last_tail_frame=last,
            title_peak=max(self.peaks[n:]),
            to_matching_title=self.buttons[-1]["ready"],
        )
        if self.native:
            result.update(book=change(self.first, end), return_to_title=change(end, self.p.stats()))
            assert not result["book"]["triggers"], result
            assert result["return_to_title"]["triggers"] and result["title_peak"] > 0, result
        return result

    def mine_ready(self, scale, pause=False):
        return (
            (self.m[0xFF70] & 7 or 1) == 1
            and self.m[self.s["_house"]] == 0
            and self.m[self.ui + 4] == (2 if pause else 1)
            and self.m[self.s["_mine_zoom_telemetry"] + 1] == scale
            and self.m[self.s["_mine_frame_settled"]] == 1
            and self.m[self.s["_mine_panel_phase"]] == (4 if pause else 0)
            and not self.m[self.s["_mine_panel_rows_pending"]]
        )

    def begin_mine(self):
        self.press("up", "Enter", lambda: self.title(0))

        def deed():
            return (
                (self.m[0xFF70] & 7) == 2
                and self.m[self.album] == playtest.E["PG_ORIGIN"]
                and self.m[self.album + 6] == 1
            )

        self.press("a", "sign", deed)
        self.press("select", "51A7", deed)

        def opening():
            return (
                (self.m[0xFF70] & 7 or 1) == 1
                and self.m[self.s["_house"]] == playtest.intro.DEED
                and self.m[self.s["_house_video"] + playtest.intro.READY] == 1
            )

        self.press("a", "first trip", opening)
        self.press("down", "stay", opening)
        self.press("a", "field", lambda: self.mine_ready(1))
        assert [self.m[2, 0xD000], self.m[2, 0xD001]] == [0xA7, 0x51]

    def open_reader(self, title):
        if self.records:
            self.press("a", (0, 0, 0, 0))
        else:
            self.press(
                "a",
                "prior guide",
                lambda: (
                    self.m[self.ui + 4] == (7 if title else 5) and self.m[self.s["_mine_frame_settled"]] == 1
                ),
            )

    def pause_mine(self, scale):
        self.press("start", "Pause", lambda: self.mine_ready(scale, True))
        self.press("up", "Info / Codex", lambda: self.mine_ready(scale, True))
        self.shot(f"paused-{scale}x", reader=False)

    def mine_session(self, scale):
        def signature():
            # Packed SimState in the two campaign images. Skip the camera's
            # generation byte, which changes on a successful cache rebuild.
            def data(symbol, length):
                base = self.s[symbol]
                return bytes(self.m[base : base + length])

            return sha256(
                data("_ui", 10) + data("_mine_sim", 383) + data("_mine_zoom_telemetry", 14)
            ).hexdigest()

        if scale == 1:
            self.pause_mine(scale)
        else:
            # Keep the mine paused while changing lenses. No intervening ticks.
            self.press("a+b", "3x", lambda: self.mine_ready(3, True))
            self.shot("paused-3x", reader=False)
        original = signature()
        routing = self.m[0xFF25]
        counters = self.p.stats() if self.native else None
        disabled = len(self.lcd_disabled)
        self.open_reader(False)
        self.shot(f"reader-{scale}x", reader=bool(self.records))
        if self.records:
            assert self.photos[f"reader-{scale}x"]["sha256"] == self.photos["contents"]["sha256"]
        self.press("b", "Info / Codex", lambda: self.mine_ready(scale, True))
        self.shot(f"back-{scale}x", reader=False)
        assert self.photos[f"back-{scale}x"]["sha256"] == self.photos[f"paused-{scale}x"]["sha256"]
        assert signature() == original and self.m[0xFF25] == routing
        result = dict(sha256=original, scale=scale, return_frames=self.buttons[-1]["complete"])
        if self.native:
            delta = change(counters, self.p.stats())
            for key in (
                "blocked_vram",
                "blocked_palette",
                "blocked_oam",
                "active_dma",
                "ram_writes",
                "clipped",
            ):
                assert not delta[key], (key, delta)
            if self.records:
                assert not delta["lcd_off"] and not delta["triggers"], delta
                assert not delta["active_lcdc"] and not delta["active_scroll"] and not delta["ram_reads"], delta
            result.update(counters=delta)
        if self.records:
            assert len(self.lcd_disabled) == disabled
        return result

    def browse(self):
        self.jump("freight")
        self.shot("freight")
        self.jump("ore_route")
        self.shot("route", "ROUTE")
        self.jump("stalled_loads")
        self.shot("stalled")
        previous = self.state
        self.jump("lift")
        self.shot("cage", "CAGE")
        self.press("b", previous)
        self.shot("retraced")
        assert self.photos["stalled"]["sha256"] == self.photos["retraced"]["sha256"]
        self.press("right", (previous[0], 1, 0, previous[3]))
        self.jump("cart")
        self.shot("cart", "CART")
        self.jump("drill")
        self.shot("drill", "DRILL")
        still = lcd(self.p.screen.image)
        for _ in range(16):
            self.advance()
        self.shot("drill-turn", "DRILL")
        changed = np.argwhere((still != lcd(self.p.screen.image)).any(axis=2))
        assert len(changed) and changed[:, 0].min() >= 60 and changed[:, 0].max() < 96

        self.press("select", (0, 0, 0, self.state[3] + 1))
        self.jump("house")
        self.jump("steward")
        self.shot("inez", art="RIDER")
        self.press("select", (0, 0, 0, self.state[3] + 1))
        self.jump("travel")
        self.jump("travel_time")
        self.shot("train", "TRAIN")

        # Cross the original byte-sized leaf range on both cores. Follow
        # and retrace a link on the last leaf of a late Reach article.
        self.press("select", (0, 0, 0, self.state[3] + 1))
        self.jump("reach")
        self.jump("freight_orders")
        page, _, _, depth = self.state
        last = len(self.records[page]["pages"]) - 1
        self.press("left", (page, last, 0, depth))
        self.shot("freight-orders")
        previous = self.jump("rail_lift")
        assert previous[1] == last
        self.shot("lift-line")
        self.press("b", previous)
        self.shot("orders-retraced")

    def by_name(self):
        # Find the literal symptom, read the dated example and retrace
        # across an article, a long alphabetic index and two directories.
        reverse = []
        for key in ("ranges", "index_MNO", "dividends", "statements"):
            reverse.append(self.jump(key))
            if key == "dividends":
                page, leaf, cursor, _ = reverse[-1]
                runs = self.records[page]["pages"][leaf]["runs"]
                assert [r["text"] for r in runs if r["role"] == "item"][cursor] == "No dividend"
        page, _, _, depth = self.state
        self.press("right", (page, 1, 0, depth))
        self.shot("statement")
        reverse.append(self.jump("relay"))
        self.shot("relay")
        for position in reversed(reverse):
            self.press("b", position)
            if position == reverse[2]:
                self.shot("symptom")
        assert self.state == (0, 0, 0, 0)

    def run(self):
        self.start()
        self.enter()
        self.shot("contents", reader=bool(self.records))
        if self.records:
            self.browse()
        else:
            for _ in range(32):
                self.advance()
        first = self.leave("start", "after-start")
        self.enter()
        self.shot("again", reader=bool(self.records))
        assert self.photos["contents"]["sha256"] == self.photos["again"]["sha256"]
        if self.records:
            self.by_name()
        second = self.leave("b", "after-back")
        if self.records:
            assert not self.lcd_disabled and not self.blank, (self.lcd_disabled, self.blank)
        result = dict(
            boot_frame=self.boot_frame,
            sessions=[first, second],
            screens=self.photos,
            lcd_disabled=list(self.lcd_disabled),
            uniform=list(self.blank),
        )
        if self.native:
            end = self.p.stats()
            delta = change(self.initial, end)
            for k in (
                "blocked_vram",
                "blocked_palette",
                "blocked_oam",
                "active_dma",
                "active_scroll",
                "clipped",
                "ram_reads",
                "ram_writes",
            ):
                assert not delta[k], (k, delta)
            assert delta["vram_writes"] and delta["palette_writes"] and delta["samples"]
            assert delta["active_lcdc"] == delta["empty_obj_switches"], delta
            if self.records:
                assert not delta["lcd_off"] and not delta["active_lcdc"], delta
            result.update(title_and_reader=delta)
        self.begin_mine()
        result["mine"] = [self.mine_session(1), self.mine_session(3)]
        result["frames"] = self.p.frame_count
        result.update(
            max_visible_oam=self.objects, max_sprites_per_line=self.scanline, sampled_low_sp=hex(self.low)
        )
        if self.native:
            whole = result["all_frames"] = self.p.stats()
            if self.records:
                assert whole["active_lcdc"] == whole["empty_obj_switches"], whole
                assert whole["lowest_sp"] >= self.stack_floor and not whole["active_dma"], whole
            for k in ("blocked_vram", "blocked_palette", "blocked_oam", "ram_writes", "clipped"):
                assert not result["all_frames"][k], result["all_frames"]
        return result


def qualify(lib, boot, folder, prior=False):
    rom = campaign / "cartridge" / "undertaking.gbc" if prior else ROM
    assert sha256(boot).hexdigest() == BOOT_HASH
    assert rom.stat().st_size == 1 << 20
    records = [] if prior else json.loads(CATALOGUE.read_text())["records"]
    report = dict(
        rom_sha256=playtest.digest(rom),
        symbols_sha256=playtest.digest(rom.with_suffix(".noi")),
        manifest_sha256=None if prior else playtest.digest(CATALOGUE),
        boot_sha256=BOOT_HASH,
        sameboy_version="1.0.5 CGB-E",
        pyboy_version=version("pyboy"),
    )
    with TemporaryDirectory() as temp:
        # PyBoy addresses the full 0x900-byte CGB boot window. SameBoy fills
        # its unpopulated top page with FF internally (GB_load_boot_rom_from_buffer).
        path = Path(temp) / "boot.bin"
        path.write_bytes(boot + bytes([255]) * 256)
        player = PyBoy(BytesIO(rom.read_bytes()), bootrom=str(path), window="null", sound_emulated=True)
        try:
            py = Route(player, folder / "pyboy", records, rom)
            report["pyboy"] = py.run()
        finally:
            player.stop(save=False)
    native = Observed(lib, boot, rom)
    try:
        same = Route(native, folder / "sameboy", records, rom)
        report["sameboy"] = same.run()
    finally:
        lib.finish()
    assert py.photos.keys() == same.photos.keys()
    report["mismatched_pixels"] = {}
    for name in py.photos:
        with Image.open(py.out / (name + ".png")) as a, Image.open(same.out / (name + ".png")) as b:
            count = int((lcd(a) != lcd(b)).any(axis=2).sum())
            report["mismatched_pixels"][name] = count
    assert not any(report["mismatched_pixels"].values()), report["mismatched_pixels"]
    assert len(py.buttons) == len(same.buttons)
    log = []
    for a, b in zip(py.buttons, same.buttons):
        assert (a["button"], a["to"]) == (b["button"], b["to"])
        log.append(
            dict(
                button=a["button"],
                to=a["to"],
                pyboy=[a["frame"], a["changed"], a["ready"], a["complete"]],
                sameboy=[b["frame"], b["changed"], b["ready"], b["complete"]],
            )
        )
    pad = folder / "pad.json"
    pad.write_text(json.dumps(log, indent=2) + "\n")
    report.update(buttons=len(log), hold_frames=HOLD, pad_sha256=playtest.digest(pad))
    assert report["rom_sha256"] == playtest.digest(rom)
    assert report["symbols_sha256"] == playtest.digest(rom.with_suffix(".noi"))
    assert prior or report["manifest_sha256"] == playtest.digest(CATALOGUE)
    return report


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Replay requires Python assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("monitor", type=Path)
    parser.add_argument("vmem", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--prior", action="store_true", help="Use the preserved campaign cartridge")
    args = parser.parse_args()
    with redirect_stdout(sys.stderr):
        result = qualify(
            ct.CDLL(str(args.monitor.resolve())),
            bytes.fromhex(args.vmem.read_text()),
            args.folder,
            args.prior,
        )
    print(json.dumps(result, indent=2))
