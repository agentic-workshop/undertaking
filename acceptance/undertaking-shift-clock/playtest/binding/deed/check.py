#!/usr/bin/env python3
"""Reproduce the Clock Edition deed battery comparison and explain the differing bytes."""

from argparse import ArgumentParser
from base64 import b64decode
from importlib.metadata import version
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image
from pyboy import PyBoy

ACCEPTANCE = Path(__file__).resolve().parents[4]
REPLAY = ACCEPTANCE / "undertaking-first-shift/playtest/replay.cjs"
sys.path.insert(0, str(ACCEPTANCE / "undertaking-hours/journeys"))
from archive import digest, journal_records, parse_trace, require

ROM_SHA256 = "546c5bca21190c0caa6509afb5088961b81561e07c2d38f17e5b96d7f7b762f5"
PLAYER_SHA256 = "b8b90dd81fa16598d2137d44053caa648e9028dc983cda0fc6331653b2c9588b"
RGB555 = bytes(value >> 3 for value in range(256))
SLOT_END = 0x1000
HEADER_START = 0x0FF0
HEADER_END = 0x0FFD
BATTERY_END = 0x2000


def pyboy_save(rom, frames, pad, hold):
    game = PyBoy(BytesIO(rom), window="null", sound_emulated=False)
    save = BytesIO()
    try:
        game.set_emulation_speed(0)
        for at, key in pad:
            if at > game.frame_count:
                game.tick(at - game.frame_count, True, False)
            game.button(key, delay=hold)
        if frames > game.frame_count:
            game.tick(frames - game.frame_count, True, False)
    finally:
        game.stop(save=True, ram_file=save)
    return save.getvalue()


def binjgb_saves(player, trace, expected, scratch):
    # The binder replays the linked player before applying its storage-key rewrite.
    html = player.read_bytes().replace(
        f"'undertaking.hours.clock.{ROM_SHA256}.'+version".encode(),
        b"'undertaking.hours.journal.'+version",
    )
    require(digest(html) == PLAYER_SHA256, "Unexpected linked player")
    cold = dict(name="deed-cold", parent=None, frames=0, pad=[], eyes={}, handoverOnly={}, expected={})
    route = dict(name="deed", parent=None, frames=trace["frames"], pad=trace["pad"],
                 eyes={label: {0: shot["frame"]} for label, shot in trace["captures"].items()},
                 handoverOnly={}, expected=expected)
    plan = dict(rom=ROM_SHA256, html=PLAYER_SHA256, routes=[cold, route], books={})
    with TemporaryDirectory(dir=scratch) as work:
        html_path = Path(work) / "Undertaking.html"
        html_path.write_bytes(html)
        plan_path = Path(work) / "plan.json"
        plan_path.write_text(json.dumps(plan), encoding="utf-8")
        output = subprocess.check_output(["node", REPLAY, html_path, plan_path], text=True)
    results = {}
    for line in output.splitlines():
        if line.startswith("BINJGB_RESULT "):
            result = json.loads(line.removeprefix("BINJGB_RESULT "))
            results[result["route"]] = result
    require(results.keys() == {"deed-cold", "deed"}, "Missing deed replay results")
    observed = results["deed"]["comparisons"]
    require(all(observed[str(shot["frame"])] == expected[label]
                for label, shot in trace["captures"].items()), "Deed LCD mismatch")
    return (b64decode(results["deed-cold"]["finalRam"], validate=True),
            b64decode(results["deed"]["finalRam"], validate=True),
            b64decode(results["deed"]["saved"], validate=True))


def check(rom, player, deed, scratch):
    trace = parse_trace((deed / "trace.json").read_bytes(), "deed")
    native = (deed / "book.sav").read_bytes()
    rom = rom.read_bytes()
    require(digest(rom) == trace["rom_sha256"] == ROM_SHA256, "Expected Clock Edition Candidate H")
    require(trace["parent"] is None and trace["source_sha256"] is None, "Expected the cold root route")
    require(trace["hold_frames"] == 4 and all(len(event) == 2 for event in trace["pad"]),
            "Unexpected deed controller cadence")
    require(version("pyboy") == trace["pyboy"] == "2.9.0", "Use PyBoy 2.9.0")
    require(digest(native) == trace["battery_sha256"], "Native battery differs from deed trace")
    signed = journal_records(native, "deed")
    require(signed == trace["journal_records"] and len(signed) == 1 and signed[0]["number"] == 0,
            "Expected one valid v7 record in the first slot")
    expected = {}
    for label, shot in trace["captures"].items():
        png = (deed / f"{label}.png").read_bytes()
        require(digest(png) == shot["sha256"], f"Capture hash mismatch at {label}")
        with Image.open(BytesIO(png)) as image:
            require(image.size == (160, 144), f"Invalid capture size at {label}")
            expected[label] = digest(image.convert("RGB").tobytes().translate(RGB555))

    pyboy_cold = pyboy_save(rom, 0, [], 4)
    pyboy_final = pyboy_save(rom, trace["frames"], trace["pad"], trace["hold_frames"])
    require(pyboy_cold == bytes(BATTERY_END) and pyboy_final == native, "PyBoy SRAM changed")
    binjgb_cold, binjgb_final, binjgb_export = binjgb_saves(player, trace, expected, scratch)
    require(len(binjgb_cold) == BATTERY_END and binjgb_export == binjgb_final, "Binjgb export changed")
    require(journal_records(binjgb_final, "deed") == signed, "Binjgb v7 record differs")
    size = signed[0]["size"]
    require(size == 2016 and binjgb_final[:size] == native[:size] and
            binjgb_final[HEADER_START:HEADER_END] == native[HEADER_START:HEADER_END],
            "Signed payload or header bytes differ")
    regions = [
        ("first slot payload padding", size, HEADER_START),
        ("first slot header padding", HEADER_END, SLOT_END),
        ("inactive second slot", SLOT_END, BATTERY_END),
    ]
    differences = []
    for name, start, end in regions:
        require(native[start:end] == pyboy_cold[start:end] and
                binjgb_final[start:end] == binjgb_cold[start:end], f"Game wrote into {name}")
        count = sum(a != b for a, b in zip(native[start:end], binjgb_final[start:end]))
        differences.append(dict(region=name, start=hex(start), end_exclusive=hex(end), differing_bytes=count))
    total = sum(row["differing_bytes"] for row in differences)
    require(total == 6137 and len(expected) == 12, "Candidate H deed evidence changed")
    return dict(
        verdict="pass", rom_sha256=ROM_SHA256, route="deed",
        frames=trace["frames"], matched_lcd_captures=len(expected), linked_player_sha256=PLAYER_SHA256,
        pyboy_cold_sha256=digest(pyboy_cold), native_replay_sha256=digest(pyboy_final),
        binjgb_cold_sha256=digest(binjgb_cold), binjgb_final_sha256=digest(binjgb_final),
        binjgb_export_sha256=digest(binjgb_export), signed_v7_record=signed[0],
        differing_bytes=total, difference_regions=differences, retain_cold_values=True,
    )


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("player", type=Path, help="Linked or delivered Undertaking.html")
    parser.add_argument("deed", type=Path, help="Native records/deed directory")
    parser.add_argument("--scratch", type=Path)
    args = parser.parse_args()
    print(json.dumps(check(args.rom, args.player, args.deed, args.scratch), indent=2))


if __name__ == "__main__":
    main()
