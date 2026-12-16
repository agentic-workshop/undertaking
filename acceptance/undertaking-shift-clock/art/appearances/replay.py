#!/usr/bin/env python3
"""Compare the actual Well, Ash Chapel and four opening portraits with their native artwork."""

import argparse
from collections import Counter
from importlib.metadata import version
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "mine/campaign"), str(ROOT / "mine/tools/replay")]
from playtest import E, Run, TABLE, digest, intro

CLOCK = (136, 0, 160, 24)
PORTRAIT = (0, 0, 160, 80)
WAIT_FRAMES = 115
ROM_SHA = "546c5bca21190c0caa6509afb5088961b81561e07c2d38f17e5b96d7f7b762f5"
SYMBOLS_SHA = "7c90221bd25b8c8afda48e0a3d6f4341ccd46cc87372b8492bcf2192b73dc61d"


def uncovered(rgb):
    """Keep every portrait pixel outside the upper-right clock face."""
    stride, clock_left = 160 * 3, 136 * 3
    above = b"".join(rgb[start:start + clock_left] for start in range(0, 24 * stride, stride))
    return above + rgb[24 * stride:]


def stamp(game):
    hours = game.s["_realm"] + TABLE["Realm"]["hours"][0]
    return game.r("turn"), game.read("Hours", hours, "quarter")


def dial_pixels(export, turn, quarter):
    face = [row[:] for row in export["faces"][quarter]]
    digits = str(turn)
    for index, digit in enumerate(digits):
        left = 12 - 2 * len(digits) + 4 * index
        for row, pattern in enumerate(export["numerals"][int(digit)]):
            for column in range(3):
                if pattern & (4 >> column):
                    face[17 + row][left + column] = 3
    return bytes(channel for row in face for ink in row for channel in export["ink"][ink])


def changes(base, variation):
    points = [
        (pixel % 160, pixel // 160)
        for pixel in range(160 * 80)
        if base[pixel * 3:pixel * 3 + 3] != variation[pixel * 3:pixel * 3 + 3]
    ]
    xs, ys = zip(*points)
    return {"pixels": len(points), "bounds_inclusive": [min(xs), min(ys), max(xs), max(ys)]}


def witness(game, reference_dir, export, output, scene, plate, expected, masks, keep):
    # The opening uses the House animation state. Ash Chapel uses the campaign album.
    opening = scene != "ash-chapel"
    if opening:
        assert game.house(intro.PAGE) == expected and game.m[game.v + intro.READY]
        assert not game.r("ready")
    else:
        game.check(expected)
        assert game.lines()[10] == "ASH CHAPEL"
        assert game.u("art") == E["I_WELL"] and game.u("start") == 10
        assert game.r("ready") and game.r("where") == E["CHAPEL"]
    turn, quarter = stamp(game)
    assert (turn, quarter) == ((0, 0) if opening else (1, 0))
    clock = dial_pixels(export, turn, quarter)
    references = [(reference_dir / f"{plate}-{mask}.rgb").read_bytes() for mask in range(8)]
    eligible = {mask: uncovered(references[mask]) for mask in masks}
    assert len(set(eligible.values())) == len(masks)
    counts, captures, first_frame = Counter(), {}, game.p.frame_count
    delayed_matches = 0
    previous_mask = None
    for _ in range(WAIT_FRAMES):
        assert stamp(game) == (turn, quarter)
        if opening:
            assert game.house(intro.PAGE) == expected
            mask = game.m[game.v + intro.MASK]
        else:
            assert game.page == expected and game.u("art") == E["I_WELL"]
            mask = game.u("mask")
        assert mask in eligible, (scene, mask)
        assert game.m[0xff40] & 0x70 == 0x60
        assert (game.m[0xff4a], game.m[0xff4b]) == (0, 7)
        for row in range(3):
            address = 0x9C00 + 32 * row + 17
            assert game.m[0, address:address + 3] == list(range(78 + row * 3, 81 + row * 3))
            assert game.m[1, address:address + 3] == [0x88] * 3
        image = game.p.screen.image
        assert image.size == (160, 144)
        rgb = image.convert("RGB")
        assert rgb.crop(CLOCK).tobytes() == clock, (scene, game.p.frame_count)
        actual = uncovered(rgb.crop(PORTRAIT).tobytes())
        if actual == eligible[mask]:
            counts[mask] += 1
            if mask in keep and counts[mask] == 2:
                path = output / f"{scene}-mask-{mask}.png"
                image.save(path)
                captures[mask] = {"image": path.name, "frame": game.p.frame_count, "sha256": digest(path)}
        else:
            # The LCD can finish scanning just before the new animation state is written.
            assert actual == eligible.get(previous_mask), (scene, mask, game.p.frame_count)
            delayed_matches += 1
        previous_mask = mask
        game.advance(1)
    assert set(counts) == set(masks) and min(counts.values()) >= 2, (scene, counts)
    assert set(captures) == set(keep)
    return {
        "scene": scene,
        "asset": plate,
        "clock": {"shift": turn, "quarter": quarter},
        "first_sample_frame": first_frame,
        "frames_sampled": WAIT_FRAMES,
        "frames_matching_current_mask": dict(sorted(counts.items())),
        "frames_matching_previous_mask": delayed_matches,
        "samples": dict(sorted(captures.items())),
        "changes_from_base": {mask: changes(references[0], references[mask]) for mask in masks if mask},
    }


def check_opening(rom, output, work, exports, dial):
    game = Run(work / "opening", rom=rom)
    try:
        game.key("a", "ORIGIN")
        game.pick_seed(0x51A7)
        proof = [witness(game, exports, dial, output, "inez-shaw", "rider", intro.DEED,
                         (0, 1, 2), (0,))]
        game.tap("a", intro.TOWN)
        game.news()
        game.tap("a", intro.TOWN)
        across = "left" if game.house(intro.WARD) & 1 else "right"
        back = "right" if across == "left" else "left"
        for name, plate, page, move, masks, keep in (
            ("lady-vale", "director", intro.BANK, "up", (0, 1, 2), (0,)),
            ("mr-bell", "broker", intro.CLUB, across, (0, 1, 2), (0,)),
            ("well", "veil", intro.WELL, "down", range(8), (0, 1, 2, 4, 7)),
            ("herr-kessel", "master", intro.STATION, back, (0, 1, 2, 4, 5, 6), (0,)),
        ):
            game.tap(move, intro.TOWN)
            game.tap("a", page)
            proof.append(witness(game, exports, dial, output, name, plate, page, masks, keep))
            game.tap("b", intro.TOWN)
        return {"pad": game.buttons, "scenes": proof}
    finally:
        game.p.stop(save=False)


def check_chapel(rom, output, work, exports, dial):
    game = Run(work / "chapel", rom=rom)
    try:
        game.launch(seed=0x51A7)
        game.travel(E["CHAPEL"])
        proof = witness(game, exports, dial, output, "ash-chapel", "veil", "CHAPEL",
                        range(8), (0, 7))
        return {"pad": game.buttons, "scenes": [proof]}
    finally:
        game.p.stop(save=False)


def main():
    if not __debug__:
        raise SystemExit("Run without Python optimization.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    rom, output = args.rom.resolve(), args.out.resolve()
    assert digest(rom) == ROM_SHA
    assert digest(rom.with_suffix(".noi")) == SYMBOLS_SHA
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="portrait-replay-", dir=output) as directory:
        work = Path(directory)
        exports = work / "art"
        subprocess.run(["node", str(HERE.parent / "gallery/frames.mjs"), str(exports)], check=True)
        dial = json.loads((exports / "faces.json").read_text())
        report = {
            "rom_sha256": ROM_SHA, "symbols_sha256": SYMBOLS_SHA,
            "pyboy": version("pyboy"), "pillow": version("pillow"),
            "deed": "51A7", "pad_hold_frames": 4,
            "lcd": [160, 144], "portrait_box": PORTRAIT, "clock_box": CLOCK,
            "opening": check_opening(rom, output, work, exports, dial),
            "chapel": check_chapel(rom, output, work, exports, dial),
        }
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print("PASS: six appearances, 690 LCD frames and 11 captures.")


if __name__ == "__main__":
    main()
