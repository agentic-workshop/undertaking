#!/usr/bin/env python3
"""Verify both cold boots and the fresh journey with the ROM and literal pad tape."""
import argparse
import gzip
import io
import json
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from PIL import Image
from pyboy import PyBoy

ROOT = Path(__file__).resolve().parents[4]
ROM = ROOT / "mine/build/campaign-trial/undertaking.gbc"


def digest(data):
    return sha256(data).hexdigest()


def verify(folder, rom):
    proof = json.loads((folder / "proof.json").read_text())
    tape = json.loads(gzip.decompress((folder / "pad.json.gz").read_bytes()))
    program = rom.read_bytes()
    assert digest(program) == proof["rom_sha256"]
    assert program[0x143] == 0xC0 and program[0x149] == 2
    journal = (folder / proof["journal"]["file"]).read_bytes()
    assert len(journal) == proof["journal"]["bytes"] == 8192
    assert digest(journal) == proof["journal"]["sha256"]
    for route in ("prepare", "wait", "work"):
        trace = proof["replays"][route]
        initial_ram = None if route == "prepare" else io.BytesIO(journal)
        emulator = PyBoy(io.BytesIO(program), ram_file=initial_ram,
                         window="null", sound_emulated=False)
        emulator.set_emulation_speed(0)
        inputs, photos = defaultdict(list), defaultdict(list)
        for frame, button in tape[route]:
            inputs[frame].append(button)
        for name, record in trace["captures"].items():
            photos[record["frame"]].append((name, record["sha256"]))
        final_ram = io.BytesIO()
        try:
            for frame in sorted(inputs.keys() | photos.keys() | {trace["frames"]}):
                if emulator.frame_count < frame:
                    emulator.tick(frame - emulator.frame_count, True, False)
                for name, expected in photos[frame]:
                    png = (folder / f"{name}.png").read_bytes()
                    assert digest(png) == expected, name
                    with Image.open(io.BytesIO(png)) as image:
                        assert emulator.screen.image.convert("RGBA").tobytes() == image.convert("RGBA").tobytes(), name
                for button in inputs[frame]:
                    emulator.button(button, delay=trace["hold_frames"])
        finally:
            emulator.stop(save=True, ram_file=final_ram)
        assert final_ram.getvalue() == journal, route
        print(proof["deed"], route, len(tape[route]), "pad presses,", len(trace["captures"]),
              "LCDs, and exact 8,192-byte journal")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    args = parser.parse_args()
    verify(args.evidence, args.rom)
