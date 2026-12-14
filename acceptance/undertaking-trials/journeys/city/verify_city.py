#!/usr/bin/env python3
"""Replay literal four-frame pad holds against the trial ROM and verify the evidence."""
import argparse
import csv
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
SAVE = ROOT / "acceptance/undertaking-balance/pad/visits/shift-11.sav"


def digest(data):
    return sha256(data).hexdigest()


def verify(folder, rom):
    proof = json.loads((folder / "proof.json").read_text())
    initial_battery = SAVE.read_bytes()
    data = rom.read_bytes()
    assert proof["rom_sha256"] == digest(data)
    assert proof["initial_save_sha256"] == digest(initial_battery)
    assert data[0x143] == 0xC0 and data[0x149] == 2
    inputs, photos, visits = defaultdict(list), defaultdict(list), defaultdict(list)
    with gzip.open(folder / "pad.tsv.gz", "rt") as tabs:
        for row in csv.DictReader(tabs, delimiter="\t"):
            inputs[int(row["frame"])].append(row["button"])
    for name, photo in proof["captures"].items():
        photos[photo["frame"]].append((name, photo["sha256"]))
    for name, visit in proof.get("saved_visits", {}).items():
        visits[visit["frame"]].append((name, visit["sha256"]))
    battery = io.BytesIO()
    game = PyBoy(io.BytesIO(data), ram_file=io.BytesIO(initial_battery),
                 window="null", sound_emulated=False)
    game.set_emulation_speed(0)
    try:
        for frame in sorted(inputs.keys() | photos.keys() | visits.keys() | {proof["frames"]}):
            if game.frame_count < frame:
                game.tick(frame - game.frame_count, True, False)
            for name, expected in photos.get(frame, ()):
                path = folder / f"{name}.png"
                assert digest(path.read_bytes()) == expected, name
                with Image.open(path) as image:
                    assert game.screen.image.convert("RGBA").tobytes() == image.convert("RGBA").tobytes(), name
            for name, expected in visits.get(frame, ()):
                written = bytes(game.memory[0, 0xA000:0xBFFF]) + bytes([game.memory[0, 0xBFFF]])
                assert written == (folder / f"{name}.sav").read_bytes() and digest(written) == expected, name
            for button in inputs.get(frame, ()):
                game.button(button, delay=proof["hold_frames"])
    finally:
        game.stop(save=True, ram_file=battery)
    final = battery.getvalue()
    assert final == (folder / "visits.sav").read_bytes() and digest(final) == proof["visits_sha256"]
    print(folder, sum(map(len, inputs.values())), "presses reproduced",
          len(proof["captures"]), "LCDs,", len(proof.get("saved_visits", {})),
          "saved visits and the final battery")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    args = parser.parse_args()
    verify(args.evidence, args.rom)
