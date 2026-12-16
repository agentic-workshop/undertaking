#!/usr/bin/env python3
"""Check the Well and Central Station in both native city views."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE.parents[1] / "audit/routes"), str(ROOT / "mine/campaign"),
                str(ROOT / "mine/tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

from sweep import Run, press, settle


JOURNAL = ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints/a-house-patent.sav"
LANDMARKS = {"well": 58, "station": 84}
DIAL = (136, 0, 160, 24)


def digest(data):
    return sha256(data).hexdigest()


def model():
    sources = [HERE / "terrain.c", ROOT / "mine/campaign/streets.c", ROOT / "mine/campaign/survey.c"]
    compiler = shlex.split(os.environ.get("CC", "cc"))
    link = "-Wl,-dead_strip" if sys.platform == "darwin" else "-Wl,--gc-sections"
    includes = ["-I" + str(ROOT / "mine" / directory) for directory in ("src", "house", "campaign")]
    with TemporaryDirectory() as folder:
        exe = Path(folder) / "landmark-terrain"
        subprocess.run([*compiler, "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror",
                        "-ffunction-sections", "-fdata-sections", link,
                        "-DMINE_HOUSE", "-DMINE_CAMPAIGN", "-DMINE_HOURS",
                        *includes, *sources, "-o", exe], check=True)
        data = json.loads(subprocess.check_output([exe], text=True))
    assert data["passed"] and data["well_east"] == data["station_east"] == 32768, data
    return data


def move(game, cell):
    x, y = cell % 13, cell // 13
    before = game.u("city")
    for offset, negative, positive in ((x - before % 13, "left", "right"),
                                       (y - before // 13, "up", "down")):
        for _ in range(abs(offset)):
            press(game, negative if offset < 0 else positive)
    assert game.u("city") == cell, game.dump()


def lens(game):
    prior = game.u("overlay")
    game.p.button("a", delay=8)
    game.p.button("b", delay=8)
    settle(game)
    game.check("TOWN")
    assert game.u("overlay") == prior ^ 1


def bg_tiles(game):
    """Read each Window cell as palette attributes and tile pixels."""
    rows = []
    for y in range(14):
        row = []
        for x in range(20):
            cell = 0x9c00 + 32*y + x
            tile, attr = game.m[0, cell], game.m[1, cell]
            # LCDC selects the signed index space at 0x9000.
            unsigned = game.m[0xff40] & 16
            addr = (0x8000 if unsigned else 0x9000) + 16*(tile if unsigned or tile < 128 else tile-256)
            row.append(bytes(game.m[(attr >> 3) & 1, addr:addr+16]) + bytes([attr & ~8]))
        rows.append(row)
    return rows


def tile_ink(tile, x, y):
    lo, hi = tile[2*y:2*y+2]
    shift = 7-x
    return ((hi >> shift) & 1)*2 + ((lo >> shift) & 1)


def ring(tiles):
    """Decode the outside pixels that join neighbouring canal tiles."""
    def pen(x, y):
        return tile_ink(tiles[y//8][x//8], x%8, y%8)
    return [pen(x, y) for y in range(16) for x in range(16) if x in (0, 15) or y in (0, 15)]


def sample(game, name, cell):
    game.advance(3)
    game.check("TOWN")
    x, y = cell % 13, cell // 13
    plan = bool(game.u("overlay"))
    if plan:
        u, v, width = x+1, y+1, 1
    else:
        left, top = min(6, max(0, x-3)), min(6, max(0, y-2))
        u, v, width = 3*(x-left), 3*(y-top), 2
    tiles = bg_tiles(game)
    building = [row[u:u+width] for row in tiles[v:v+width]]
    oam = game.m[0xfe00:0xfea0]
    sprites = [tuple(oam[i:i+4]) for i in range(0, 160, 4) if 8 < oam[i] < 160]
    assert len(sprites) <= 39 and (not plan or len(sprites) == 4)
    assert all(64 <= tile <= 65 and attr & 7 == 1 for _, _, tile, attr in sprites[:4])
    if not plan:
        assert all(not (u*8 <= x-8 < u*8+16 and v*8 <= y-16 < v*8+16)
                   for y, x, _, _ in sprites[4:]) or name.startswith("baseline-"), sprites
    image = game.p.screen.image.convert("RGB")
    crop = image.crop((u*8, v*8, (u+width)*8, (v+width)*8))
    assert len(crop.getcolors()) >= 4, name
    assert len(image.crop(DIAL).getcolors()) >= 4, name
    image.save(game.out / f"{name}.png")
    data = dict(image=f"{name}.png", cell=cell, lens="plan" if plan else "detail",
                lcd_sha256=digest(image.tobytes()), dial_sha256=digest(image.crop(DIAL).tobytes()),
                landmark_sha256=digest(b"".join(t for row in building for t in row)),
                crop_sha256=digest(crop.tobytes()), objects=len(sprites),
                cursor=[(sx, sy, attr) for sy, sx, _, attr in sprites[:4]])
    return data, tiles, building, (u, v)


def native(rom, out, battery, prefix=""):
    game = Run(out, battery, rom=rom)
    frames = {}
    saved = BytesIO()
    try:
        press(game, "start")
        game.check("RESUME")
        press(game, "a")
        game.check("TOWN")
        initial = (game.r("seed"), game.r("turn"), game.r("cash"))
        assert initial[0] == 0x51a7 and game.u("city") == 71 and not game.u("overlay")
        for name, cell in LANDMARKS.items():
            move(game, cell)
            frames[name+"-detail"] = sample(game, prefix+name+"-detail", cell)
            lens(game)
            frames[name+"-plan"] = sample(game, prefix+name+"-plan", cell)
            lens(game)
        assert initial == (game.r("seed"), game.r("turn"), game.r("cash"))
    finally:
        game.p.stop(save=True, ram_file=saved)
    assert saved.getvalue() == battery
    assert game.objects <= 39 and game.scanline <= 10
    return frames, dict(seed=f"{initial[0]:04x}", max_objects=game.objects,
                        max_objects_per_scanline=game.scanline, battery_unchanged=True)


def compare(frames, baseline):
    proof = {}
    for key, (now, tiles, building, corner) in frames.items():
        prior, prior_tiles, prior_building, prior_corner = baseline[key]
        assert corner == prior_corner and now["cursor"] == prior["cursor"], key
        assert now["dial_sha256"] == prior["dial_sha256"], key
        assert now["landmark_sha256"] != prior["landmark_sha256"], key
        assert now["crop_sha256"] != prior["crop_sha256"], key
        u, v = corner
        if now["lens"] == "detail":
            changed = {(x, y) for y in range(14) for x in range(20) if tiles[y][x] != prior_tiles[y][x]}
            # Both new buildings may share the frame. Both are in column 3,
            # which is x=9 in the detail buffer, separated by six tile rows.
            delta = 6 if key.startswith("well-") else -6
            target = {(u+x, v+y) for x in range(2) for y in range(2)}
            neighbor = {(x, y+delta) for x, y in target}
            assert changed.issubset(target | neighbor), (key, changed - target - neighbor)
            assert ring(building) == ring(prior_building), key
            assert now["objects"] <= prior["objects"], key
            proof[key] = dict(canal_perimeter_pixels=60, unchanged_tiles=280-len(changed))
        else:
            changed = {(x, y) for y in range(1, 12) for x in range(1, 14)
                       if tiles[y][x] != prior_tiles[y][x]}
            assert {(7, 5), (7, 7)}.issubset(changed), (key, changed)
            assert len(changed) == 4, (key, changed)
            proof[key] = dict(changed_cells=sorted(changed), unchanged_city_cells=143-len(changed))
    return proof


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--baseline", type=Path, help="Hours link before the landmark art for pixel comparisons")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Keep Python assertions enabled")
    for rom in (args.rom, args.baseline):
        if rom and not (rom.is_file() and rom.with_suffix(".noi").is_file()):
            parser.error(f"Expected a linked ROM and adjacent .noi symbols at {rom}")
    args.out.mkdir(parents=True, exist_ok=True)
    battery = JOURNAL.read_bytes()
    report = dict(rom_sha256=digest(args.rom.read_bytes()), journal_sha256=digest(battery),
                  pyboy=version("pyboy"), model=model())
    frames, report["native"] = native(args.rom, args.out, battery)
    report["native"]["frames"] = {key: data[0] for key, data in frames.items()}
    for view in ("detail", "plan"):
        assert frames["well-"+view][0]["landmark_sha256"] != frames["station-"+view][0]["landmark_sha256"]
    if args.baseline:
        prior, _ = native(args.baseline, args.out, battery, "baseline-")
        report["baseline_rom_sha256"] = digest(args.baseline.read_bytes())
        report["comparison"] = compare(frames, prior)
    report["passed"] = True
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("PASS Saint's Well E7 and Central Station G7 in both map views")


if __name__ == "__main__":
    main()
