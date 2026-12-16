#!/usr/bin/env python3
"""Replay House settings, Codex, and field panels on native CGB scanout."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
MINE = HERE.parents[3] / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay"), str(HERE.parent / "pit")]
os.environ["UNDERTAKING_HOURS"] = "1"

from playtest import ATLAS, E, Run, TABLE
from tutorial_test import Guided, LESSONS
import deep_test
from deep_test import Deep, Lens

# Load the shared replay support by its path to avoid collision with any
# similarly named module already imported by the test drivers.
from importlib.util import module_from_spec, spec_from_file_location
spec = spec_from_file_location("pit_dial", HERE.parent / "pit" / "replay.py")
pit = module_from_spec(spec)
spec.loader.exec_module(pit)

from pages_test import BRASS


def field_overlaps(game, image, dial_y, colors):
    covered = []
    for row in range(3):
        for column in range(3):
            position = pit.WIN_MAP + 32 * row + column
            tile, attr = game.m[0, position], game.m[1, position]
            address = 0x8800 + 16 * (tile ^ 128)
            pattern = game.m[(attr >> 3) & 1, address:address + 16]
            for (x, y), shade, rgb in pit.tile_pixels(pattern, colors, attr):
                u, v = 8 * column + x, 8 * row + y
                if image.getpixel((pit.DIAL_X + u, dial_y + v))[:3] != rgb:
                    covered.append([u, v, shade])
    return covered


class Witness(Guided, Deep):
    def __init__(self, out, rom, ram=None):
        Run.__init__(self, out, rom=rom, ram=ram)
        deep_test.ROM = rom
        self.lens = Lens(self)
        self.seen = []
        self.reviews = []
        self.readings = []
        self.entries = {}
        self.rom = rom

    def clock(self):
        hours = self.s["_realm"] + TABLE["Realm"]["hours"][0]
        return [self.r("turn"), self.read("Hours", hours, "quarter")]

    def book(self, label):
        assert self.r("ready")
        assert self.m[0xff4a] == 0 and self.m[0xff4b] == 7, self.dump()
        columns = (0, 17) if self.page in ("WORLD", "TRACE", "TOWN") else (17,)
        occupied = [column for column in columns
                    if self.m[0, pit.WIN_MAP + column:pit.WIN_MAP + column + 3] == [78, 79, 80]]
        assert len(occupied) == 1, self.dump()
        left, = occupied
        for row in range(3):
            start = pit.WIN_MAP + 32 * row + left
            assert self.m[0, start:start + 3] == list(range(78 + 3 * row, 81 + 3 * row)), self.dump()
            assert self.m[1, start:start + 3] == [0x88] * 3, self.dump()
        image = self.p.screen.image
        patterns = bytearray()
        colors = [tuple(c) for c in BRASS]
        for row in range(3):
            for column in range(3):
                address = 0x9000 + 16 * (78 + 3 * row + column)
                pattern = self.m[1, address:address + 16]
                patterns.extend(pattern)
                for (x, y), _, rgb in pit.tile_pixels(pattern, colors, 0):
                    point = (8 * (left + column) + x, 8 * row + y)
                    assert image.getpixel(point)[:3] == rgb, (label, point, rgb)
        face = sha256(patterns).hexdigest()
        self.capture(label)
        self.entries[label] = dict(clock=self.clock(), pattern=face, dial_x=8 * left, tab=self.u("tab"),
                                   leaf=self.u("leaf"), focus=self.u("cursor"),
                                   screenshot=self.captures[label])

    def note(self):
        if self.r("ready"):
            Run.advance(self, 4)
            self.book("tutorial-" + LESSONS[self.u("quiet")].lower())
        super().note()

    def field(self, label, scale, panel=None, focused=True):
        self.advance(2)
        self.wait(self.settled_mine, 180)
        view = self.lens.view()
        assert view["scale"] == scale and view["panel"] == (4 if panel else 0), view
        screen = self.p.screen
        positions = screen.tilemap_position_list
        starts = [y for y in (pit.DIAL_TOP, pit.DIAL_LOW)
                  if all(p[2:] == [pit.DIAL_X, y] for p in positions[y:y + pit.DIAL_W])]
        assert len(starts) == 1, view
        y, = starts
        image = screen.image
        bg = pit.palette(self.lens.rom_span("_mine_bg_palettes", 64))
        obj = pit.palette(self.lens.rom_span("_mine_obj_palettes", 56) +
                          self.lens.rom_span("_settlement_sky_obj_palette", 8))
        sprites = pit.sprite_pixels(self, obj)
        face, overlap = pit.window_tiles(self, image, bg, 136, y, 0, 3, 3, sprites)
        actor_pixels = field_overlaps(self, image, y, bg)
        assert len(actor_pixels) == overlap
        assert all(shade == 0 for _, _, shade in actor_pixels), (label, actor_pixels)
        pit.window_tiles(self, image, bg, 0, pit.METER_Y, 3, 20, 2, {})
        if panel:
            lines = self.lens.menu_text()
            assert panel in lines[0], lines
            if focused:
                assert len(self.lens.focused_menu_rows()) == 1, lines
        else:
            lines = []
            pit.check_reticle(self, image, obj, view, y)
        self.lens.previous = self.lens.snapshot()
        meters = self.lens.verify_hud()
        self.capture(label)
        self.entries[label] = dict(clock=self.clock(), pattern=face, dial_y=y, scale=scale,
                                   meters=meters, panel=lines, actor_overlap=actor_pixels,
                                   screenshot=self.captures[label])


def replay(rom, out):
    game = Witness(out, rom)
    try:
        game.launch()
        original = game.clock()
        game.key("start", "GUIDE")
        game.book("guide")
        game.tab(1)
        game.book("options")
        game.pick("OP_SOUND", target="GUIDE")
        assert game.r("muted") and "Sound   Off" in game.lines()[9]
        game.book("sound-off")
        game.pick("OP_SOUND", target="GUIDE")
        assert not game.r("muted") and "Sound   On" in game.lines()[9]
        game.nav("TUTOR")
        game.book("tutorial-index")
        for op, chapter in game.options():
            if op == E["PG_TUTOR"]:
                game.nav("TUTOR", chapter)
                break
        op, lesson = next((op, lesson) for op, lesson in game.options()
                          if op == E["OP_TUTOR"] and lesson)
        game.pick(op, lesson, "TUTOR")
        game.back("TUTOR")
        game.back("GUIDE")
        game.tab(0)
        game.pick("OP_CODEX", target="CODEX")
        game.book("codex-contents")
        game.leaf(1)
        game.book("codex-contents-next")
        game.key("a", "CODEX")
        game.book("codex-linked-leaf")
        game.back("CODEX")
        game.back("GUIDE")
        assert game.clock() == original
        game.pick("OP_SAVE", target="FILE")
        game.book("signed-journal")
        game.back("GUIDE")
        game.tab(1)
        game.book("options-saved")
        game.nav("RESTORE")
        game.book("restore-confirmation")
        game.back("GUIDE")
        game.back("MINE")
        game.key("select", "DESK")
        game.nav("WORLD")
        game.book("regional-map")
        game.point(ATLAS.index((E["ATLAS_COLS"] - 1, 0)))
        game.book("regional-corner")
        game.overlay()
        game.book("regional-overlay")
        game.back("DESK")
        game.key("select", "MINE")

        game.enter()
        game.goto(10, 0)
        game.field("overview-field", 1)
        game.pad("select")
        game.field("overview-command", 1, "MINE COMMAND")
        game.focus("MINE STATUS")
        game.pad("a")
        game.field("overview-status", 1, "MINE STATUS", focused=False)
        game.pad("right")
        game.field("overview-accounts", 1, "ACCOUNTS", focused=False)
        game.pad("right")
        game.field("overview-readings", 1, "MINE READINGS", focused=False)
        game.pad("b")
        game.pad("select")
        game.zoom()
        game.field("detail-field", 3)
        game.pad("select")
        game.field("detail-command", 3, "MINE COMMAND")
        game.pad("select")
        game.pad("a")
        game.field("detail-site", 3, "SHAFT")
        game.pad("b")
        game.pad("select")
        game.focus("[i] FIELD CONTROLS")
        game.key("a", "MANUAL")
        game.book("field-controls")

        for name, entry in game.entries.items():
            if entry["clock"] == original:
                assert entry["pattern"] == game.entries["guide"]["pattern"], name
        return dict(rom_sha256=sha256(rom.read_bytes()).hexdigest(),
                    buttons=game.buttons, screenshots=game.entries)
    finally:
        game.p.stop(save=False)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    observations = replay(args.rom.resolve(), args.out)
    (args.out / "native.json").write_text(json.dumps(observations, indent=2) + "\n")
