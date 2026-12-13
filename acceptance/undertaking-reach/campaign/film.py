"""Cut The Salt Line from a cold replay of capital.json on its recorded ROM.

Only the controller log enters the game. All 160 × 144 pictures come from the
replay, including action between the photographs. The matte never covers them.
"""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess

from PIL import Image, ImageDraw, ImageFont, ImageOps
from pyboy import PyBoy


BUILD = Path(__file__).resolve().parents[3] / "mine/build/campaign"
FPS = 24
SCALE = 6
SIZE = 1080
LCD = (160*SCALE, 144*SCALE)
ORIGIN = (60, 104)  # Even edges for the 4:2:0 encoder.
FONTS = Path("/usr/share/fonts/opentype/urw-base35")

# Each shot names a verified capture, its duration and a caption. A range
# selects the interval between two pad events relative to that capture. A
# single number is a cut to that event. For the idle title and station scene,
# 'lcd' instead counts refreshes. Repeated frames hold the result for reading.
REEL = [
    ("Nine Bells", [
        ("title", 2.5, "Deed 51A7   ·   A PyBoy playtest", (-100, 0), "lcd"),
        ("inez", 2.0, "Ten years of wages buy us one pit."),
        ("saint-orra", 2.25, "We leave for Saint Orra to find a buyer.", (0, 150), "lcd"),
        ("accident", 2.5, "Bad news rides in. The lift has broken."),
        ("offer", 2.75, "We tell the bank it’s for a drill. $80 in, $88 due."),
    ]),
    ("Two pits", [
        ("fitting", 1.75, "$12 puts the lift back to work.", (0, 1)),
        ("inspection", 2.0, "A $23 drill gets us through the audit.", -14),
        ("region", 2.25, "One shift north lies Red Abbey.", (-3, 0)),
        ("claim", 2.5, "A second pit for $53. Still no Salt."),
    ]),
    ("White Stair", [
        ("town", 2.25, "Saint Orra needs Salt for Glass and Tonic."),
        ("rail-credit", 2.25, "Lady Vale lends $48. We owe her $56."),
        ("before-rail", 2.25, "White Stair is four shifts away by road."),
        ("surveyor", 3.25, "We plot a railway across seven hexes.", (-9, 0)),
        ("petition", 2.5, "The track costs $47 and earns $1 a shift."),
        ("white-stair-line", 2.75, "The gold line cuts the trip to one shift."),
    ]),
    ("Freight", [
        ("after-rail", 1.5, "We ride out for a sample."),
        ("white-stair-charter", 2.75, "A $20 charter sends one Salt every third shift."),
        ("white-stair-charter", 2.5, "The train takes us home to Saint Orra.", (3, 12)),
    ]),
    ("Gaslight", [
        ("avenue-offer", 3.0, "Across the canal we lease the Glassworks for $32.", (-27, -21)),
        ("avenue-offer", 2.0, "We outbid Ebert for Ash Avenue at $13.", 1),
        ("avenue-offer", 2.0, "Gas lamps cost $6 and one Cinder.", 3),
        ("quay-deed", 2.0, "For $11, Swan Quay flanks Council."),
        ("city-control", 2.5, "Two rents and a lamp light the Council star.", (-1, 0)),
        ("privilege-star", 2.5, "Each canvass now costs $4 less."),
    ]),
    ("The Seal", [
        ("signed-books", 1.5, "We sign the books on shift 22."),
        ("ticket", 1.0, "Power off. Power on."),
        ("restored", 2.5, "Our railway and streets survive the restart.", (0, 6)),
        ("recipes", 2.25, "Four lots of Salt reach the workshops."),
        ("binding", 1.25, "Salt and Cinder make Glass.", (-41, -40)),
        ("binding", 1.25, "Glass and Cinder make a Coil.", (-29, -28)),
        ("binding", 1.25, "Salt and Ichor make Tonic.", (-11, -10)),
        ("binding", 2.25, "A Coil and Tonic make the Seal we need.", (0, 1)),
    ]),
    ("The ballot", [
        ("reopened-pit-0", 1.75, "We spend $22 to reopen both pits."),
        ("city-expanded", 2.0, "By shift 36 the city has grown around us.", (0, 6)),
        ("borough", 3.0, "Physic Row and Engine Hall cost $76 together.", (-43, -30)),
        ("borough", 2.0, "Six canvasses. Savings of $24.", (0, 2)),
        ("votes", 2.5, "Three wards give us their votes."),
        ("votes", 2.5, "Two working pits spare us the election bond.", 3),
    ]),
    ("Mount Orra", [
        ("ascent", 3.25, "We win the city. The mountain hears.", (-2, 0)),
    ]),
]


def timeline(boots):
    """Resolve the edit to an ordered list of actual LCD frame numbers."""
    anchors = {}
    for boot in boots:
        events = sorted({row[0] for row in boot["pad"]})
        for name, capture in boot["captures"].items():
            anchors[name] = boot["name"], capture["frame"], events

    frames = 0
    for chapter, (title, takes) in enumerate(REEL):
        for anchor, seconds, caption, *source in takes:
            boot, frame, events = anchors[anchor]
            interval = source[0] if source else 0
            offsets = interval if isinstance(interval, tuple) else (interval, interval)
            if len(source) > 1:
                start, end = (frame + delta for delta in offsets)
            else:
                start, end = (events[events.index(frame) + delta] for delta in offsets)
            if boot == "election" and end > anchors["ascent"][1]:
                raise ValueError("The film ends before the summit")
            count = round(seconds*FPS)
            lead = count//8
            motion = count - lead - count//4
            lcd = [start + round((end-start)*max(0, min(i-lead, motion))/motion)
                   for i in range(count)]
            yield dict(chapter=chapter+1, title=title, cue=frames, anchor=anchor,
                       caption=caption, boot=boot, lcd=lcd)
            frames += count


def check(condition, message):
    if not condition:
        raise ValueError(message)


def check_terms(tape):
    """Do not publish the old price captions over a rebalanced campaign."""
    check(tape["seed"] == "51A7" and tape["totals"]["saved"] == 24 and
          tape["totals"]["used"] == 4, "Review the route captions")
    ledger = [row for boot in tape["boots"] for row in boot["ledger"]]
    for action, expected in (("LOCAL_BUILD", [23]), ("BUY", [53, 32, 37, 39]),
                             ("CONNECT", [47]), ("CHARTER", [20]), ("BLOCK", [13, 11]),
                             ("IMPROVE", [6]), ("REPAIR", [7, 15, 11]), ("STAND", [0])):
        costs = [row["cost"] for row in ledger if row["action"] == action]
        check(costs == expected, f"Review {action} captions for new costs {costs}")


def playback(rom, folder, boot, ram, needed):
    """Verify all reference photos, including those outside the edit."""
    pad, photos = defaultdict(list), defaultdict(list)
    for frame, key, *held in boot["pad"]:
        pad[frame].append((key, held[0] if held else boot["hold_frames"]))
    for name, row in boot["captures"].items():
        photos[row["frame"]].append((name, row["sha256"]))
    player = PyBoy(BytesIO(rom), window="null", sound_emulated=False,
                   ram_file=BytesIO(ram) if ram else None)
    player.set_emulation_speed(0)
    frames, battery = {}, BytesIO()
    try:
        for frame in sorted(set(pad) | set(photos) | needed | {boot["frames"]}):
            player.tick(frame-player.frame_count, True, False)
            check(player.frame_count == frame, f"Replay stopped before {frame}")
            for name, digest in photos.get(frame, ()):
                path = folder / boot["name"] / (name+".png")
                data = path.read_bytes()
                check(sha256(data).hexdigest() == digest, f"Changed photograph at {path}")
                with Image.open(BytesIO(data)) as original:
                    check(original.size == (160, 144) and
                          original.convert("RGBA").tobytes() == player.screen.image.convert("RGBA").tobytes(),
                          f"Cartridge differs at {path}, frame {frame}")
            if frame in needed:
                frames[frame] = player.screen.image.convert("RGB")
            for key, held in pad.get(frame, ()):
                player.button(key, delay=held)
    finally:
        player.stop(save=True, ram_file=battery)
    ram = battery.getvalue()
    check(len(ram) == 8192 and sha256(ram).hexdigest() == boot["save_sha256"],
          f"Battery mismatch on {boot['name']}")
    return frames, ram


def verify(folder, rom, tape, shots):
    sources, receipts, ram = {}, [], None
    for boot in tape["boots"]:
        name = boot["name"]
        needed = {f for shot in shots if shot["boot"] == name for f in shot["lcd"]}
        sources[name], ram = playback(rom, folder, boot, ram, needed)
        receipt = dict(boot=name, frames=boot["frames"], inputs=len(boot["pad"]),
                       exact_photos=len(boot["captures"]), save_sha256=boot["save_sha256"],
                       rgb24_sha256={f:sha256(pic.tobytes()).hexdigest()
                                     for f, pic in sources[name].items()})
        print(f"{name} verified {receipt['exact_photos']} photographs, {len(needed)} source frames",
              flush=True)
        receipts.append(receipt)
    return sources, receipts


INK = "#100c1b"
GOLD = "#efb275"
PAPER = "#ffe9cd"
BRONZE = "#9f5e47"
MINT = "#80f1d0"


def lozenge(draw, x, y, r, color):
    draw.polygon([(x, y-r), (x+r, y), (x, y+r), (x-r, y)], fill=color)


def mount():
    light = Image.radial_gradient("L").resize((SIZE, SIZE))
    canvas = ImageOps.colorize(light, "#492031", INK)
    draw = ImageDraw.Draw(canvas)
    x, y = ORIGIN
    w, h = LCD
    draw.rectangle((x-10, y-10, x+w+9, y+h+9), fill=INK, outline=BRONZE, width=2)
    draw.rectangle((x-4, y-4, x+w+3, y+h+3), outline=GOLD, width=2)
    for u, v, dx, dy in ((x, y, 1, 1), (x+w, y, -1, 1),
                         (x, y+h, 1, -1), (x+w, y+h, -1, -1)):
        def ruling(points):
            draw.line([(u+dx*a, v+dy*b) for a, b in points], GOLD, 2)
        ruling([(-16, 74), (-16, 14), (14, -16), (74, -16)])
        ruling([(-22, 44), (-22, 24), (24, -22), (44, -22)])
        lozenge(draw, u-10*dx, v-10*dy, 9, GOLD)
        lozenge(draw, u-10*dx, v-10*dy, 5, INK)
    return canvas


def matte(base, fonts, shot):
    """Keep the chapter rail and caption in the margins at every frame."""
    canvas = base.copy()
    draw = ImageDraw.Draw(canvas)
    def face(name, size):
        return ImageFont.truetype(str(fonts / (name+".otf")), size)
    draw.text((60, 46), "The Salt Line", font=face("P052-BoldItalic", 52),
              anchor="lm", fill=PAPER)
    label = f"{shot['chapter']:02}    {shot['title'].upper()}"
    font = face("NimbusSans-Bold", 28)
    cursor = 1020
    for i in range(len(label)-1, -1, -1):
        draw.text((cursor, 48), label[i], font=font, anchor="rm",
                  fill=MINT if i < 2 else GOLD)
        cursor -= font.getlength(label[i]) + 2
    left, gap, cy = 400, 40, 46
    right = left + (len(REEL)-1)*gap
    check(cursor > right+20, f"Header overflow in {label}")
    draw.line((left, cy, right, cy), BRONZE, width=2)
    draw.line((left, cy, left+(shot["chapter"]-1)*gap, cy), MINT, width=2)
    for i in range(1, len(REEL)+1):
        x = left+(i-1)*gap
        if i == shot["chapter"]:
            lozenge(draw, x, cy, 13, MINT)
            lozenge(draw, x, cy, 9, INK)
        lozenge(draw, x, cy, 5, MINT if i <= shot["chapter"] else BRONZE)
    parts = re.split(r"(\$\d+)", shot["caption"])
    for size in range(46, 36, -1):
        font = face("P052-Roman", size)
        width = sum(font.getlength(word) for word in parts)
        if width <= LCD[0]:
            break
    check(width <= LCD[0], "Long caption " + shot["caption"])
    cursor = (SIZE-width)/2
    for i, word in enumerate(parts):
        draw.text((cursor, 1032), word, font=font, anchor="lm", fill=GOLD if i%2 else PAPER)
        cursor += font.getlength(word)
    return canvas


def encode(path, shots, sources, fonts):
    """Nearest-neighbour 6× enlargement. The encoder only converts colour."""
    base = mount()
    command = [
        "ffmpeg", "-v", "error", "-y", "-filter_threads", "1",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{SIZE}x{SIZE}",
        "-r", str(FPS), "-i", "pipe:0", "-an",
        "-vf", "scale=flags=neighbor+accurate_rnd:out_color_matrix=bt709:out_range=tv",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high",
        "-level:v", "4.0", "-threads", "2", "-preset", "medium", "-crf", "20",
        "-g", str(9*FPS), "-movflags", "+faststart",
        "-metadata", "title=Undertaking · The Salt Line", str(path),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for shot in shots:
            canvas = matte(base, fonts, shot)
            previous = None
            for frame in shot["lcd"]:
                image = sources[shot["boot"]][frame]
                rgb = image.tobytes()
                if previous != rgb:
                    canvas.paste(image.resize(LCD, Image.Resampling.NEAREST), ORIGIN)
                    raw = canvas.tobytes()
                    previous = rgb
                encoder.stdin.write(raw)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Could not encode the film")


def inspect(path, count):
    """Decode the finished file, requiring the expected silent H.264 track."""
    report = subprocess.check_output([
        "ffprobe", "-v", "error", "-count_frames", "-of", "json", "-show_entries",
        "stream=codec_name,codec_tag_string,width,height,pix_fmt,r_frame_rate,nb_read_frames",
        str(path)])
    track, = json.loads(report)["streams"]
    check(track == dict(codec_name="h264", codec_tag_string="avc1", pix_fmt="yuv420p",
                        width=SIZE, height=SIZE, r_frame_rate=f"{FPS}/1",
                        nb_read_frames=str(count)), f"Unexpected video stream {track}")
    return track


def main(args):
    raw = (args.proof / "capital.json").read_bytes()
    tape = json.loads(raw)
    rom = args.rom.read_bytes()
    check(sha256(rom).hexdigest() == tape["rom_sha256"], "Run capital.py on this ROM first")
    check_terms(tape)
    shots = list(timeline(tape["boots"]))
    count = sum(len(s["lcd"]) for s in shots)
    args.out.mkdir(parents=True, exist_ok=True)
    movie = args.out / "the-salt-line.mp4"
    sources, receipts = verify(args.proof, rom, tape, shots)
    encode(movie, shots, sources, args.fonts)
    stream = inspect(movie, count)
    proof = dict(rom_sha256=tape["rom_sha256"], tape_sha256=sha256(raw).hexdigest(),
                 pyboy=version("pyboy"), pillow=version("pillow"),
                 ffmpeg=subprocess.check_output(["ffmpeg", "-version"], text=True).splitlines()[0],
                 replays=receipts, shots=shots, track=stream, seconds=count/FPS,
                 bytes=movie.stat().st_size, mp4_sha256=sha256(movie.read_bytes()).hexdigest())
    movie.with_suffix(".json").write_text(json.dumps(proof, indent=2)+"\n")
    print(f"PASS {movie}   {count/FPS:g}s   {proof['bytes']/1048576:.2f} MiB   {proof['mp4_sha256']}")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=BUILD/"undertaking.gbc")
    parser.add_argument("--proof", type=Path, default=BUILD/"playtest/capital")
    parser.add_argument("--fonts", type=Path, default=FONTS, help="Folder of URW Base 35 OpenType fonts")
    parser.add_argument("--out", type=Path, required=True, help="Output directory")
    main(parser.parse_args())
