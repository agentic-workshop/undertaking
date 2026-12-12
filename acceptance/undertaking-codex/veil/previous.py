"""Prepare a signed pre-Codex journal using the preserved hand-held release."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from disclosure import awakened


def previous(folder):
    rom = Path(__file__).resolve().parents[2] / "undertaking-campaign/editions/d000a433/undertaking.gbc"
    digest = sha256(rom.read_bytes()).hexdigest()
    assert digest == "d000a433e855309543f4794b0932a8418dd8e552b3f644b780d98fab88e34423"
    ram, turn = awakened(folder, rom=rom)
    return dict(rom_sha256=digest, symbols_sha256=sha256(rom.with_suffix(".noi").read_bytes()).hexdigest(),
                turn=turn, journal_sha256=sha256(ram).hexdigest(), bytes=len(ram),
                trace_sha256=sha256((folder / "journey.json").read_bytes()).hexdigest())


if __name__ == "__main__":
    print(json.dumps(previous(Path(sys.argv[1])), indent=2))
