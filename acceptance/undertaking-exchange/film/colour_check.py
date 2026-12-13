#!/usr/bin/env python3
"""Compare The Salt Line with a fresh, symbol-free run of its two pad recordings.

Supply --rom undertaking.gbc --tape capital.json --movie the-salt-line.mp4.
The film manifest defaults to the adjacent the-salt-line.json. Use --manifest
if stored separately. A colour-check.json report goes beside the manifest.
"""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from subprocess import PIPE, Popen

import numpy as np
from pyboy import PyBoy


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def replay(rom, tape, film):
    """Run every LCD refresh, handing only the cartridge battery to boot two."""
    sources, battery = {}, None
    for boot, log in zip(tape["boots"], film["replays"], strict=True):
        name = boot["name"]
        check(log["boot"] == name and log["frames"] == boot["frames"], name)
        pad = defaultdict(list)
        for frame, button, *length in boot["pad"]:
            pad[frame].append((button, length[0] if length else boot["hold_frames"]))
        expected = {int(n):h for n,h in log["rgb24_sha256"].items()}
        player = PyBoy(BytesIO(rom), window="null", sound_emulated=False,
                       ram_file=BytesIO(battery) if battery else None)
        player.set_emulation_speed(0)
        save = BytesIO()
        try:
            for frame in range(1, boot["frames"]+1):
                player.tick(1, True, False)
                if frame in expected:
                    rgb = player.screen.image.convert("RGB").tobytes()
                    check(sha256(rgb).hexdigest() == expected[frame], f"Changed LCD at {name} {frame}")
                    sources[name, frame] = np.frombuffer(rgb, dtype=np.uint8)
                for button, duration in pad.get(frame, ()):
                    player.button(button, delay=duration)
        finally:
            player.stop(save=True, ram_file=save)
        battery = save.getvalue()
        check(len(battery) == 8192 and sha256(battery).hexdigest() == boot["save_sha256"]
              == log["save_sha256"], f"Changed battery after {name}")
    return sources


def compare(movie, film, sources):
    # Expand the 4:2:0 chroma to RGB before picking pixel centres. Reducing
    # the YUV planes first can pick the colour of a neighbouring LCD pixel.
    filters = ("crop=960:864:60:104,scale=flags=bilinear:in_color_matrix=bt709,"
               "format=rgb24,scale=160:144:flags=neighbor,format=rgb24")
    cmd = ["ffmpeg","-v","error","-threads","1","-filter_threads","1","-i",str(movie),
           "-vf",filters,"-fps_mode","passthrough","-f","rawvideo","pipe:1"]
    errors, detail, seen, peak = [], [], set(), 0
    with Popen(cmd, stdout=PIPE) as decoder:
        for i, shot in enumerate(film["shots"]):
            check(len(errors) == shot["cue"], f"Bad edit point at shot {i}")
            for frame in shot["lcd"]:
                reference = sources[shot["boot"], frame]
                decoded = np.frombuffer(decoder.stdout.read(160*144*3), dtype=np.uint8)
                check(decoded.size == reference.size, f"Short frame at {len(errors)}")
                delta = np.abs(np.subtract(reference, decoded, dtype=np.int16))
                peak = max(peak, int(delta.max()))
                errors.append(float(delta.mean()))
                seen.add((shot["boot"], frame))
            local = errors[shot["cue"]:]
            detail.append(dict(shot=i, chapter=shot["title"], anchor=shot["anchor"],
                               frames=len(local), mae=round(sum(local)/len(local),4),
                               max_frame_mae=round(max(local),4)))
        check(not decoder.stdout.read(1), "Trailing video frames")
        check(decoder.wait() == 0, "FFmpeg could not decode the film")
    check(seen == set(sources), "Source frame list differs from the edit")
    return dict(analysis="Absolute RGB error at the centre of each 6x LCD pixel versus a new cold replay.",
                frames=len(errors), distinct=len({sha256(rgb).digest() for rgb in sources.values()}),
                mae=round(sum(errors)/len(errors),4), max_frame_mae=round(max(errors),4),
                peak_error=peak, shots=detail)


def main(args):
    manifest = args.manifest or args.movie.with_suffix(".json")
    raw = manifest.read_bytes()
    film = json.loads(raw)
    rom, recording = args.rom.read_bytes(), args.tape.read_bytes()
    tape = json.loads(recording)
    check(sha256(rom).hexdigest() == film["rom_sha256"] == tape["rom_sha256"],
          "Wrong cartridge")
    check(sha256(recording).hexdigest() == film["tape_sha256"], "Wrong controller recording")
    check(sha256(args.movie.read_bytes()).hexdigest() == film["mp4_sha256"], "Wrong movie")
    sources = replay(rom, tape, film)
    report = compare(args.movie, film, sources)
    report.update(rom_sha256=film["rom_sha256"], mp4_sha256=film["mp4_sha256"],
                  tape_sha256=film["tape_sha256"], manifest_sha256=sha256(raw).hexdigest())
    manifest.with_name("colour-check.json").write_text(json.dumps(report, indent=2)+"\n")
    print(f"{report['frames']} frames verified. Mean absolute RGB error {report['mae']} of 255.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for option in ("rom", "tape", "movie", "manifest"):
        parser.add_argument("--"+option, type=Path, required=option!="manifest")
    main(parser.parse_args())
