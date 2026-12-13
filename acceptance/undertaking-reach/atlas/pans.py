"""ONO-112. Find mixed map frames, including a torn coordinate numeral."""
import json
import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "mine/campaign"))
from playtest import ATLAS, BUILD, E, ROM, Run, digest


class AtlasRun(Run):
    recording = None
    movements = observed = 0

    def frame(self):
        # Watch the 14 rows of the survey. The four text lines underneath
        # have their own typesetting pass after the new chart is visible.
        return self.p.screen.ndarray[:112].copy(), self.m[0xFE00:0xFE1C]

    def advance(self, frames):
        if self.recording is None:
            return super().advance(frames)
        for _ in range(frames):
            super().advance(1)
            self.oam()
            self.recording.append(self.frame())

    def move(self, key):
        start = self.p.frame_count
        x, y = ATLAS[self.r("focus")]
        self.recording = [self.frame()]
        self.key(key, "WORLD")
        frames, objects = zip(*self.recording)
        self.recording = None
        dx, dy = {"right": (1, 0), "left": (-1, 0),
                  "down": (0, 1), "up": (0, -1)}[key]
        assert ATLAS[self.r("focus")] == (x+dx, y+dy)

        # The sight pulses and the locomotive travels independently of
        # a pan. OAM can be a frame ahead of the LCD, so include their
        # maximum step in the mask. Keep the full instrument strip.
        samples = np.stack(frames)
        for table in objects:
            for index in (0, 1, 2, 3, 6):
                row, col = table[index*4:index*4+2]
                if not row:
                    continue
                pad = 4 if index == 6 else 2
                samples[:, max(8, row-16-pad):row-8+pad, max(0, col-8-pad):col+pad] = 0
        hashes = [sha256(frame).digest() for frame in samples]
        assert hashes[0] != hashes[-1], (start, key, "no address change")
        split = hashes.index(hashes[-1])
        if hashes != [hashes[0]] * split + [hashes[-1]] * (len(hashes)-split):
            for i, frame in enumerate(frames):
                Image.fromarray(frame).save(self.out / f"split-{start+i}.png")
            raise AssertionError((start, key, "mixed LCD frames", self.dump()))
        self.observed += len(frames)-1
        self.movements += 1


def sweep(game):
    game.point(ATLAS.index((0, 0)))
    for row in range(E["ATLAS_ROWS"]):
        for _ in range(E["ATLAS_COLS"]-1):
            game.move("left" if row % 2 else "right")
        if row+1 < E["ATLAS_ROWS"]:
            game.move("down")


def verify(folder, rom):
    game = AtlasRun(folder, rom=rom)
    try:
        game.launch(seed=0x51a7)
        game.desk()
        game.nav("WORLD")
        game.point(ATLAS.index((0, 0)))
        for key, side in (("right", "COLS"), ("down", "ROWS"),
                          ("left", "COLS"), ("up", "ROWS")):
            for _ in range(E["ATLAS_" + side]-1):
                game.move(key)
        sweep(game)

        # Commission a real railway and start a new proposal at its far
        # end. The sweep must now draw both new lines and a lift review.
        game.desk()
        game.shifts(earn=80)
        game.nav("WORLD")
        game.point(game.station(0))
        game.key("a", "RIDE")
        game.pick("OP_PLAN", 0, "WORLD")
        game.point(game.station(5))
        game.key("a", "LINK")
        game.act("CONNECT", game.u("ref"))
        assert game.r("rail_data", 10) == 1
        game.point(game.station(5))
        game.key("a", "RIDE")
        game.pick("OP_PLAN", 5, "WORLD")
        sweep(game)
        game.overlay()
        sweep(game)
        assert game.u("anchor") == 5 and game.r("rail_data", 10) == 1
    finally:
        report, _ = game.stop()
    report.update(rom_sha256=digest(rom), movements=game.movements,
                  observed_lcd_frames=game.observed)
    (folder / "pans.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"PASS {game.movements} moves and {game.observed} LCD frames")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--out", type=Path, default=BUILD / "playtest" / "pans")
    args = parser.parse_args()
    verify(args.out, args.rom)
