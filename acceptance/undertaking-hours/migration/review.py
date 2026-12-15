#!/usr/bin/env python3
"""Join a completed offline-player run to native checks on its exact cartridge."""

from argparse import ArgumentParser
from base64 import b64decode
from binascii import crc_hqx
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from subprocess import PIPE, run
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
JOURNAL = HERE.parent / "journal"
ROM = ROOT / "mine/build/campaign-hours/undertaking.gbc"
SLOT = 4096
HEADER = SLOT - 16


def digest(data):
    return sha256(data).hexdigest()


def verify_rom(rom, volatile, html, report):
    binary = rom.read_bytes()
    bookmark = volatile.read_bytes()
    page = html.read_bytes()
    assert digest(binary) == report["rom_sha256"], "Browser report belongs to a different ROM"
    assert digest(page) == report["html_sha256"], "Browser report belongs to a different HTML file"
    assert len(binary) == len(bookmark) == report["bytes"] == 2 * 1024 * 1024
    assert binary[0x147:0x14A] == b"\x1b\x06\x02"
    assert bookmark[0x147:0x14A] == b"\x19\x06\x00"
    assert all(binary[i] == bookmark[i] for i in range(len(binary))
               if i not in (0x147, 0x149, 0x14D, 0x14E, 0x14F))
    embedded = re.search(rb"const rom=decode\('([A-Za-z0-9+/=]+)'\)", page)
    assert embedded and b64decode(embedded[1], validate=True) == binary
    return dict(battery_sha256=digest(binary), volatile_sha256=digest(bookmark),
                html_sha256=digest(page))


def check_lcd(browser, out, scenes):
    assert scenes
    for name, data in scenes.items():
        assert data["frame_offset"] in (-1, 0, 1)
        assert digest(browser.lcd((out / f"{name}.png").read_bytes())) == data["rgb555_sha256"], name


def check_legacy(browser, rom, work, report, captures):
    assert sorted(report["imports"]) == ["4", "5", "6"]
    audits = []
    for version, path in browser.FIXTURES.items():
        result = report["imports"][str(version)]
        source = path.read_bytes()
        assert digest(source) == result["input_sha256"]
        originals = browser.signed_slots(source)
        earlier = originals[-1]
        assert earlier["version"] == version
        out = work / f"native-v{version}"
        _, signed = browser.native_run(out, rom, source)
        record = browser.signed_slots(signed)[-1]
        assert record == result["signed_record"]
        assert record["version"] == 7 and record["turn"] == earlier["turn"]
        assert record["sequence"] == (earlier["sequence"] + 1) % 256
        assert record["start"] == SLOT - earlier["start"]
        start = earlier["start"]
        assert signed[start:start + SLOT] == source[start:start + SLOT]
        scenes = {name: result[name] for name in ("title", "ticket", "restored", "signed")}
        check_lcd(browser, out, scenes)
        check_lcd(browser, captures / f"native-v{version}", scenes)
        audits.append(dict(source=path.relative_to(ROOT).as_posix(), input_sha256=digest(source),
                           original_slots=len(originals), original_record=earlier, signed_record=record))
    return audits


def check_exports(browser, rom, work, report, captures, imports):
    previous = (captures / "previous.sav").read_bytes()
    current = (captures / "current.sav").read_bytes()
    for name, data, imported in (("previous", previous, imports[1]), ("current", current, imports[2])):
        assert digest(data) == report[f"{name}_sha256"]
        assert browser.signed_slots(data) == [imported["original_record"], imported["signed_record"]]
        source = (ROOT / imported["source"]).read_bytes()
        start = imported["original_record"]["start"]
        assert data[start:start + SLOT] == source[start:start + SLOT]

    damaged = bytearray(current)
    damaged[browser.signed_slots(current)[-1]["start"] + 37] ^= 1
    assert browser.signed_slots(damaged) == [imports[2]["original_record"]]
    checks = (("native-fresh", None, "fresh_lcd"),
              ("native-fallback", bytes(damaged), "torn_slot_fallback_lcd"),
              ("native-restored", current, "reopened_lcd"))
    for folder, data, field in checks:
        out = work / folder
        browser.native_run(out, rom, data, save=False)
        check_lcd(browser, out, report[field])
        check_lcd(browser, captures / folder, report[field])
    return current


def check_malformed_native(browser, rom, work, current):
    """Give an invalid House field a correct CRC so native validation runs."""
    from playtest import Run, TABLE

    old, new = browser.signed_slots(current)
    start = new["start"]
    damaged = bytearray(current)
    turn = (new["turn"] + 1) % 65536
    damaged[start + 2:start + 4] = turn.to_bytes(2, "little")
    quarter = TABLE["Realm"]["hours"][0] + TABLE["Hours"]["quarter"][0]
    damaged[start + quarter] = 255
    header = start + HEADER
    damaged[header + 7:header + 9] = turn.to_bytes(2, "little")
    size = int.from_bytes(damaged[header + 10:header + 12], "little")
    header_tail = damaged[header + 7:header + 13]
    crc = crc_hqx(header_tail, crc_hqx(damaged[start:start + size], 65535) ^ new["sequence"] ^ 7)
    damaged[header + 5:header + 7] = crc.to_bytes(2, "little")
    assert browser.signed_slots(damaged)[-1]["turn"] == turn
    game = Run(work / "invalid-newer", ram=bytes(damaged), rom=rom)
    try:
        game.resume(old["turn"])
    finally:
        _, preserved = game.stop()
    assert preserved == damaged

    damaged[old["start"] + HEADER] = 0
    game = Run(work / "invalid-only", ram=bytes(damaged), rom=rom)
    try:
        game.key("a", "ORIGIN")
        assert not game.r("ready")
    finally:
        _, preserved = game.stop()
    assert preserved == damaged
    return dict(field="Hours.quarter", malformed_turn=turn, recovered_turn=old["turn"],
                correct_crc=True, rejected_in_isolation=True, image_unchanged=True)


def check_frozen_identity(browser, rom, work, source):
    from playtest import E, Run, SIZE, TABLE

    before = browser.signed_slots(source)[-1]
    _, saved = browser.native_run(work / "resign-v7", rom, source)
    previous, latest = browser.signed_slots(saved)
    assert previous == before and latest["version"] == 7
    assert latest["sequence"] == (before["sequence"] + 1) % 256
    size = SIZE["Realm"]
    hours = TABLE["Realm"]["hours"][0]
    chronicle = TABLE["Realm"]["log"][0] + TABLE["Chronicle"]["value"][0]
    officers = TABLE["Realm"]["officer"][0] + TABLE["Officer"]["hired"][0]
    expected = source[before["start"]:before["start"] + size]
    committed = saved[latest["start"]:latest["start"] + size]
    assert expected[hours:] == committed[hours:]
    assert expected[chronicle] == committed[chronicle] == (0x80 | (E["HOURS_CANDIDATES"] - 1))
    assert sum(committed[officers + slot * SIZE["Officer"]] for slot in range(E["STAFF"])) == E["STAFF"]

    game = Run(work / "resigned-cold", ram=saved, rom=rom)
    try:
        game.resume(latest["turn"])
        address = game.s["_realm"]
        assert bytes(game.m[2, address + hours:address + size]) == committed[hours:]
        assert game.m[2, address + chronicle] == committed[chronicle]
    finally:
        _, preserved = game.stop()
    assert preserved == saved
    return dict(signed_seats=E["STAFF"], archived_candidate_id=committed[chronicle] & 127,
                saved_again=True, cold_restored=True)


def check_full_model(browser, rom, volatile, work, build_dir):
    env = {**os.environ, "JOURNAL_BUILD_DIR": str(build_dir)}
    host = run(["sh", str(JOURNAL / "host.sh"), str(work)], cwd=ROOT, env=env,
               check=True, stdout=PIPE, text=True).stdout.splitlines()
    native = run([sys.executable, "-B", str(JOURNAL / "native.py"), "--rom", str(rom),
                  "--volatile", str(volatile), "--fixtures", str(work)],
                 cwd=ROOT, check=True, stdout=PIPE, text=True).stdout.splitlines()
    assert native[-1] == f"Hours ROMs {digest(rom.read_bytes())} {digest(volatile.read_bytes())}"
    identities = check_frozen_identity(browser, rom, work, (work / "hours-full.sav").read_bytes())
    return dict(host=host, native=native[:-1], identity=identities)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--browser", type=Path, required=True, help="Completed browser.json and sibling artifacts")
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--volatile", type=Path, help="Paired no-SRAM ROM, defaulting to its sibling")
    parser.add_argument("--build-dir", type=Path, default=ROM.parent, help="Matching generated build headers")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rom = args.rom.resolve()
    volatile = (args.volatile or rom.with_name("undertaking-volatile.gbc")).resolve()
    captures = args.browser.resolve().parent
    raw_report = args.browser.read_bytes()
    report = json.loads(raw_report)
    assert report["verdict"] == "pass" and not (report["page_errors"] or report["external_requests"])
    assert report["bad_files_refused"] == 3
    assets = verify_rom(rom, volatile, captures / "Undertaking.html", report)

    sys.dont_write_bytecode = True
    sys.path.insert(0, str(HERE.parent / "player"))
    import browser

    assert report["originals_preserved"] == list(browser.EARLIER_KEYS.values())
    for view, expected in report["presentation"]["screens"].items():
        assert digest((captures / f"{view}.png").read_bytes()) == expected

    with TemporaryDirectory(prefix="hours-migration-") as scratch:
        work = Path(scratch)
        imports = check_legacy(browser, rom, work, report, captures)
        exported = check_exports(browser, rom, work, report, captures, imports)
        malformed = check_malformed_native(browser, rom, work, exported)
        capacity = check_full_model(browser, rom, volatile, work, args.build_dir.resolve())
    assert verify_rom(rom, volatile, captures / "Undertaking.html", report) == assets
    capture_count = sum(len(report[field]) for field in ("fresh_lcd", "torn_slot_fallback_lcd", "reopened_lcd"))
    capture_count += sum(len(imported)-2 for imported in report["imports"].values())
    assert capture_count == 20
    result = dict(verdict="pass", assets=assets, browser_report_sha256=digest(raw_report),
                  chromium=report["chromium"], checked_lcd_captures=capture_count,
                  preserved_browser_keys=report["originals_preserved"], imports=imports,
                  native_semantic_rejection=malformed, reports=capacity)
    args.out.write_text(json.dumps(result, indent=2) + "\n")
    print("PASS exact ROM and HTML, paired native records, browser evidence and full journals", assets["battery_sha256"])


if __name__ == "__main__":
    main()
