"""Reproduce the worker orders on PyBoy and optionally compare its two in-memory exports."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
import io
import json
from pathlib import Path
import sys

from pyboy import PyBoy

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "site/scripts"))
from campaign_release import RELEASE, ROM_SHA256

CHECKS = ROOT / RELEASE / "checks"
ROM = (ROOT / RELEASE / "undertaking.gbc").read_bytes()


def boot(save=None):
    p = PyBoy(io.BytesIO(ROM), ram_file=io.BytesIO(save) if save else None,
              window="null", sound_emulated=False)
    p.set_emulation_speed(0)
    if save:
        p.tick(200, True, False)
        press(p, "a", 96)
        press(p, "a", 180)
    return p


def press(p, button, frames):
    p.button(button, delay=4)
    p.tick(frames, True, False)


def readback(p):
    stream = io.BytesIO()
    p.stop(save=True, ram_file=stream)
    data = stream.getvalue()
    assert len(data) == 8192
    return data


def rgb555(p):
    rgb = p.screen.image.convert("RGB").tobytes()
    return sha256(rgb.translate(bytes(i >> 3 for i in range(256)))).hexdigest()


def next_shift(first):
    p = boot(first)
    screens = {"9": rgb555(p)}
    press(p, "select", 40)
    for _ in range(3):
        press(p, "up", 15)
    for button in ("a", "a", "start"):
        press(p, button, 40)
    press(p, "a", 232)
    second = readback(p)
    p = boot(second)
    screens["10"] = rgb555(p)
    p.stop(save=False)
    assert first[:4096] == second[:4096]
    return second, screens


def compare_slots(fresh, exported, count):
    # write_slot() writes each payload and 13 header bytes. Fresh cores may
    # initialize all other RAM differently, including the still vacant slot.
    assert len(fresh) == len(exported) == 8192
    compared = 0
    for i in range(count):
        start = 4096*i
        meta = start+4080
        length = int.from_bytes(fresh[meta+10:meta+12], "little")
        assert fresh[meta:meta+3] == b"UT\x05" and 0 < length <= 4080
        assert fresh[meta:meta+13] == exported[meta:meta+13]
        assert fresh[start:start+length] == exported[start:start+length]
        compared += length+13
    return dict(written_bytes_matched=compared,
                unwritten_bytes_different=sum(a != b for a,b in zip(fresh, exported)))


def reference(worker):
    if not __debug__:
        raise ValueError("Python assertions must be enabled")
    run = json.loads((CHECKS / "sealed/run.json").read_text())
    journal = json.loads((CHECKS / "offline.json").read_text())["journal"]
    assert run["rom_sha256"] == sha256(ROM).hexdigest() == ROM_SHA256
    assert journal["version"] == 5
    assert journal["turns"] == [9, 10]
    end = run["captures"]["town"]["frame"]
    p = boot()
    for frame, button in run["pad"]:
        if frame >= end:
            break
        if frame > p.frame_count:
            p.tick(frame - p.frame_count, True, False)
        p.button(button, delay=4)
    p.tick(end - p.frame_count, True, False)
    press(p, "start", 40)
    press(p, "a", 230)
    first = readback(p)
    second, screens = next_shift(first)
    result = dict(rom_sha256=run["rom_sha256"], pyboy=version("pyboy"),
                  fresh_saves=[sha256(d).hexdigest() for d in (first, second)],
                  cold_rgb555_sha256=screens)
    if worker:
        incoming = sys.stdin.buffer.read()
        assert len(incoming) == 16384
        a, b = incoming[:8192], incoming[8192:]
        assert sha256(a).hexdigest() == journal["imported_sha256"]
        assert sha256(b).hexdigest() == journal["saved_sha256"]
        result["clean_starts"] = [compare_slots(first, a, 1), compare_slots(second, b, 2)]
        transferred, after = next_shift(a)
        assert transferred == b and screens == after
        result["identical_after_transfer"] = sha256(transferred).hexdigest()
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--worker", action="store_true", help="read both exported saves from stdin")
    print(json.dumps(reference(parser.parse_args().worker), indent=2))
