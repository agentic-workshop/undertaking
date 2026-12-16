#!/usr/bin/env python3
"""Trace completed Hours pit Window and palette writes during camera replay."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import re
import sys


LABEL = re.compile(r"^\s*([0-9A-F]{8})\s+\d+\s+(_\w+):{1,2}\s*$")
OPCODE = re.compile(r"^\s*([0-9A-F]{8})\s+.*?\[\s*\d+\]\s+\d+\s+(.+)$")
STORE = re.compile(r"^ldh\s+\(_(WX|WY|BCPD|LYC)_REG")
FOOTER_EDGE = 127


def register_writes(listing, symbols, rom):
    """Locate the store and following instruction for each linked raster write."""
    labels, instructions = {}, []
    for line in listing.read_text().splitlines():
        label = LABEL.match(line)
        if label:
            labels[label[2]] = int(label[1], 16)
        opcode = OPCODE.match(line)
        if opcode:
            instructions.append((int(opcode[1], 16), opcode[2]))

    origin = symbols["_hal_boot"] - labels["_hal_boot"]
    handler = labels.get("_write_raster_edge", labels["_raster_sky"])
    end = labels["_present_sky"]
    palette_writer = labels["_write_sky_color"]
    scheduler = labels["_schedule_raster"]
    writes = []
    for (address, instruction), (next_address, _) in zip(instructions, instructions[1:]):
        store = STORE.match(instruction)
        if not store:
            continue
        register = store[1]
        if register == "LYC":
            if not scheduler <= address < palette_writer:
                continue
        elif not (handler <= address < end or register == "BCPD" and palette_writer <= address < handler):
            continue
        start, finish = origin + address, origin + next_address
        offset = {"WX": 0x4b, "WY": 0x4a, "BCPD": 0x69, "LYC": 0x45}[register]
        assert finish == start + 2 and rom[start:finish] == bytes((0xe0, offset)), (register, hex(start))
        writes.append((register, start, finish))
    assert {register for register, _, _ in writes} == {"WX", "WY", "BCPD", "LYC"}, writes
    return writes


def observe(camera_module, route, output, listing):
    camera = camera_module.Camera(output / route)
    samples = Counter()
    examples = []
    example_count = Counter()
    footer_arms, footer_wx, footer_wy = set(), set(), set()
    late_arms = []
    pending = {}
    rom = camera_module.ROM.read_bytes()
    writes = register_writes(listing, camera.s, rom)
    starts = {start: (register, finish) for register, start, finish in writes}
    addresses = {address for _, start, finish in writes for address in (start, finish)}

    def record(register, value):
        ly, lyc = camera.m[0xff44:0xff46]
        mode = camera.m[0xff41] & 3
        if register == "LYC":
            if value < 144 and value <= ly < 144:
                late_arms.append(dict(frame=camera.frame, ly=ly, lyc=value, mode=mode))
            if value == FOOTER_EDGE:
                footer_arms.add(camera.frame)
            return
        if register == "BCPD" and mode == 1:
            return  # Initial colour written by present_sky during VBlank.
        if ly == lyc == FOOTER_EDGE and mode == 0:
            if register == "WX" and value == 7:
                footer_wx.add(camera.frame)
            elif register == "WY" and value == FOOTER_EDGE + 1:
                footer_wy.add(camera.frame)
        samples[register, ly - lyc, mode, value] += 1
        if example_count[register] < 8 and (ly != lyc or mode != 0):
            example_count[register] += 1
            examples.append(dict(frame=camera.frame, register=register, ly=ly, lyc=lyc,
                                 mode=mode, value=value))

    def trace(address):
        if address in pending:
            record(*pending.pop(address))
        if camera.watch and address in starts:
            register, finish = starts[address]
            value = camera.p.register_file.A if register != "BCPD" else None
            pending[finish] = (register, value)

    failure = None
    try:
        for address in sorted(addresses):
            camera.p.hook_register(0, address, trace, address)
        camera.play(route)
    except AssertionError as error:
        failure = str(error) or "Assertion failed without a message"
    finally:
        camera.stop()
    return dict(camera_passed=failure is None, assertion=failure,
                last_edge=dict(armed_frames=len(footer_arms),
                               serviced_frames=len(footer_arms & footer_wx & footer_wy),
                               missed_frames=sorted(footer_arms - (footer_wx & footer_wy))),
                late_arms=late_arms,
                writes=[dict(register=register, lines_after_lyc=delta, mode=mode, value=value, count=count)
                        for (register, delta, mode, value), count in sorted(samples.items())],
                examples=examples)


def main():
    if not __debug__:
        raise RuntimeError("Raster replay requires Python assertions")
    root = Path(__file__).resolve().parents[4]
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--mine", type=Path, default=root / "mine")
    parser.add_argument("--route", choices=["1x", "3x", "mixed"], action="append")
    parser.add_argument("--check", action="store_true",
                        help="Require passing replay, serviced footer edges and exact HBlank for every raster write")
    args = parser.parse_args()

    mine = args.mine.resolve()
    os.environ["UNDERTAKING_HOURS"] = "1"
    sys.path[:0] = [str(mine / "campaign"), str(mine / "tools/replay")]
    import camera_test

    listing = camera_test.BUILD / "obj" / "hal.lst"
    report = dict(
        rom_sha256=sha256(camera_test.ROM.read_bytes()).hexdigest(),
        listing_sha256=sha256(listing.read_bytes()).hexdigest(),
        camera_replay_sha256=sha256(Path(camera_test.__file__).read_bytes()).hexdigest(),
        pyboy=version("pyboy"),
        routes={},
    )
    clean = True
    for route in args.route or ("1x", "3x", "mixed"):
        result = observe(camera_test, route, args.output, listing)
        report["routes"][route] = result
        clean &= bool(result["camera_passed"] and result["last_edge"]["armed_frames"]
                      and not result["last_edge"]["missed_frames"] and not result["late_arms"])
        for write in result["writes"]:
            clean &= write["mode"] == 0 and write["lines_after_lyc"] == 0
    report["passed"] = clean
    path = args.output / "raster.json"
    path.write_text(json.dumps(report, indent=2) + "\n")
    print(path)
    return int(args.check and not clean)


if __name__ == "__main__":
    sys.exit(main())
