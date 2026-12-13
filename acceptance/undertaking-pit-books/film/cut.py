#!/usr/bin/env python3
"""Replay the Pit Books journals, cut Ichor and validate the delivered MP4."""

from argparse import ArgumentParser
from dataclasses import asdict, dataclass
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pyboy import PyBoy


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PIT = HERE.parent.relative_to(ROOT)
VISIT = PIT / "release/visit"
TONIC = PIT / "orders/tonic"
ROM = PIT / "release/6de07564/undertaking.gbc"
ROM_SHA = "6de07564ae20804f8bd833fcb6365c115cd89cf8a468b8da2c53501bc9b44c74"
EVIDENCE = {
    VISIT / "scenes.json": "64d5bb359396495c6e8367526a4d1dad3104ee282b3c59b56698b7b973d135d0",
    VISIT / "native.json": "9304b2480b22ab4b02a80f0b51c7e1499ed44c4634c4540bda88cb08cff90d62",
    TONIC / "evidence.json": "173c03cce73103b2f69fd13bb5d8d0931aeccd604a4ac5c80061c5ed10cd78c1",
    TONIC / "prepare/pad.tsv": "bf83f76310d3e9b00d67d27d6219ca9e9f175c217680fbac3a090a331e2b0256",
}
WIDTH, HEIGHT, FPS = 1080, 1188, 24
X, Y, SCALE = 60, 120, 6
LCD_WIDTH, LCD_HEIGHT = 160 * SCALE, 144 * SCALE
BOTTOM = Y + LCD_HEIGHT
PAPER, GOLD, MINT = "#ffe9cd", "#ffc57f", "#8ef1cf"
BRONZE, SHADOW = "#a36a4c", "#4b2d39"
FONTS = {"roman": "Georgia.ttf", "italic": "Georgia Italic.ttf", "label": "Arial Bold.ttf"}


@dataclass(frozen=True)
class Shot:
    visit: str
    anchor: str
    seconds: float
    title: str
    context: str
    caption: tuple[str, str]
    lead: int = 0


NINE = "nine-bells"
IDLE = "physic-row-idle"
WORK = "physic-row-at-work"
PREP = "prepare-tonic"
EDIT = (
    Shot(NINE, "restored", 3.75, "Why is Ichor falling?", "Nine Bells · Shift 0",
         ("Ore at drills is still in the seam.", "Ichor held is stock in the warehouse.")),
    Shot(NINE, "after-one", 3.5, "One shift at Nine Bells", "Shift 1 · Sold 3 ore · Ichor +1",
         ("The pit sells 3 ore.", "The warehouse gains 1 Ichor."), lead=13),
    Shot(NINE, "after-three", 4, "Three more shifts", "Shift 4 · Sold 9 ore · Ichor +3",
         ("Ore at drills|46 → 43 → 34", "Ichor held|0 → 1 → 4"), lead=15),
    Shot(NINE, "last-shift-statement", 3.25, "Read the date", "Nine Bells · Pit statement",
         ("The shift 4 statement covers one shift.", "3 ore sold and 1 Ichor brought in.")),
    Shot(IDLE, "restored", 3.5, "The seam is dry", "Physic Row idle · Shift 23",
         ("Both visits start with 5 Salt, 5 Ichor", "and the same Tonic order at Physic Row.")),
    Shot(IDLE, "after-one", 3, "Run one shift", "Physic Row idle · Shift 24",
         ("Zero ore sold.", "The warehouse still holds 5 Ichor."), lead=12),
    Shot(IDLE, "after-three", 3.5, "Run three more", "Physic Row idle · Shift 27",
         ("Ichor held|5 → 5 → 5", "Both receipts show Ichor +0."), lead=19),
    Shot(PREP, "recipe", 3.5, "The Tonic recipe", "Physic Row · Shift 22",
         ("1 Salt + 1 Ichor makes 1 Tonic.", "")),
    Shot(PREP, "standing-order", 2.75, "A standing order", "Physic Row · Shift 22",
         ("Miss Finch can run it each shift.", ""), lead=8),
    Shot(WORK, "restored", 2.75, "Reopen shift 23", "Physic Row at work",
         ("Same dry pit. Same 5 Ichor.", "Finch is on duty at Physic Row.")),
    Shot(WORK, "after-one", 3.5, "Run one shift again", "Miss Finch on duty · Shift 24",
         ("Zero ore sold.", "The workshop uses 1 Ichor."), lead=14),
    Shot(WORK, "after-three", 4, "Run three more again", "Miss Finch on duty · Shift 27",
         ("Ichor held|5 → 4 → 1", "Finch makes one Tonic each shift."), lead=21),
    Shot(WORK, "warehouse-products", 3.5, "Check the warehouse", "Shift 27 · Products",
         ("1 Tonic has arrived.", "3 more are due."), lead=13),
    Shot(WORK, "physic-row-report", 4.5, "Follow the dispatch", "Now 27 · Report from 24",
         ("2 Tonics are in the post. 1 waits to be sent.", "Finch used the missing Ichor to make Tonic.")),
)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def inputs():
    check(version("pyboy") == "2.9.0", "Replay requires PyBoy 2.9.0")
    rom = (ROOT / ROM).read_bytes()
    check(digest(rom) == ROM_SHA, "Cartridge hash mismatch")
    evidence = {}
    for path, expected in EVIDENCE.items():
        evidence[path] = (ROOT / path).read_bytes()
        check(digest(evidence[path]) == expected, f"Review the cut against changed evidence at {path}")
    native = json.loads(evidence[VISIT / "native.json"])
    scenes = json.loads(evidence[VISIT / "scenes.json"])
    tonic = json.loads(evidence[TONIC / "evidence.json"])
    check(native["rom_sha256"] == tonic["rom_sha256"] == ROM_SHA, "Evidence uses a different cartridge")
    visits = {}
    for scene in scenes:
        slug = scene["slug"]
        if slug in (NINE, IDLE, WORK):
            visits[slug] = dict(native["visits"][slug], save=scene["save"], save_sha256=scene["save_sha256"])
    preparation = tonic["preparation"]
    visits[PREP] = dict(preparation, save="acceptance/undertaking-balance/pad/visits/shift-22.sav",
                        save_sha256=tonic["source_sha256"], signed_sha256=visits[IDLE]["save_sha256"],
                        pad=[(int(frame), button) for frame, button in (
                            line.split() for line in evidence[TONIC / "prepare/pad.tsv"].decode().splitlines()[1:])])
    return rom, visits


def timeline(visits):
    """Hold the controls idle in whole animation cycles, after each checked frame."""
    waits = {slug: {} for slug in visits}
    rows, start = [], 0
    for shot in EDIT:
        anchor = visits[shot.visit]["captures"][shot.anchor]["frame"]
        first = anchor - shot.lead
        last_wait = max(waits[shot.visit], default=0)
        check(first > last_wait, f"An edit overlaps an earlier pause on {shot.visit}")
        paced_start = first + sum(waits[shot.visit].values())
        count = round(shot.seconds * FPS)
        # One near-real-time sample every two or three hardware refreshes.
        frames = [paced_start + frame * 60 // FPS for frame in range(count)]
        length = frames[-1] - (paced_start + shot.lead) + 1
        waits[shot.visit][anchor] = 128 * ((length + 127) // 128)
        rows.append(dict(asdict(shot), start_frame=start, frame_count=count,
                         original_start_refresh=first, original_anchor_refresh=anchor,
                         paced_start_refresh=paced_start, lcd_frames=frames))
        start += count
    return rows, waits, start


def replay(rom, visit, waits, needed):
    journal = (ROOT / visit["save"]).read_bytes()
    check(len(journal) == 8192 and digest(journal) == visit["save_sha256"], "Input journal hash mismatch")

    def time(frame, before_button=False):
        return frame + sum(count for at, count in waits.items() if at < frame or (at == frame and before_button))

    pad = {time(frame, True): button for frame, button in visit["pad"]}
    captures = {time(row["frame"]): (name, row["sha256"]) for name, row in visit["captures"].items()}
    end = visit["frames"] + sum(waits.values())
    player = PyBoy(BytesIO(rom), window="null", sound_emulated=False, ram_file=BytesIO(journal))
    player.set_emulation_speed(0)
    pictures, saved = {}, BytesIO()
    try:
        for frame in sorted(pad.keys() | captures.keys() | needed | {end}):
            # Run each refresh with the renderer on so menu and tile updates match the native run.
            while player.frame_count < frame:
                check(player.tick(1, True, False), f"The emulator stopped before refresh {frame}")
            if frame in captures:
                name, expected = captures[frame]
                png = BytesIO()
                player.screen.image.save(png, format="PNG")
                check(digest(png.getvalue()) == expected, f"Reference capture differs at {name}")
            if frame in needed:
                pictures[frame] = player.screen.image.convert("RGB").tobytes()
            if frame in pad:
                player.button(pad[frame], delay=visit["hold_frames"])
    finally:
        player.stop(save=True, ram_file=saved)
    battery = saved.getvalue()
    check(len(battery) == 8192 and digest(battery) == visit.get("signed_sha256", visit["save_sha256"]),
          "Replay's final journal hash differs")
    return pictures, dict(journal=visit["save"], journal_sha256=digest(journal), saved_sha256=digest(battery),
                          original_refreshes=visit["frames"], paced_refreshes=end, pad_presses=len(pad),
                          hold_refreshes=visit["hold_frames"], waits_after_refresh=waits,
                          verified_pngs_per_pass=len(captures))


def make_mattes(rows, fonts):
    def font(role, size):
        return ImageFont.truetype(str(fonts / FONTS[role]), size)

    yy, xx = np.ogrid[:HEIGHT, :WIDTH]
    light = np.exp(-(((xx - 500) / 520) ** 2 + ((yy - 485) / 570) ** 2))
    gradient = np.stack((15 + 15 * light, 11 + 10 * light, 23 + 12 * light), axis=-1).astype(np.uint8)
    base = Image.fromarray(gradient)
    draw = ImageDraw.Draw(base)
    draw.rectangle((X-7, Y-7, X+LCD_WIDTH+6, BOTTOM+6), outline=BRONZE, width=2)
    draw.rectangle((X-12, Y-12, X+LCD_WIDTH+11, BOTTOM+11), outline=SHADOW, width=2)
    for x in (X-7, X+LCD_WIDTH+6):
        for y in (Y-7, BOTTOM+6):
            draw.polygon([(x-7, y), (x, y-7), (x+7, y), (x, y+7)], fill="#1b1120", outline=GOLD, width=2)
    draw.text((X, 27), "Undertaking", font=font("italic", 32), fill=PAPER, anchor="lm")
    mattes = []
    for row in rows:
        matte = base.copy()
        draw = ImageDraw.Draw(matte)
        draw.text((WIDTH-X, 27), row["context"].upper(), font=font("label", 25), fill=GOLD, anchor="rm")
        title = font("roman", 54)
        check(title.getlength(row["title"]) < LCD_WIDTH, f"Title overflows in {row['anchor']}")
        draw.text((X, 75), row["title"], font=title, fill=PAPER, anchor="lm")
        caption = font("roman", 43)
        weight = font("label", 46)
        for line, y in zip(row["caption"], (1037, 1101), strict=True):
            if "|" in line:
                label, value = line.split("|", 1)
                draw.text((X+26, y), label, font=caption, fill=PAPER, anchor="lm")
                ink = MINT if label.startswith("Ichor") else GOLD
                values = value.split(" → ")
                for x, mark in zip((550, 649, 748, 847, 946),
                                   (values[0], "→", values[1], "→", values[2]), strict=True):
                    draw.text((x, y), mark, font=weight, fill=ink, anchor="mm")
            elif line:
                check(caption.getlength(line) < LCD_WIDTH, f"Caption overflows in {row['anchor']}")
                if not row["caption"][1]:
                    y = 1069
                draw.text((WIDTH//2, y), line, font=caption, fill=PAPER, anchor="mm")
        mattes.append(matte)
    return mattes


def encode(path, rows, pictures, mattes):
    command = ["ffmpeg", "-v", "error", "-y", "-filter_threads", "1", "-f", "rawvideo", "-pixel_format", "rgb24",
               "-video_size", f"{WIDTH}x{HEIGHT}", "-framerate", str(FPS), "-i", "pipe:0", "-an",
               "-vf", "setsar=1,scale=flags=neighbor+accurate_rnd:out_color_matrix=bt709:out_range=tv",
               "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level:v", "4.0", "-threads", "2",
               "-preset", "fast", "-crf", "13", "-g", str(4 * FPS), "-movflags", "+faststart",
               "-metadata", "title=Undertaking · Why is Ichor falling?", str(path)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for row, matte in zip(rows, mattes, strict=True):
            canvas = matte.copy()
            for frame in row["lcd_frames"]:
                lcd = Image.frombytes("RGB", (160, 144), pictures[row["visit"]][frame])
                canvas.paste(lcd.resize((LCD_WIDTH, LCD_HEIGHT), Image.Resampling.NEAREST), (X, Y))
                encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        check(encoder.wait() == 0, "FFmpeg could not encode the movie")


def validate(path, rows, pictures, mattes, count):
    probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)]))
    check([stream["codec_type"] for stream in probe["streams"]] == ["video"], "The MP4 must have one video track")
    stream, = probe["streams"]
    fields = ("codec_name", "width", "height", "sample_aspect_ratio", "avg_frame_rate", "pix_fmt",
              "duration", "nb_frames", "color_space", "color_range")
    track = {key: stream[key] for key in fields}
    expected = ("h264", WIDTH, HEIGHT, "1:1", f"{FPS}/1", "yuv420p", f"{count/FPS:.6f}", str(count), "bt709", "tv")
    check(tuple(track.values()) == expected, f"Unexpected stream characteristics {track}")
    command = ["ffmpeg", "-v", "error", "-filter_threads", "1", "-threads", "2", "-i", str(path),
               "-vf", "scale=flags=neighbor+accurate_rnd:in_color_matrix=bt709:in_range=tv:out_range=pc",
               "-pix_fmt", "rgb24", "-f", "rawvideo", "-threads", "1", "pipe:1"]
    source_hashes, source_errors, lettering_errors = set(), [], []
    with subprocess.Popen(command, stdout=subprocess.PIPE) as decoder:
        for row, matte in zip(rows, mattes, strict=True):
            # Sample rendered glyphs in the header and footer as well as every native pixel centre.
            reference = np.array(matte)
            lettering = np.max(reference, axis=2) >= 125
            lettering[Y-12:BOTTOM+12] = False
            lettering_rgb = reference[lettering].astype(np.int16)
            for refresh in row["lcd_frames"]:
                raw = decoder.stdout.read(WIDTH * HEIGHT * 3)
                check(len(raw) == WIDTH * HEIGHT * 3, "Early end of video during decode")
                decoded = np.frombuffer(raw, dtype=np.uint8).reshape(HEIGHT, WIDTH, 3)
                lcd = decoded[Y+SCALE//2:BOTTOM:SCALE, X+SCALE//2:X+LCD_WIDTH:SCALE]
                source = pictures[row["visit"]][refresh]
                source_hashes.add(digest(source))
                original = np.frombuffer(source, dtype=np.uint8).reshape(144, 160, 3)
                source_errors.append(float(np.abs(lcd.astype(np.int16) - original).mean()))
                lettering_errors.append(float(np.abs(decoded[lettering].astype(np.int16) - lettering_rgb).mean()))
        check(not decoder.stdout.read(1) and decoder.wait() == 0, "Unexpected decoded frames or FFmpeg error")
    check(max(source_errors) < 4 and len(source_hashes) > 30, "The LCD transfer fails fidelity checks")
    check(max(lettering_errors) < 12, "A caption differs from the cut at its intended cue")
    return dict(track=track, audio_tracks=0, decoded_frames=len(source_errors), distinct_lcd_frames=len(source_hashes),
                lcd_max_frame_rgb_mae_255=round(max(source_errors), 4),
                lcd_mean_rgb_mae_255=round(float(np.mean(source_errors)), 4),
                lettering_max_frame_rgb_mae_255=round(max(lettering_errors), 4))


def write_or_verify(path, value, verify):
    data = (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()
    if verify:
        check(path.read_bytes() == data, f"Validation differs from {path.name}")
    else:
        path.write_bytes(data)
    return digest(data)


def main(args):
    rom, visits = inputs()
    rows, waits, count = timeline(visits)
    pictures, replays = {}, {}
    for slug, visit in visits.items():
        replay(rom, visit, {}, set())
        needed = {frame for row in rows if row["visit"] == slug for frame in row["lcd_frames"]}
        pictures[slug], report = replay(rom, visit, waits[slug], needed)
        replays[slug] = report
        print(f"{slug} matched {report['verified_pngs_per_pass']} reference PNGs on each replay", flush=True)
    mattes = make_mattes(rows, args.fonts)
    movie = args.out / "Ichor.mp4"
    if not args.verify:
        args.out.mkdir(parents=True, exist_ok=True)
        encode(movie, rows, pictures, mattes)
    report = validate(movie, rows, pictures, mattes, count)
    edits = []
    for row in rows:
        frames = (pictures[row["visit"]][refresh] for refresh in row["lcd_frames"])
        edit = {key: value for key, value in row.items() if key != "lcd_frames"}
        edit["source_rgb24_sequence_sha256"] = digest(b"".join(frames))
        edits.append(edit)
    manifest = dict(rom=str(ROM), rom_sha256=ROM_SHA, pyboy=version("pyboy"), pillow=version("pillow"),
                    evidence={str(path): hash_ for path, hash_ in EVIDENCE.items()},
                    fonts={name: digest((args.fonts / name).read_bytes()) for name in FONTS.values()},
                    lcd=dict(origin=[X, Y], size=[160, 144], scale=SCALE, fps=FPS,
                             source_sample="paced_start_refresh + floor(60 * shot_frame_index / 24)"),
                    replays=replays, edit=edits, movie_sha256=digest(movie.read_bytes()), movie_bytes=movie.stat().st_size)
    manifest_sha = write_or_verify(args.out / "Ichor.json", manifest, args.verify)
    report.update(rom_sha256=ROM_SHA, movie_sha256=manifest["movie_sha256"], manifest_sha256=manifest_sha)
    write_or_verify(args.out / "validation.json", report, args.verify)
    print(f"Passed {count/FPS:g} seconds, {count} decoded frames, {report['distinct_lcd_frames']} distinct LCD images, no audio", flush=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE)
    parser.add_argument("--fonts", type=Path, default=Path("/System/Library/Fonts/Supplemental"))
    parser.add_argument("--verify", action="store_true", help="Replay and decode the existing film without writing")
    main(parser.parse_args())
