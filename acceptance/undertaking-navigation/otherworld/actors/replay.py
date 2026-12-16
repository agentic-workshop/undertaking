#!/usr/bin/env python3
"""Exercise every creature cel in both lenses on the linked cartridge."""
import argparse
import json
import os
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "undertaking-hours/crowding"))
from replay import capture, digest, LCD

NAMES = ("fungus", "vine", "ooze", "bell-mite", "flintback", "giant-fungus", "giant-ooze")
ENEMY = (8, 8)
LOOK = 1
BRACE = 2
STRIKE = 3
RELIQUARY = 0
CHASM = 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mine", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    mine = args.mine.resolve()
    sys.path[:0] = [str(mine / "campaign"), str(mine / "tools/replay")]
    os.environ["UNDERTAKING_HOURS"] = "1"
    os.environ.pop("UNDERTAKING_TRIAL", None)
    from playtest import BUILD, ROM
    from deep_test import Deep
    from native import BYTE_FIELDS, CART_COUNT, CART_FIELDS, ENEMY_COUNT, ENEMY_FIELDS, LAYOUT_SIZE
    from native import MACHINE_FIELDS, MAX_MACHINES, WORD_FIELDS

    enums = (mine / "src/art_assets.h").read_text().split("enum MineObjTile {", 1)[1].split("};", 1)[0]
    actor_first = len(re.findall(r"\bART_S_\w+", enums))
    actor_header = (BUILD / "hours_actors.h").read_text()
    cut, pieces = actor_header.split("static const ActorPiece hours_actor_pieces[] = {", 1)
    palettes = []
    bodies = []
    for line in cut.splitlines()[2:9]:
        ids = [int(i) for i in re.findall(r"\d+", line)]
        palettes.append(ids[:2])
        bodies.append([ids[i:i + 9] for i in range(2, len(ids), 9)])
    words = [tuple(map(int, part)) for part in re.findall(r"\{(\d+),(\d+)\}", pieces.split("};", 1)[0])]
    source = (BUILD / "obj/zoom_patterns_c.c").read_text()
    tiles = [bytes(map(int, row.split(","))) for row in re.findall(r"\s+(\d+(?:,\d+){15}),", source)]
    assert [len(p) for p in bodies] == [4] * 7 and len(tiles) <= 1008
    args.out.mkdir(parents=True, exist_ok=True)

    class Probe(Deep):
        def __init__(self, out):
            super().__init__(out)
            self.enemy = self.sim + LAYOUT_SIZE - ENEMY_COUNT * len(ENEMY_FIELDS)
            self.machine = self.sim + 2 * len(WORD_FIELDS) + len(BYTE_FIELDS)
            self.cart = self.machine + MAX_MACHINES * len(MACHINE_FIELDS)
            self.seed = self.sim + 2 * WORD_FIELDS.index("seed")
            self.record = {}

        def zoom(self):
            scale = self.lens.view()["scale"]
            self.wait(self.settled_mine, 180)
            self.buttons.append((self.p.frame_count, "a+b"))
            self.p.button("a", delay=4)
            self.p.button("b", delay=4)
            self.advance(6)
            self.wait(lambda: self.settled_mine() and self.lens.view()["scale"] == 4 - scale, 220)

        def stage(self, items, style=RELIQUARY):
            self.m[self.seed] = (self.m[self.seed] & ~8) | (style << 3)
            self.m[self.enemy:self.enemy + 21] = [0] * 21
            for slot, (x, kind, timer, phase) in enumerate(items):
                start = self.enemy + slot * 7
                self.m[start:start + 7] = [x, 8, kind, 32, timer, phase, 2]
            for slot in range(CART_COUNT):
                start = self.cart + slot * len(CART_FIELDS)
                self.m[start:start + len(CART_FIELDS)] = [0, 64, 0, 0, 0, 0, 0]
            drill = self.machine + 2 * len(MACHINE_FIELDS)
            self.m[drill + MACHINE_FIELDS.index("hp")] = 12

        def next(self, ticks=1):
            self.tick(self.lens.snapshot().mine["tick"] + ticks)

        def witness(self, name, expected, crowd=False):
            scale = self.lens.view()["scale"]
            lcd = LCD(self, self.lens.view())
            peak = max(map(len, lcd.lines))
            summary = []
            for slot, (kind, pose, style) in enumerate(expected):
                large = kind >= 6
                cel = bodies[kind-1][pose]
                if scale == 1:
                    base = actor_first + cel[0]
                    count = 4 if large else 1
                    found = [data for data in lcd.oam if base <= data[3] < base + count and not data[4] & 8]
                    assert len(found) == count, (name, kind, found, lcd.oam)
                    assert {data[4] & 7 for data in found} == {palettes[kind-1][style]}, (
                        name, found, palettes[kind-1][style], self.m[self.seed])
                else:
                    found = [data for data in lcd.oam if data[5] == actor_first + kind-1]
                    selected = 5 if crowd and (large or kind < 4) else 1
                    start, count = cel[selected + 2*style:selected + 2*style + 2]
                    patterns = {tiles[word & 2047] for word, _ in words[start:start+count]}
                    assert len(found) == count and {data[6] for data in found} == patterns, (
                        name, kind, pose, style, count, len(found), self.lens.view())
                    if crowd:
                        for row in range(128):
                            assert sum(y <= row < y+8 for _, _, y, *_ in found) <= 2
                summary.append(dict(kind=NAMES[kind-1], pose=pose, style=style, parts=len(found)))
            result, _ = capture(self, name, [ENEMY])
            assert tuple(result["view"]["reticle"]) == ENEMY
            self.record[name] = dict(scale=scale, tick=result["view"]["tick"], peak_scanline=peak,
                                     reticle=result["view"]["reticle"], result=summary,
                                     image_sha256=result["image_sha256"])

    try:
        game = Probe(args.out)
        game.launch()
        game.enter()
        game.m[game.sim:game.sim + 2] = [132, 0]
        game.goto(*ENEMY)
        for scale in (1, 3):
            if scale == 3:
                game.zoom()
            for kind, label in enumerate(NAMES, 1):
                game.stage([(9, kind, 1, 2)])
                game.next()
                approach = game.lens.snapshot().enemies[0]
                assert (approach["x"], approach["y"], approach["phase"]) == (8, 8, 3), approach
                game.stage([(8, kind, 20, 1)])
                game.next(4)
                for n in range(2):
                    pose = game.lens.snapshot().mine["tick"] & LOOK
                    game.witness(f"{scale}x-{label}-gait-{n}", [(kind, pose, RELIQUARY)])
                    game.next()
                game.stage([(8, kind, 2, 3)])
                game.next()
                game.witness(f"{scale}x-{label}-brace", [(kind, BRACE, RELIQUARY)])
                assert game.lens.snapshot().machines[2]["hp"] == 12
                game.next()
                game.witness(f"{scale}x-{label}-strike", [(kind, STRIKE, RELIQUARY)])
                assert game.lens.snapshot().machines[2]["hp"] < 12

                game.stage([(8, kind, 20, 1)], CHASM)
                game.next(4)
                pose = game.lens.snapshot().mine["tick"] & LOOK
                game.witness(f"{scale}x-{label}-chasm", [(kind, pose, CHASM)])

            for label, modes, positions in (("6", (6, 7, 2), (7, 8, 9)),
                                            ("1", (1, 2, 3), (7, 8, 9)),
                                            ("shared", (6, 7, 2), (8, 8, 8))):
                game.stage([(x, kind, 20, 1) for x, kind in zip(positions, modes)])
                game.next(4)
                tick = game.lens.snapshot().mine["tick"]
                expected = [(kind, (tick + x + 8) & 1, i & 1) for i, (x, kind)
                            in enumerate(zip(positions, modes))]
                game.witness(f"{scale}x-crowd-{label}", expected, crowd=True)
    finally:
        if "game" in locals():
            game.p.stop(save=False)

    (args.out / "actors.json").write_text(json.dumps(dict(rom_sha256=digest(ROM.read_bytes()),
        obj_patterns=len(tiles), detail_pieces=len(words), live_advances=14,
        scenes=game.record), indent=2) + "\n")
    print(f"PASS {len(game.record)} native scenes and 14 live advances across both lenses")


if __name__ == "__main__":
    main()
