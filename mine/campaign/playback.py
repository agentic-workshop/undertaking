#!/usr/bin/env python3
"""Verify a recorded journey from its pad presses and saved LCDs alone.

No symbol file, game modules, state writes or checkpoints are needed.
"""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from PIL import Image
from pyboy import PyBoy


def replay(rom: Path, folder: Path):
    cartridge = rom.read_bytes()
    tape = folder / "pad.json"
    if not tape.exists():
        tape = folder / "run.json"
    meta = json.loads(tape.read_text())
    assert sha256(cartridge).hexdigest() == meta["rom_sha256"]
    actions = dict(meta["pad"])
    photos = {v["frame"]: k for k, v in meta["captures"].items()}
    assert len(photos) == len(meta["captures"]) and len(actions) == len(meta["pad"])
    p = PyBoy(BytesIO(cartridge), window="null", sound_emulated=False)
    p.set_emulation_speed(0)
    try:
        for frame in sorted(actions.keys() | photos.keys() | {meta["frames"]}):
            if frame > p.frame_count:
                p.tick(frame - p.frame_count, True, False)
            if frame in photos:
                name = photos[frame]
                data = (folder / (name + ".png")).read_bytes()
                assert sha256(data).hexdigest() == meta["captures"][name]["sha256"], name
                expected = Image.open(BytesIO(data)).convert("RGBA")
                assert expected.size == (160, 144)
                assert expected.tobytes() == p.screen.image.convert("RGBA").tobytes(), (name, frame)
            if frame in actions:
                p.button(actions[frame], delay=meta["hold_frames"])
        assert p.frame_count == meta["frames"]
    finally:
        p.stop(save=False)
    return dict(rom_sha256=meta["rom_sha256"], pad_sha256=sha256(tape.read_bytes()).hexdigest(),
                frames=meta["frames"], inputs=len(actions), identical_lcds=len(photos))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Run without -O to enable pixel assertions")
    print(json.dumps(replay(args.rom, args.folder), indent=2))
