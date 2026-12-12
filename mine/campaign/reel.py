#!/usr/bin/env python3
"""Cold-boot deep_test.py pad replays as native-speed GIFs.

    python reel.py ../build/campaign/deep/pad.json ../build/campaign/reel --scale 5
    python reel.py deep/pad.json reel --clip west --clip gem-crane

Requires PyBoy, Pillow and ImageMagick 7 (magick). No saves or symbols are used.
Each clip replays up to the named capture, then leaves the pad released so the
camera stays put. All frame numbers are PyBoy frame counts from that cold boot.
"""
import argparse
import hashlib
import io
import json
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor
from importlib.metadata import version
from pathlib import Path

from PIL import Image
from pyboy import PyBoy

ROM = Path(__file__).resolve().parents[1] / "build/campaign/undertaking.gbc"
# Lead-in, tail and contact stills relative to each verified deep_test frame.
# Follow the cart, enemy, rising cage and cargo transfer in that order.
SHOTS = {
    "west": (0, 404, (0, 94, 138, 400)),
    "impact": (108, 40, (-80, -40, -20, 0)),
    "gem-hoist": (56, 120, (0, 21, 42, 63)),
    "gem-crane": (244, 112, (-198, -143, -106, 30)),
}
MAGICK = ["magick", "-limit", "thread", "1"]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def capture(cart, log, name, tmp):
    """Render every scanout in the shot. Coalesce only byte-identical holds."""
    anchor = log["captures"][name]
    start = anchor["frame"] - SHOTS[name][0]
    end = anchor["frame"] + SHOTS[name][1]
    frames = []
    previous = None
    p = PyBoy(io.BytesIO(cart), window="null", sound_emulated=False)
    p.set_emulation_speed(0)
    try:
        for when, key in log["pad"]:
            if when >= anchor["frame"]:
                break
            if when + log["hold_frames"] >= start:
                raise ValueError(f"{name} needs a shorter lead-in at frame {when}")
            p.tick(when - p.frame_count, False, False)
            p.button(key, delay=log["hold_frames"])
        p.tick(start - p.frame_count - 1, False, False)
        for number in range(start, end + 1):
            p.tick(1, True, False)
            image = p.screen.image
            if number != p.frame_count or image.size != (160, 144) or image.mode != "RGBA":
                raise RuntimeError(f"Unexpected scanout at {number}")
            if number == anchor["frame"]:
                buf = io.BytesIO()
                image.save(buf, format="PNG")
                if sha(buf.getvalue()) != anchor["sha256"]:
                    raise ValueError(f"{name} frame {number} differs from the original capture")
            raw = image.tobytes()
            if raw == previous:
                continue
            field = memoryview(raw).cast("I")[:160*128]
            if len(set(field)) < 4:
                raise ValueError(f"Blank field in {name} at frame {number}")
            changed = 0 if previous is None else sum(
                a != b for a, b in zip(field, memoryview(previous).cast("I")))
            image.save(tmp / f"{number}.png")
            frames.append(dict(frame=number, field_changes=changed, rgba_sha256=sha(raw)))
            previous = raw
    finally:
        p.stop(save=False)

    # 70,224 dots per frame. Delta against the cumulative deadline prevents
    # rounding drift. A 1cs GIF delay gets clamped to 100ms in many viewers.
    elapsed = 0
    for i, item in enumerate(frames):
        until = frames[i+1]["frame"] if i+1 < len(frames) else end + 1
        deadline = round((until-start) * 70224 * 100 / 4194304)
        item["hold_cs"] = max(2, deadline - elapsed)
        elapsed += item["hold_cs"]
    return frames


def verify(path, frames, scale):
    """Independently decode the GIF. Check each pixel and every delay."""
    width = 160 * scale
    with Image.open(path) as gif:
        if gif.size != (width, 144*scale) or gif.n_frames != len(frames) or gif.info["loop"] != 0:
            raise RuntimeError(f"Unexpected GIF geometry or frame count in {path}")
        for i, entry in enumerate(frames):
            gif.seek(i)
            pixels = memoryview(gif.convert("RGBA").tobytes()).cast("I")
            native = b"".join(pixels[y:y+width:scale].tobytes()
                              for y in range(0, len(pixels), width*scale))
            if sha(native) != entry["rgba_sha256"] or gif.info["duration"] != entry["hold_cs"]*10:
                raise RuntimeError(f"Frame {entry['frame']} did not survive GIF encoding")


def encode(name, cart, log, folder, scale, work):
    tmp = work / name
    tmp.mkdir()
    frames = capture(cart, log, name, tmp)
    command = MAGICK.copy()
    for item in frames:
        command.extend(["-delay", str(item["hold_cs"]), tmp / f"{item['frame']}.png"])
    path = folder / (name + ".gif")
    subprocess.run(command + ["-layers", "OptimizeFrame", "-layers", "OptimizeTransparency",
                              "-sample", f"{scale*100}%", "-loop", "0", path], check=True)
    verify(path, frames, scale)
    # Resolve a held frame to the actual start of its identical-pixel run.
    anchor = log["captures"][name]
    contact = [max(f["frame"] for f in frames if f["frame"] <= anchor["frame"] + offset)
               for offset in SHOTS[name][2]]
    subprocess.run(MAGICK + [tmp / f"{n}.png" for n in contact] +
                   ["+append", tmp / "strip.png"], check=True)
    return dict(file=path.name, bytes=path.stat().st_size, sha256=sha(path.read_bytes()),
                depth=log["mine_views"][name]["depth"], scale=anchor["scale"],
                start=frames[0]["frame"], end=anchor["frame"]+SHOTS[name][1],
                pad_until_exclusive=anchor["frame"], anchor_tick=anchor["tick"],
                anchor_png_sha256=anchor["sha256"],
                duration_cs=sum(f["hold_cs"] for f in frames), contact=contact, frames=frames)


def export(pad, folder, rom=ROM, scale=4, clips=None, jobs=1):
    cart = rom.read_bytes()
    raw = pad.read_bytes()
    log = json.loads(raw)
    if not log["passed"] or sha(cart) != log["rom_sha256"] or version("pyboy") != log["pyboy"]:
        raise ValueError("Use a passing deep_test recording from this ROM and PyBoy version")
    names = list(dict.fromkeys(clips or SHOTS))
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        with ProcessPoolExecutor(max_workers=min(jobs, len(names))) as pool:
            pending = {name: pool.submit(encode, name, cart, log, folder, scale, work)
                       for name in names}
            results = {name: job.result() for name, job in pending.items()}
        subprocess.run(MAGICK + [work / name / "strip.png" for name in names] +
                       ["-append", folder / "contact.png"], check=True)
    report = dict(rom_sha256=sha(cart), pad_sha256=sha(raw), pyboy=log["pyboy"],
                  seed=log["seed"], loan=log["loan"], hold_frames=log["hold_frames"],
                  native_size=[160, 144], enlargement=scale, native_fps=4194304/70224,
                  replay="Each clip starts from cold boot. Pad input ends just before the verified "
                         "anchor. Later frames are a neutral continuation. Frame ranges are inclusive.",
                  contact="contact.png", rows=names, clips=results)
    (folder / "contact.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pad", type=Path, help="deep_test.py pad.json")
    parser.add_argument("folder", type=Path, help="GIF and contact output directory")
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--scale", type=int, default=4, choices=[4, 5])
    parser.add_argument("--clip", choices=list(SHOTS), action="append", help="Repeat to select clips")
    parser.add_argument("--jobs", type=int, default=1, choices=[1, 2, 3, 4], help="Parallel cold boots")
    args = parser.parse_args()
    result = export(args.pad, args.folder, args.rom, args.scale, args.clip, args.jobs)
    for clip in result["clips"].values():
        print(clip["file"], f"{clip['duration_cs']/100:.2f}s", clip["bytes"], "bytes",
              "LCD frames", clip["start"], "to", clip["end"])
