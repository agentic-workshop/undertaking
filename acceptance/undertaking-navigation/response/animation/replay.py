#!/usr/bin/env python3
"""Read the station tiles and LCD during a real posted-hand response."""

import argparse
import json
import os
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "undertaking-hours/crowding"))
from replay import capture, depiction, digest


DRILL = (7, 8)
PHASES = ("step", "flash", "return")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mine", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    mine = args.mine.resolve()
    sys.path[:0] = [str(mine / "campaign"), str(mine / "tools/replay")]
    os.environ["UNDERTAKING_HOURS"] = "1"
    os.environ.pop("UNDERTAKING_TRIAL", None)
    from deep_test import Deep
    from native import ENEMY_COUNT, ENEMY_FIELDS, LAYOUT_SIZE, LIFT_FIELDS
    from playtest import BUILD, ROM

    header = (BUILD / "hours_machinery.h").read_text()
    first = int(re.search(r"HOURS_RESPONSE_OVERVIEW = (\d+)", header)[1])
    parts = header.split("hours_response_patterns[2][6][2] = {")[1].split("};", 1)[0]
    poses = [int(word, 16) for word in re.findall(r"0x([0-9a-f]+)u", parts)][:12]
    marks = header.split("hours_plant_patterns[4][6] = {")[1].split("};", 1)[0]
    pause = [int(word, 16) for word in re.findall(r"0x([0-9a-f]+)u", marks)][-6:]
    pages = []
    for letter in "ab":
        bank = (BUILD / f"obj/zoom_patterns_{letter}.c").read_text()
        data = bank.split("patterns[]={", 1)[1].split("};", 1)[0]
        pages.extend(bytes(map(int, row.split(","))) for row in re.findall(r"\s+(\d+(?:,\d+){15}),", data))
    recesses = [tuple((pages[word & 2047], (word >> 9) & 0x60) for word in poses[i:i + 2])
                for i in range(0, len(poses), 2)]

    class Trial(Deep):
        def __init__(self, out):
            out.mkdir(parents=True, exist_ok=True)
            super().__init__(out)
            self.enemy = self.sim + LAYOUT_SIZE - ENEMY_COUNT * len(ENEMY_FIELDS)
            self.post = self.s["_hours_field_posts"]

        def zoom(self):
            scale = self.lens.view()["scale"]
            self.wait(self.settled_mine, 180)
            self.p.button("a", delay=4)
            self.p.button("b", delay=4)
            self.advance(6)
            self.wait(lambda: self.settled_mine() and self.lens.view()["scale"] == 4 - scale, 220)

        def step(self):
            now = self.lens.snapshot().mine["tick"]
            self.tick(now + 1)
            assert self.lens.snapshot().mine["tick"] == now + 1

        def stage(self, side):
            # Extend left headroom for the mirror case. Keep the original drill
            # posted and its opponent in real, deliberately slow attack wind-up.
            terrain = self.s["_world_terrain_cells"]
            self.m[terrain + 20 * 7 + 6] = 0xc0
            self.m[terrain + 20 * 8 + 6] = 0x8b
            x = DRILL[0] + (-1 if side == "left" else 1)
            self.m[self.enemy:self.enemy + len(ENEMY_FIELDS)] = [x, DRILL[1], 1, 1, 20, 3, 2]

        def frame(self, label, scale, side, expected=None, paused=False):
            frame, cells = capture(self, label, [DRILL])
            cell = cells[DRILL]
            assert frame["view"]["scale"] == scale
            if scale == 1:
                tile, attr, _ = cell["tiles"][0]
                assert not attr & 0x20, (label, attr)
                cut = tile - first
                if expected is None:
                    assert not 0 <= cut < 72, (label, tile)
                else:
                    assert 0 <= cut < 36 and cut % 6 == expected + 3 * (side == "left"), (label, cut)
                    assert (cut % 12 >= 6) == paused, (label, cut)
            else:
                actual = tuple((data, attr & 0x60) for _, attr, data in cell["tiles"][2:6:3])
                if expected is None:
                    assert actual not in recesses, label
                else:
                    assert actual == recesses[expected + 3 * (side == "left")], label
                if paused:
                    for i in (1, 4):
                        _, attr, data = cell["tiles"][i]
                        assert data == pages[pause[i] & 2047] and attr & 7 == 7, label
            frame["station_pixels"] = digest(n for pixel in cell["pixels"] for n in pixel)
            return frame, depiction(cell)

    results = {}
    for scale in (1, 3):
        for side in ("left", "right"):
            run = f"{scale}x-{side}"
            game = Trial(args.out / run)
            try:
                game.launch()
                game.enter()
                game.m[game.sim:game.sim + 2] = [132, 0]
                game.goto(9, 8)
                if scale == 3:
                    game.zoom()
                original_posts = bytes(game.m[game.post:game.post + 3])
                assert original_posts[0] & 4
                original = game.lens.snapshot().machines[2]
                images = [game.frame("working", scale, side)]
                game.stage(side)
                game.step()
                images.append(game.frame("step", scale, side, 0))
                game.step()
                assert game.lens.snapshot().enemies[0]["hp"] == 1
                game.step()
                assert game.lens.snapshot().enemies[0]["hp"] == 0
                images.append(game.frame("flash", scale, side, 1))
                game.step()
                images.append(game.frame("return", scale, side, 2))
                game.step()
                game.step()
                images.append(game.frame("back-at-work", scale, side))
                assert len({tuple(cut) for _, cut in images[:4]}) == 4
                for frame, _ in images[1:4]:
                    assert frame["machines"][2]["timer"] == original["timer"]
                assert game.lens.snapshot().machines[2]["hp"] == original["hp"]
                assert bytes(game.m[game.post:game.post + 3]) == original_posts
                results[run] = {label: pair[0] for label, pair in zip(
                    ("working", *PHASES, "back-at-work"), images)}
                if side == "right":
                    lift_hp = game.enemy - len(LIFT_FIELDS) + LIFT_FIELDS.index("hp")
                    game.m[lift_hp] = 0
                    game.stage(side)
                    game.step()
                    results[run]["paused-step"], _ = game.frame("paused-step", scale, side, 0, paused=True)
            finally:
                game.p.stop(save=False)

    (args.out / "results.json").write_text(json.dumps({
        "rom_sha256": digest(ROM.read_bytes()), "runs": results,
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
