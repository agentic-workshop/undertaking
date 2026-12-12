"""Replay the paired first shift from power-on at the exact recorded LCD cadence."""
from collections import defaultdict
from hashlib import sha256
from importlib.metadata import version
import io
import json
from pathlib import Path

from PIL import Image
from pyboy import PyBoy

RELEASE = Path(__file__).resolve().parents[1] / "release/49da9ceb"
PAIRS = RELEASE / "checks/compare"
ROM = (RELEASE / "undertaking.gbc").read_bytes()


def replay(which):
    folder = PAIRS / which
    trace = json.loads((folder / "trace.json").read_text())
    assert sha256(ROM).hexdigest() == trace["rom_sha256"]
    proof = trace["proof"]
    taps = defaultdict(list)
    for frame, key in proof["pad"]:
        taps[frame].append(key)
    stills = {s["frame"]: name for name, s in proof["captures"].items()}
    start, last = 200, proof["frames"]
    assert last == 3600 and min(taps) > start
    actual = sha256()
    emu = PyBoy(io.BytesIO(ROM), window="null", sound_emulated=False)
    emu.set_emulation_speed(0)
    try:
        emu.tick(start, True, False)
        for previous in range(start, last):
            for key in taps.get(previous, []):
                emu.button(key, delay=proof["hold_frames"])
            emu.tick(1, True, False)
            screen = emu.screen.image.tobytes()
            actual.update(screen)
            if emu.frame_count in stills:
                name = stills[emu.frame_count]
                assert trace["moments"][name] == emu.frame_count-start
                png = (folder / (name + ".png")).read_bytes()
                assert sha256(png).hexdigest() == proof["captures"][name]["sha256"]
                assert screen == Image.open(io.BytesIO(png)).convert("RGBA").tobytes(), name
    finally:
        emu.stop(save=False)
    return dict(frames=last-start, stills=len(stills), rgba_sha256=actual.hexdigest(),
                trace_sha256=sha256((folder / "trace.json").read_bytes()).hexdigest())


if __name__ == "__main__":
    if not __debug__:
        raise ValueError("Python assertions must be enabled")
    reference = json.loads((PAIRS / "replay.json").read_text())
    assert reference["pyboy"] == version("pyboy")
    assert reference["video_sha256"] == sha256((RELEASE / "first-shift.mp4").read_bytes()).hexdigest()
    for route in ("stay", "ride"):
        result = replay(route)
        assert reference[route] == result, result
        print("PASS", route, result["frames"], "frames,", result["stills"], "stills")
