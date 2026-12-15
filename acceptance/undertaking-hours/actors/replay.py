#!/usr/bin/env python3
"""Run giant wind-up and displacement through the Hours cartridge."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
from struct import iter_unpack
import sys

from plate import rows

# The production model starts both fixtures from the same starter rails.
# Spawn directly so rare random encounters can be examined at both scales.
# Each later position, attack timer and sprite comes from native game ticks.
FIXTURES = (
    dict(name="fungus", kind=6, hp=13, x=10, victim=9, target=2,
         direction=4, landing=8, extra=None),
    dict(name="ooze", kind=7, hp=19, x=7, victim=8, target=255,
         direction=2, landing=10, extra=(10, 7, 4, 4, 64, 1, 2)),
)


def raw_digest(data):
    return sha256(data).hexdigest()


def layout(generated):
    data = (generated / "hours_actors.h").read_text()
    art = rows(data, "hours_actor_cuts", 16)
    tile = rows(data, "hours_actor_tiles", 16)
    parts = rows(data, "hours_actor_pieces", 3)
    patterns = rows((generated / "obj" / "zoom_patterns_c.c").read_text(), "patterns[]", 16)
    return art, [bytes(t) for t in tile], parts, [bytes(t) for t in patterns]


def match(lcd, enemy, layout, pose=None, left=False, narrow=False):
    cuts, tiles, parts, patterns = layout
    index = enemy["kind"] - 4
    giant = index >= 2
    palette, *frames = cuts[index]
    scale = lcd.view["scale"]
    x = enemy["x"] * scale * 8 - lcd.view["x"]
    y = enemy["y"] * scale * 8 - lcd.view["y"]
    mirror = 0x20 if left else 0
    if giant:
        x += 4 if scale == 3 and narrow else -4
        y -= 8
        width, height = (16, 16) if scale == 1 else (16 if narrow else 32, 32)
    elif scale == 1:
        width, height = 8, 8
    else:
        x += 4
        width, height = 16, 24
    poses = range(3 if giant else 2) if pose is None else (pose,)
    for current in poses:
        start, first, count, slim, slim_count = frames[5 * current:5 * current + 5]
        expected = []
        if scale == 1:
            for i in range(4 if giant else 1):
                px, py = i % 2 * 8, i // 2 * 8
                if left and giant:
                    px = 8 - px
                expected.append((x + px, y + py, palette | mirror, tiles[start + i]))
        else:
            if narrow:
                first, count = slim, slim_count
            for word, px, py in parts[first:first + count]:
                if left:
                    px = width - 8 - px
                flags = ((word >> 9) & 0x60) ^ mirror
                expected.append((x + px, y + py, palette | 8 | flags, patterns[word & 2047]))
        expected = sorted(item for item in expected
                          if -8 < item[0] < 160 and -8 < item[1] <= 120)
        positions = {(a, b) for a, b, _, _ in expected}
        present = sorted((ox, oy, attr, data)
                         for _, ox, oy, tile, attr, tag, data in lcd.oam
                         if (tag == 55 + index if scale == 3 else 55 <= tile <= 82)
                         and (ox, oy) in positions)
        if expected and present == expected:
            return dict(pose=current, pieces=len(expected), facing="left" if left else "right",
                        narrow=narrow, box=[x, y, x + width, y + height])
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mine", type=Path, required=True)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    os.environ["UNDERTAKING_TRIAL"] = "0"
    os.environ["UNDERTAKING_HOURS"] = "1"
    sys.path[:0] = [str(args.mine.resolve() / "campaign"),
                    str(Path(__file__).resolve().parent.parent / "crowding")]
    from deep_test import Deep, ROM
    from native import LAYOUT_SIZE, ENEMY_COUNT, ENEMY_FIELDS
    from replay import LCD

    assert args.rom.read_bytes() == ROM.read_bytes(), (args.rom, ROM)
    assert args.rom.with_suffix(".noi").read_bytes() == ROM.with_suffix(".noi").read_bytes()
    atlas = layout(ROM.parent)
    args.out.mkdir(parents=True, exist_ok=True)

    class Probe(Deep):
        def capture(self, name):
            # Opening follows the standard pad route. Only retain fixture
            # frames below, plus the pad and actual model records.
            pass

    def sample(game, fixture, scale, stage):
        game.wait(game.settled_mine, 180)
        view = game.lens.view()
        state = game.lens.snapshot()
        assert view["scale"] == scale and view["tick"] == state.mine["tick"]
        assert not view["panel"] and not view["fallback_reason"]
        lcd = LCD(game, view)
        enemy = state.enemies[0]
        partial = stage == "edge"
        is_windup = enemy["phase"] == 3 and 244 <= enemy["target"] <= 247
        if stage in {"before", "windup", "after"}:
            assert is_windup == (stage == "windup")
        facing = [False, True] if stage in {"after", "edge", "zoom-back"} else [fixture["direction"] == 4]
        body = None
        for left in facing:
            body = match(lcd, enemy, atlas, 2 if is_windup else None, left,
                         narrow=scale == 3 and bool(fixture["extra"]))
            if body:
                break
        assert body, (fixture["name"], scale, stage, view, enemy, lcd.oam)
        assert (body["pose"] == 2) == is_windup
        if partial:
            assert body["box"][0] < 0 and body["pieces"] < 13
        else:
            assert body["pieces"] >= (4 if scale == 1 else 6)
        assert body["box"][3]-body["box"][1] > 8*scale
        victim = state.enemies[1]
        other_bodies = {}
        if not partial:
            for other in state.enemies[1:]:
                if other["kind"] >= 4:
                    cut = match(lcd, other, atlas, left=other["x"] > 10)
                    assert cut, (fixture["name"],stage,view,other)
                    other_bodies[str(other["kind"])] = cut
        game.advance(1)
        assert view["tick"] == game.lens.view()["tick"]
        image = game.p.screen.image.convert("RGB")
        png = args.out / f"{fixture['name']}-{stage}-{scale}x.png"
        image.save(png)
        # Along the left edge use the next fully visible cell to verify
        # palette and priority. The matched OAM above also covers the partial cell.
        center = (enemy["x"] + partial, enemy["y"])
        cell = lcd.cell(center)
        actual = list(iter_unpack("BBB", image.crop(cell["box"]).tobytes()))
        assert actual == cell["pixels"], (fixture["name"], stage, view)
        actor_colors = Counter(str(tag) for tag in cell["owner"] if tag is not None)
        return dict(tick=view["tick"], view=view, body=body, enemy=enemy, victim=victim, other_bodies=other_bodies,
                    carts=state.carts, reticle=view["reticle"], cell_actor_pixels=actor_colors,
                    oam=len(lcd.oam), peak_scanline=max(map(len,lcd.lines)),
                    image=png.name, image_sha256=raw_digest(png.read_bytes()))

    results = {}
    for fixture in FIXTURES:
        for scale in (1, 3):
            game = Probe(args.out)
            try:
                game.launch()
                game.enter()
                game.goto(9, 8)
                if scale == 3:
                    game.zoom()
                before_clock = game.lens.snapshot().mine["tick"]
                ptr = game.sim + LAYOUT_SIZE - ENEMY_COUNT * len(ENEMY_FIELDS)
                records = ((fixture["x"],8,fixture["kind"],fixture["hp"],3,2,fixture["target"]),
                           (fixture["victim"],8,5,9,64,1,2), fixture["extra"] or (0,0,0,0,0,0,254))
                for i, value in enumerate(sum(records, ())):
                    game.m[ptr+i] = value
                game.tick(before_clock+1)
                before = sample(game,fixture,scale,"before")
                assert before["enemy"]["phase"] == 2 and before["victim"]["x"] == fixture["victim"]
                game.until(lambda s: s.enemies[0]["phase"] == 3, 6)
                warning = sample(game,fixture,scale,"windup")
                assert warning["enemy"]["timer"] == 8 and warning["victim"]["x"] == fixture["victim"]
                game.until(lambda s: s.enemies[1]["x"] == fixture["landing"], 9)
                after = sample(game,fixture,scale,"after")
                assert after["enemy"]["phase"] == 2 and after["enemy"]["x"] == fixture["x"]
                assert after["victim"]["x"] == fixture["landing"]
                assert warning["tick"] + 8 == after["tick"]
                case = dict(before=before,windup=warning,after=after,pad=game.buttons,fixture=records)
                if fixture["name"] == "fungus":
                    game.until(lambda s: s.enemies[0]["x"] == 9, 7)
                    moved = sample(game,fixture,scale,"step")
                    assert after["body"]["box"][0] - moved["body"]["box"][0] == scale * 8
                    case["step"] = moved
                    if scale == 3:
                        game.goto(15,8)
                        case["edge"] = sample(game,fixture,scale,"edge")
                results[f"{fixture['name']}-{scale}x"] = case
                print(f"{fixture['name']} {scale}x: displaced {fixture['victim']} to {fixture['landing']}, "
                      f"{warning['body']['pieces']} pieces on wind-up, peak {warning['peak_scanline']}",flush=True)
                if scale == 3:
                    game.zoom()
                    assert game.lens.view()["scale"] == 1
                    case["zoom_back"] = sample(game,fixture,1,"zoom-back")
            finally:
                game.p.stop(save=False)

    payload = dict(rom_sha256=raw_digest(args.rom.read_bytes()),
                   symbols_sha256=raw_digest(args.rom.with_suffix(".noi").read_bytes()),
                   method="Cold-boot pad route, three setup records, native simulation and LCD thereafter",
                   cases=results)
    (args.out / "replay.json").write_text(json.dumps(payload,indent=2)+"\n")


if __name__ == "__main__":
    main()
