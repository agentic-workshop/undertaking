#!/usr/bin/env python3
"""Replay the Clock Edition controller and verify both lossless GIFs."""
import argparse
from fractions import Fraction
from hashlib import sha256
from importlib.metadata import version
from itertools import groupby
import json
from pathlib import Path
import os
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image

SIZE = (160, 144)
SCALE = 4
# The PPU scans 154 lines of 456 dots at 4,194,304 dots per second.
SECONDS_PER_LCD_FRAME = Fraction(154 * 456, 4_194_304)
WELL_PERIOD = 64
GALLERY_HOLD = 96
CLOCK_BOX = (136, 0, 160, 24)
ART_BOX = (0, 0, 160, 80)


def load(path):
    return json.loads(path.read_text())


def digest(data):
    return sha256(data).hexdigest()


def capture(run):
    frame = run.p.screen.image.convert("RGB")
    assert frame.size == SIZE
    return frame


def centiseconds(frames):
    return round(100 * frames * SECONDS_PER_LCD_FRAME)


def expected_clock(export, shift, quarter):
    pixels = [row.copy() for row in export["faces"][quarter]]
    digits = str(shift)
    for index, digit in enumerate(digits):
        left = 12 - 2 * len(digits) + 4 * index
        for row, pattern in enumerate(export["numerals"][int(digit)]):
            for column in range(3):
                if pattern & (4 >> column):
                    pixels[17 + row][left + column] = 3
    return bytes(c for row in pixels for ink in row for c in export["ink"][ink])


def uncovered(rgb):
    stride = SIZE[0] * 3
    return b"".join(rgb[i:i + CLOCK_BOX[0] * 3] for i in range(0, 24 * stride, stride)) + rgb[24 * stride:]


def verify_clock(run, frame, export, expected):
    hours = run.s["_realm"] + TABLE["Realm"]["hours"][0]
    actual = run.r("turn"), run.read("Hours", hours, "quarter")
    assert actual == expected
    assert frame.crop(CLOCK_BOX).tobytes() == expected_clock(export, *expected)
    assert run.m[0xff40] & 0x70 == 0x60
    assert (run.m[0xff4a], run.m[0xff4b]) == (0, 7)


def gif(name, frames, output):
    """Coalesce exact repeats, keep exact palette and verify decoded frames."""
    runs = [(pixels, sum(1 for _ in repeats)) for pixels, repeats in groupby(frames)]
    colors = sorted({p[i:i + 3] for p, _ in runs for i in range(0, len(p), 3)})
    assert 1 < len(colors) <= 256
    indexes = {color: index for index, color in enumerate(colors)}
    palette = b"".join(colors)
    timings, images, records = [], [], []
    edge = 0
    for pixels, duration in runs:
        start, edge = edge, edge + duration
        delay = (centiseconds(edge) - centiseconds(start)) * 10
        assert delay > 0
        timings.append(delay)
        indices = bytes(indexes[pixels[i:i + 3]] for i in range(0, len(pixels), 3))
        image = Image.frombytes("P", SIZE, indices)
        image.putpalette(palette)
        images.append(image.resize(tuple(x * SCALE for x in SIZE), Image.Resampling.NEAREST))
        records.append({
            "source_offset": start, "native_frames": duration,
            "delay_ms": delay, "lcd_sha256": digest(pixels),
        })
    assert centiseconds(edge) * 10 == sum(timings)
    path = output / name
    images[0].save(path, save_all=True, append_images=images[1:], duration=timings,
                   loop=0, disposal=1, optimize=False)
    with Image.open(path) as decoded:
        assert decoded.n_frames == len(images) and decoded.info["loop"] == 0
        for index, (pixels, _) in enumerate(runs):
            decoded.seek(index)
            rgb = decoded.convert("RGB")
            expected = Image.frombytes("RGB", SIZE, pixels).resize(rgb.size, Image.Resampling.NEAREST)
            assert rgb.size == (SIZE[0] * SCALE, SIZE[1] * SCALE)
            assert rgb.tobytes() == expected.tobytes(), (name, index, "pixels")
            assert decoded.info["duration"] == timings[index], (name, index, "timing")
    return {
        "file": path.name, "sha256": digest(path.read_bytes()), "bytes": path.stat().st_size,
        "colors": len(colors), "native_frames": len(frames), "gif_frames": len(runs),
        "gif_loop_ms": sum(timings), "frames": records,
    }


def well(run, evidence, art, export, output):
    report = load(evidence / "report.json")
    witness = next(s for s in report["opening"]["scenes"] if s["scene"] == "well")
    first = witness["first_sample_frame"]
    for when, button in report["opening"]["pad"]:
        if when >= first:
            break
        run.advance(when - run.p.frame_count)
        run.p.button(button, delay=report["pad_hold_frames"])
        run.buttons.append((when, button))
    run.advance(first - run.p.frame_count)
    samples = {s["frame"]: s for s in witness["samples"].values()}
    verified_samples = []
    states = []
    frames = []
    expected = [uncovered((art / f"veil-{mask}.rgb").read_bytes()) for mask in range(8)]
    for _ in range(WELL_PERIOD * 3):
        assert run.house(intro.PAGE) == intro.WELL and run.m[run.v + intro.READY]
        assert not run.r("ready")
        index = run.p.frame_count
        mask = run.m[run.v + intro.MASK]
        frame = capture(run)
        verify_clock(run, frame, export, (0, 0))
        assert uncovered(frame.crop(ART_BOX).tobytes()) == expected[mask], (index, mask)
        states.append(mask)
        frames.append(frame.tobytes())
        if index in samples:
            info = samples[index]
            with Image.open(evidence / info["image"]) as png:
                assert digest((evidence / info["image"]).read_bytes()) == info["sha256"]
                assert frame.tobytes() == png.convert("RGB").tobytes()
            verified_samples.append(info["image"])
        run.advance(1)
    assert len(verified_samples) == len(samples)
    start = next(i for i in range(1, WELL_PERIOD + 1) if states[i - 1:i + 1] == [7, 0])
    end = start + WELL_PERIOD
    assert states[start:end] == [mask for mask in range(8) for _ in range(8)]
    assert frames[start:end] == frames[end:end + WELL_PERIOD]
    result = gif("undertaking-the-well.gif", frames[start:end], output)
    Image.frombytes("RGB", SIZE, frames[start]).resize(
        (SIZE[0] * SCALE, SIZE[1] * SCALE), Image.Resampling.NEAREST
    ).save(output / "well-lcd.png")
    result.update({
        "source_first_frame": first + start, "source_end_frame_exclusive": first + end,
        "identical_next_period": True, "clock": {"shift": 0, "quarter": 0},
        "controller": run.buttons, "matching_acceptance_pngs": verified_samples,
        "states": list(range(8)),
    })
    return result


def gallery(run, evidence, seed, art, export, output):
    report = load(evidence / "report.json")
    assert digest(seed) == report["battery"]
    run.resume(2)
    run.desk()
    run.nav("CANDIDATES")
    run.tab(3)
    assert run.u("leaves") == 7
    frames, paintings = [], []
    for record, subject in zip(report["paintings"], export["subjects"][:7], strict=True):
        index, name = record["id"], record["name"]
        run.leaf(index)
        assert name == run.lines()[11].strip() and "[Portraits]" in run.lines()[10]
        assert run.find("PG_CANDIDATE", index) == 0
        expected = {uncovered((art / f"{subject}-{mask}.rgb").read_bytes()) for mask in range(8)}
        seen = set()
        first = run.p.frame_count
        for _ in range(GALLERY_HOLD):
            assert run.page == "CANDIDATES" and run.u("start") == 10
            assert (run.u("tab"), run.u("leaf"), run.u("cursor")) == (3, index, 0)
            frame = capture(run)
            verify_clock(run, frame, export, (2, 0))
            pixels = uncovered(frame.crop(ART_BOX).tobytes())
            assert pixels in expected, (name, run.p.frame_count, digest(pixels))
            seen.add(pixels)
            frames.append(frame.tobytes())
            run.advance(1)
        assert len(seen) >= 2
        paintings.append({
            "subject": name, "source_first_frame": first,
            "source_end_frame_exclusive": run.p.frame_count, "distinct_portrait_states": len(seen),
        })
    result = gif("undertaking-founders-gallery.gif", frames, output)
    result.update({
        "paintings": paintings, "source_save_sha256": digest(seed),
        "clock": {"shift": 2, "quarter": 0}, "controller": run.buttons,
        "edit": f"{GALLERY_HOLD} consecutive VBlanks per settled portrait, cut after each hold",
    })
    return result


def main():
    global Run, intro, TABLE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Enable Python assertions for pixel and timing checks")
    root = args.root.resolve()
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=False)
    evidence = root / "acceptance/undertaking-shift-clock"
    appearance_dir = evidence / "art/appearances"
    gallery_dir = evidence / "art/gallery"
    rom = evidence / "release/undertaking.gbc"
    seed = (root / "acceptance/undertaking-first-shift/lessons/checkpoints/a-spare-hand.sav").read_bytes()
    report = load(appearance_dir / "report.json")
    assert digest(rom.read_bytes()) == report["rom_sha256"]
    assert digest(rom.with_suffix(".noi").read_bytes()) == report["symbols_sha256"]
    assert version("pyboy") == report["pyboy"]
    os.environ["UNDERTAKING_HOURS"] = "1"
    os.environ.pop("UNDERTAKING_TRIAL", None)
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(root / "mine/campaign"), str(root / "mine/tools/replay")]
    from playtest import Run, intro, TABLE
    with TemporaryDirectory(prefix="replay-", dir=output) as directory:
        work = Path(directory)
        art = work / "states"
        subprocess.run(["node", str(gallery_dir / "frames.mjs"), str(art)], check=True)
        export = load(art / "faces.json")
        results = {
            "rom_sha256": report["rom_sha256"], "symbols_sha256": report["symbols_sha256"],
            "emulator": f'PyBoy {version("pyboy")}', "pillow": version("pillow"),
            "native_lcd": SIZE, "display_lcd": [n * SCALE for n in SIZE],
            "native_seconds_per_frame": str(SECONDS_PER_LCD_FRAME),
            "gif_timing": "Cumulative native frame times rounded to centiseconds",
            "pixel_verification": "Compared every decoded pixel with original LCD RGB at 4× nearest scaling",
        }
        run = Run(work / "opening", rom=rom)
        try:
            results["well"] = well(run, appearance_dir, art, export, output)
        finally:
            run.p.stop(save=False)
        print(f'Well verified: {results["well"]["bytes"]:,} bytes.', flush=True)
        run = Run(work / "cabinet", rom=rom, ram=seed)
        try:
            results["gallery"] = gallery(run, gallery_dir, seed, art, export, output)
        finally:
            run.p.stop(save=False)
    (output / "proof.json").write_text(json.dumps(results, indent=2) + "\n")
    print(f'Gallery verified: {results["gallery"]["bytes"]:,} bytes.', flush=True)


if __name__ == "__main__":
    main()
