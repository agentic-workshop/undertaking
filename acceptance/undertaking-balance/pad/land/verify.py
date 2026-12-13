#!/usr/bin/env python3
"""Replay the literal four-frame pad holds and verify the LCDs and journal."""
import argparse
import csv
import gzip
import io
import json
from hashlib import sha256
from pathlib import Path

from PIL import Image
from pyboy import PyBoy

ROOT = Path(__file__).resolve().parents[4]
ROM = ROOT / "acceptance/undertaking-survey/release/ce9aaf07/undertaking.gbc"
SAVE = ROOT / "acceptance/undertaking-balance/pad/visits/shift-11.sav"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify(folder):
    metadata = json.loads((folder / "proof.json").read_text())
    assert metadata["rom_sha256"] == digest(ROM)
    assert metadata["initial_save_sha256"] == digest(SAVE)
    assert metadata["late_save_sha256"] == digest(folder / "pre-election.sav")
    actions = {}
    with gzip.open(folder / "pad.tsv.gz", "rt") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            actions.setdefault(int(row["frame"]), []).append(row["button"])
    with (folder / "ledger.csv").open(newline="") as stream:
        ledger = list(csv.DictReader(stream))
    for row in ledger:
        assert int(row["receipts"])-int(row["outlay"])==int(row["cash"])
    charges = [int(row["action_cost"]) for row in ledger if row["action"]=="REPAIR"]
    assert all(charges)
    did_visit = any(row["action"]=="WARD" for row in ledger)
    assert (len(charges),sum(charges)) == ((43,557) if did_visit else (21,263))
    assert int(ledger[-1]["inputs"]) == sum(map(len, actions.values()))
    assert int(ledger[-1]["frame"]) == metadata["frames"]
    assert int(ledger[-1]["deeds"]) == (126 if did_visit else 64)
    print(f"{len(charges)} paid repairs cost ${sum(charges)} across the route.")
    photos = {v["frame"]: name for name, v in metadata["captures"].items()}
    assert len(photos) == len(metadata["captures"])
    battery = io.BytesIO()
    p = PyBoy(io.BytesIO(ROM.read_bytes()), ram_file=io.BytesIO(SAVE.read_bytes()),
              window="null", sound_emulated=False)
    p.set_emulation_speed(0)
    try:
        for frame in sorted(actions.keys() | photos.keys() | {metadata["frames"]}):
            if p.frame_count < frame:
                p.tick(frame - p.frame_count, True, False)
            if frame in photos:
                name = photos[frame]
                capture = folder / f"{name}.png"
                assert digest(capture) == metadata["captures"][name]["sha256"]
                assert p.screen.image.convert("RGBA").tobytes() == Image.open(capture).convert("RGBA").tobytes(), name
            for button in actions.get(frame, ()):
                p.button(button, delay=metadata["hold_frames"])
    finally:
        p.stop(save=True, ram_file=battery)
    assert battery.getvalue() == (folder / "pre-election.sav").read_bytes()
    print(f"{sum(map(len, actions.values()))} pad presses reproduced {len(photos)} LCDs and the exact late journal.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    verify(parser.parse_args().evidence)
