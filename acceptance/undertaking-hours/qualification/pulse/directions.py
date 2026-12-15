"""Replay the 1x gallery, checking held cardinal and diagonal directions."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import io
import json
from pathlib import Path
import re

from pyboy import PyBoy

from check import locate_pan

CASES = {
    "held_down_then_right": ([(0, "down", 9), (3, "right", 6)], 22, (11, 5)),
    "down_repress_with_right_held": (
        [(0, "down", 6), (3, "right", 9), (7, "down", 4)], 25, (11, 6)),
    "both_together": ([(0, "right", 4), (0, "down", 4)], 20, (11, 5)),
    "both_held": ([(0, "right", 38), (0, "down", 38)], 55, None),
}


def symbols(rom):
    return {label: int(address, 16) for label, address in
            re.findall(r"^DEF (\S+) 0x([0-9A-Fa-f]+)$", rom.with_suffix(".noi").read_text(), re.M)}


def collect(rom, trace, book, listing, phases):
    image = rom.read_bytes()
    symbols_ = symbols(rom)
    p = PyBoy(io.BytesIO(image), window="null", sound_emulated=False,
              ram_file=io.BytesIO(book.read_bytes()), log_level="ERROR", symbols=None)
    p.set_emulation_speed(0)
    addresses = {name: int(address, 16) for address, name in
                 re.findall(r"^\s+([0-9A-F]{8})\s+\d+ (_\w+)::?$", listing.read_text(), re.M)}
    hal_base = symbols_["_hal_pad"] - addresses["_hal_pad"]
    ui = symbols_["_ui"]

    timing = defaultdict(Counter)
    def probe(context):
        name, arm_addr = context
        armed = arm_addr is not None and p.memory[arm_addr] < 16
        timing[name, armed][p.memory[0xff44]] += 1
    arm = None
    if "_sample_overview_release" in addresses:
        release_handler = hal_base + addresses["_sample_overview_release"]
        assert image[release_handler] == 0xfa  # LD A, (overview_held)
        arm = int.from_bytes(image[release_handler + 1:release_handler + 3], "little")
    for name in ("_latch_view_registers", "_present_sky", "_sample_overview_release"):
        if name in addresses:
            p.hook_register(0, hal_base + addresses[name], probe, (name, arm))

    index, origin = locate_pan(trace)
    fixture_frame = origin - 2
    events = defaultdict(list)
    for frame, key, *hold in trace["pad"][:index]:
        events[frame].append((key, True))
        events[frame + (hold[0] if hold else trace["hold_frames"])].append((key, False))
    for frame in range(fixture_frame):
        for key, on in events[frame]:
            (p.button_press if on else p.button_release)(key)
        p.tick(1, render=False, sound=False)
    assert tuple(p.memory[ui:ui + 2]) == (10, 4)
    assert tuple(p.memory[ui + 4:ui + 6]) == (1, 0)
    fixture = io.BytesIO()
    p.save_state(fixture)
    timing.clear()
    trials = []
    for name, (events, duration, expected) in CASES.items():
        for phase in range(phases):
            fixture.seek(0)
            p.load_state(fixture)
            if phase:
                p.tick(phase, render=False, sound=False)
            changes = []
            old = tuple(p.memory[ui:ui + 2])
            for frame in range(duration):
                for start, key, hold in events:
                    if frame == start:
                        p.button_press(key)
                    elif frame == start + hold:
                        p.button_release(key)
                p.tick(1, render=False, sound=False)
                current = tuple(p.memory[ui:ui + 2])
                if current != old:
                    changes.append([frame + 1, list(current)])
                    old = current
            trial = dict(case=name, phase=phase, final=list(old), moves=changes)
            if expected is not None:
                trial["pass"] = old == expected
            else:
                trial["pass"] = (len(changes) >= 4 and
                                 changes[1][0] - changes[0][0] >= 14 and
                                 all(after[0] - before[0] >= 5 for before, after in zip(changes[1:], changes[2:])) and
                                 all(coords[0] - 10 == coords[1] - 4 for _, coords in changes))
            trials.append(trial)
    p.stop(save=False)
    return dict(rom_sha256=sha256(image).hexdigest(), result=trials,
                counts={case: sum(t["pass"] for t in trials if t["case"] == case) for case in CASES},
                timing=[dict(probe=name, armed=armed, line_counts=counts)
                        for (name, armed), counts in timing.items()])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--trace", type=Path, required=True)
    parser.add_argument("--book", type=Path, required=True)
    parser.add_argument("--listing", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--phases", type=int, default=38)
    args = parser.parse_args()
    if args.phases < 1:
        parser.error("--phases must be positive")
    trace = json.loads(args.trace.read_text())
    if trace.get("source_sha256") != sha256(args.book.read_bytes()).hexdigest():
        parser.error("--book is not the parent battery recorded in the gallery trace")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    report = collect(args.rom, trace, args.book, args.listing, args.phases)
    args.out.write_text(json.dumps(report, indent=2) + "\n")
    print(report["counts"])
    print(report["timing"])
    raise SystemExit(not all(t["pass"] for t in report["result"]))
