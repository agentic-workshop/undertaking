#!/usr/bin/env python3
"""The Surveyors, ONO-136. Four real cartridge boots with time to read the menus."""
import argparse
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import re
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE.parents[2] / "undertaking-reach/campaign"),
                str(HERE.parents[2] / "undertaking-exchange/film")]
import colour_check
import film
from film import check, FPS, LCD, ORIGIN, SIZE

# Timing and price captions belong to these two specific controller runs.
ROM = "ce9aaf07efed81a9b4362e77c9c06b5f5b2396a8bd9aff733fdc33cd663c1d68"
RUNS = {
    "route": ("ef162518d7f31743aef084a63c37c1ec036b71cddfc2c85153684080a52896f6", ("bridge", "loop")),
    "approach": ("125ba6ce4a2c44191146620d647c421f51e4f8250588fbbe9ccc401adb324bf6", ("route", "reload")),
}

# Each span is (original LCD frame, seconds, optional last original frame).
# Without an end we wait at the controls, filming new cartridge refreshes.
# The cuts omit menu redraws, the diversion test and most desk navigation.
EDIT = [
    ("Deed 51A7", "bridge", [
        ("title", "The Surveyors   ·   A PyBoy playtest", (100, 2, 200)),
    ]),
    ("Coal Hospice", "bridge", [
        ("express", "An express to Coal Hospice costs $35.", (482, 2.75)),
        ("compare", "Changing trains twice saves us $15.", (511, 3.25)),
    ]),
    ("The atlas", "bridge", [
        ("proposed-first", "One link is missing from the sleeper route.", (564, 2.5)),
        ("proposed-zoom", "A + B zooms in on Dove Relay.", (628, 2)),
        ("proposed-second", "The track to Vein Abbey is already open.", (643, 2.25)),
        ("proposed-third", "So is the last leg to Coal Hospice.", (658, 2)),
    ]),
    ("Dove Relay", "bridge", [
        ("offer", "We sign the $20 petition for Dove Relay.", (855, 2.5)),
        ("connected", "The sleeper now takes three shifts.", (884, 2.25)),
    ]),
    ("Dove Relay", "loop", [
        ("paid-first", "After a restart, our link is in service.", (561, 1.5), (625, 1.5)),
    ]),
    ("Harrow Avenue", "route", [
        ("west-edge", "In a second journal we head west.", (331, .75), (515, 1, 568), (620, 1, 655)),
        ("destination", "Our land stops short of C1 on Harrow Avenue.", (693, 2.75)),
        ("plan-3", "Plan an approach from the edge at C4.", (721, 2.5)),
        ("mark-C3", "Three amber pins mark the way.", (754, 2)),
        ("ribbon-C3", "A + B shows the route on the street plan.", (785, 2.5)),
        ("cancelled", "Back out and the whole $61 stays put.", (1012, 1.25), (1115, 1.25)),
    ]),
    ("Three deeds", "route", [
        ("C3-quote", "We sign for C3 at $11. Ward rents double.", (1276, 1.75), (1305, 1)),
        ("plan-2", "Our boundary advances to C3.", (1332, 2)),
        ("C2-quote", "C2 on Ash Avenue costs $9.", (1381, 1.5), (1410, .75)),
        ("plan-1", "Only Harrow Avenue remains.", (1435, 1.75)),
        ("C1-quote", "The $11 deed for C1 lifts ward support.", (1484, 1.75), (1513, 1.25)),
        ("arrived", "Three shifts and $31 bring us to C1.", (1532, 1.25), (1583, 1.5)),
    ]),
    ("Homecoming", "reload", [
        ("restored", "We reopen the book and walk back.", (277, .75, 320), (332, 1.75, 425)),
        ("restored-goal", "Harrow Avenue is ours. Support stands at 3/5.", (455, 3)),
    ]),
]


def digest(data):
    return sha256(data).hexdigest()


def timeline():
    """Give idle animations whole 128-refresh cycles before the next input."""
    shots, waits, cue = [], {}, 0
    for title, boot, rows in EDIT:
        pauses = waits.setdefault(boot, {})
        for anchor, caption, *spans in rows:
            lcd = []
            for at, seconds, *end in spans:
                check(not pauses or at > max(pauses), f"Overlapping waits in {boot}")
                offset = sum(pauses.values())
                count = round(FPS * seconds)
                if end:
                    # Play a contiguous moving interval, e.g. crossing town.
                    last, = end
                    frames = [at + round(i*(last-at)/(count-1)) for i in range(count)]
                else:
                    # Let nearly 60 real LCD refreshes play per output second.
                    frames = [at + round(i*60/FPS) for i in range(count)]
                    pauses[at] = 128 * (1 + (frames[-1]-at)//128)
                lcd.extend(f + offset for f in frames)
            shots.append(dict(boot=boot, title=title, anchor=anchor, caption=caption,
                              cue=cue, lcd=lcd))
            cue += len(lcd)
    return shots, waits, cue


def timed(name, trial, waits):
    """Wait *after* the reference image but *before* pressing any buttons."""
    record = trial["replay"]
    def shifted(frame, button=False):
        return frame + sum(n for t, n in waits.items() if t < frame or (button and t == frame))
    return dict(name=name, frames=record["frames"]+sum(waits.values()),
                pad=[[shifted(t, True), *keys] for t, *keys in record["pad"]],
                hold_frames=record["hold_frames"],
                captures={k:dict(v, frame=shifted(v["frame"])) for k,v in record["captures"].items()},
                save_sha256=trial.get("saved_sha256", trial["loaded_sha256"]))


def replay(proof, rom, shots, waits):
    """Run unaltered tapes and paced takes. Carry each actual battery into boot two."""
    check(digest(rom) == ROM, "Use the ce9aaf07 release cartridge")
    sources, receipts = {}, {}
    for run, (expected, names) in RUNS.items():
        folder = proof / run
        raw = (folder / (run+".json")).read_bytes()
        check(digest(raw) == expected, f"Recheck edit timing against changed {run} tape")
        tape = json.loads(raw)
        check(tape["rom_sha256"] == ROM, "Wrong replay ROM")
        initial = (ROOT / tape["source"]).read_bytes()
        receipt = dict(tape_sha256=expected, source=tape["source"], boots={})
        for pace in (False, True):
            ram = initial
            for name in names:
                trial = tape[name]
                check(len(ram) == 8192 and digest(ram) == trial["loaded_sha256"], name+" input journal")
                log = timed(name, trial, waits[name] if pace else {})
                needed = {f for s in shots if s["boot"] == name for f in s["lcd"]} if pace else set()
                photos, ram = film.playback(rom, folder, log, ram, needed)
                if "saved_sha256" in trial:
                    check(ram == (folder / name / "journal.sav").read_bytes(), name+" journal bytes")
                if pace:
                    sources[name] = photos
                    receipt["boots"][name] = dict(
                        loaded_sha256=trial["loaded_sha256"], save_sha256=digest(ram),
                        original_frames=trial["replay"]["frames"], paced_frames=log["frames"],
                        waits=waits[name], pad=log["pad"], hold_frames=log["hold_frames"],
                        exact_photos_per_pass=len(log["captures"]),
                        rgb24_sha256={f:digest(pic.tobytes()) for f,pic in photos.items()})
                    print(f"{name}: matched {len(log['captures'])} captures twice, "
                          f"{len(photos)} LCD frames in cut", flush=True)
        receipts[run] = receipt
    return sources, receipts


def lettering(base, fonts, shot):
    """Set all titles outside the untouched LCD rectangle."""
    canvas = base.copy()
    draw = ImageDraw.Draw(canvas)

    def face(name, points):
        return ImageFont.truetype(str(fonts / (name+".otf")), points)

    draw.text((60, 46), "Undertaking", font=face("P052-BoldItalic", 52),
              anchor="lm", fill=film.PAPER)
    heading = face("NimbusSans-Bold", 27)
    cursor = 1020
    for glyph in reversed(shot["title"].upper()):
        draw.text((cursor, 48), glyph, font=heading, anchor="rm", fill=film.GOLD)
        cursor -= heading.getlength(glyph) + 2
    check(cursor > 703, "Long header " + shot["title"])
    pieces = re.split(r"(\$\d+|[AC]\d|A \+ B|3/5)", shot["caption"])
    for size in range(46, 37, -1):
        caption = face("P052-Roman", size)
        width = sum(caption.getlength(piece) for piece in pieces)
        if width <= LCD[0]:
            break
    check(width <= LCD[0], "Long caption " + shot["caption"])
    cursor = (SIZE-width)/2
    for i, piece in enumerate(pieces):
        draw.text((cursor, 1032), piece, font=caption, anchor="lm",
                  fill=film.GOLD if i % 2 else film.PAPER)
        cursor += caption.getlength(piece)
    return canvas


def progress(canvas, stops, frame, count):
    """A small running light in the upper margin marks elapsed film time."""
    draw = ImageDraw.Draw(canvas)
    def x(t):
        return 408 + round(t*272/(count-1))
    draw.line((408, 46, 680, 46), film.BRONZE, width=2)
    draw.line((408, 46, x(frame), 46), film.MINT, width=2)
    for stop in stops:
        film.lozenge(draw, x(stop), 46, 5, film.MINT if stop <= frame else film.BRONZE)
    film.lozenge(draw, x(frame), 46, 11, film.MINT)
    film.lozenge(draw, x(frame), 46, 5, film.INK)


def encode(movie, shots, count, pictures, fonts):
    stops = [s["cue"] for i,s in enumerate(shots)
             if not i or shots[i-1]["title"] != s["title"]] + [count-1]
    base = film.mount()
    mattes = [lettering(base, fonts, shot) for shot in shots]
    cmd = ["ffmpeg", "-v", "error", "-y", "-filter_threads", "1",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{SIZE}x{SIZE}",
           "-r", str(FPS), "-i", "pipe:0", "-an",
           "-vf", "scale=flags=neighbor+accurate_rnd:out_color_matrix=bt709:out_range=tv",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high",
           "-level:v", "4.0", "-threads", "2", "-preset", "fast", "-crf", "14",
           "-g", str(4*FPS), "-movflags", "+faststart",
           "-metadata", "title=Undertaking · The Surveyors", str(movie)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for matte, shot in zip(mattes, shots, strict=True):
            canvas = matte.copy()
            for i, frame in enumerate(shot["lcd"]):
                canvas.paste(matte.crop((380, 30, 700, 62)), (380, 30))
                progress(canvas, stops, shot["cue"]+i, count)
                lcd = pictures[shot["boot"]][frame]
                canvas.paste(lcd.resize(LCD, Image.Resampling.NEAREST), ORIGIN)
                encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        check(encoder.wait() == 0, "Film encoding failed")


def main(args):
    movie = args.out / "the-surveyors.mp4"
    manifest = movie.with_suffix(".json")
    args.out.mkdir(parents=True, exist_ok=True)
    shots, waits, count = timeline()
    sources, receipts = replay(args.proof, args.rom.read_bytes(), shots, waits)
    if not args.verify:
        encode(movie, shots, count, sources, args.fonts)
    stream = film.inspect(movie, count)
    data = dict(rom_sha256=ROM, pyboy=version("pyboy"), pillow=version("pillow"),
                ffmpeg=subprocess.check_output(["ffmpeg", "-version"], text=True).splitlines()[0],
                replays=receipts, shots=shots, track=stream, seconds=count/FPS,
                bytes=movie.stat().st_size, mp4_sha256=digest(movie.read_bytes()))
    raw = (json.dumps(data, indent=2)+"\n").encode()
    if args.verify:
        previous, measured = json.loads(manifest.read_bytes()), json.loads(raw)
        for key in ("rom_sha256", "replays", "shots", "track", "seconds", "bytes", "mp4_sha256"):
            check(previous[key] == measured[key], "Manifest mismatch at "+key)
    pixels = {(name,t):np.frombuffer(pic.tobytes(), dtype=np.uint8)
              for name, frames in sources.items() for t,pic in frames.items()}
    report = colour_check.compare(movie, data, pixels)
    check(report["max_frame_mae"] < 4, "Excessive RGB error")
    check(report["distinct"] >= 150, "Too few distinct LCD pictures")
    report.update(rom_sha256=ROM, mp4_sha256=data["mp4_sha256"],
                  manifest_sha256=digest(manifest.read_bytes() if args.verify else raw))
    colour = args.out / "colour-check.json"
    if args.verify:
        published = json.loads(colour.read_bytes())
        for key in ("rom_sha256", "mp4_sha256", "manifest_sha256", "frames", "distinct"):
            check(published[key] == report[key], "Colour report mismatch at "+key)
    else:
        manifest.write_bytes(raw)
        colour.write_text(json.dumps(report, indent=2)+"\n")
    print(f"PASS {count/FPS:g}s, {count} frames, {report['distinct']} distinct LCD images, "
          f"mean error {report['mae']}/255, worst frame {report['max_frame_mae']}/255, "
          f"{movie.stat().st_size} bytes, SHA-256 {data['mp4_sha256']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=film.BUILD/"undertaking.gbc")
    parser.add_argument("--proof", type=Path, default=film.BUILD/"playtest")
    parser.add_argument("--fonts", type=Path, default=film.FONTS)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--verify", action="store_true", help="Replay and check an existing film without writing it")
    main(parser.parse_args())
