#!/usr/bin/env python3
"""ONO-060. Check both cartridge headers and replay a cold boot on PyBoy.

Run from any directory after "make -C mine campaign". The only initial state
injection is before the CPU starts. All subsequent input is from the pad.
ROM, symbol and save files on disk are never modified.
"""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
from pathlib import Path
import re

from pyboy import PyBoy


DEFAULT = Path(__file__).resolve().parents[3] / "mine/build/campaign"
LOGO_SHA256 = "daf4cabdc852baa0291849203f0b41fd0b4ecd58e0d7aff4a509f5de4d7f9a2e"


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def header(data, battery):
    check(len(data) == 1 << 20, "Expected a 1 MiB cartridge")
    check(sha256(data[0x104:0x134]).hexdigest() == LOGO_SHA256, "Boot logo mismatch")
    check(data[0x134:0x13f] == b"UNDERTAKING", "Unexpected title")
    check(data[0x143] == 0xc0, "Expected CGB only")
    check(tuple(data[0x147:0x14a]) == ((0x1b, 5, 2) if battery else (0x19, 5, 0)),
          "Unexpected mapper, ROM or RAM code")
    check((sum(data[0x134:0x14e]) + 25) % 256 == 0, "Header checksum mismatch")
    check((sum(data[:0x14e]) + sum(data[0x150:])) % 65536 ==
          int.from_bytes(data[0x14e:0x150], "big"), "Global checksum mismatch")


def replay(data, symbols, battery, fill):
    # Fill even the switched banks. GBDK does not clear absolute variables.
    # $10 is H_CAMPAIGN, a plausible stale value for house.page at $DC10.
    initial = bytes([fill]) * (8192 if battery else 0)
    saved = BytesIO()
    gb = PyBoy(BytesIO(data), window="null", sound_emulated=False,
               ram_file=BytesIO(initial) if battery else None)
    gb.set_emulation_speed(0)
    mem = gb.memory
    ui, house, album = (symbols[k] for k in ("_ui", "_house", "_album"))
    low = 0xe000

    def observe(key, mode, page, bank, choice=None, reading=False):
        nonlocal low
        if key:
            gb.button(key, delay=4)
        for _ in range(100 if key else 200):
            gb.tick(1, True, False)
            if key:
                low = min(low, gb.register_file.SP)
        where = f"fill ${fill:02X}, frame {gb.frame_count}, key {key}"
        check(low >= 0xdc40, f"{where} stack reached ${low:04X}")
        check(mem[0xff4d] & 128 and mem[0xff40] & 128, f"{where} speed or LCD off")
        check((mem[0xff70] & 7 or 1) == bank, f"{where} wrong WRAM bank")
        # The illustrated title reader borrows the House display bank.
        # The title's own House record is dormant in the field bank.
        actual_page = mem[1, house] if reading else mem[house]
        check(mem[ui + 4] == mode and actual_page == page, f"{where} unexpected UI or House page")
        if reading:
            check(mem[album] == 59 and mem[album + 6] == 1, f"{where} Codex did not settle")
            check(mem[symbols["_reading"]:symbols["_reading"]+4] == [0, 0, 0, 0],
                  f"{where} wrong Codex selection")
        if choice is not None:
            check(mem[ui + 9] == choice, f"{where} title selector")
        screen = gb.screen.image
        check(screen.size == (160, 144) and len(screen.getcolors(32768)) >= 4,
              f"{where} missing frame")

    try:
        mem[0xc000:0xd000] = [fill] * 4096
        for bank in range(1, 8):
            mem[bank, 0xd000:0xe000] = [fill] * 4096
        for bank in range(2):
            mem[bank, 0x8000:0xa000] = [fill] * 8192
        # A-first would initialize the House and miss the title regression.
        observe(None, 6, 0, 1, 0)
        observe("up", 6, 0, 1, 1)
        if "_reading" in symbols:
            observe("a", 7, 0, 2, reading=True)  # Campaign Contents
        else:
            observe("a", 7, 0, 1)  # Earlier nine folios
        observe("b", 6, 0, 1, 1)
        observe("down", 6, 0, 1, 0)
        observe("a", 1, 16, 2)  # PG_ORIGIN
        check(mem[album] == 55 and mem[album + 6] == 1, "New deed did not settle")
        observe("select", 1, 16, 2)
        observe("a", 1, 2, 1)  # H_DEED
        check(mem[2, 0xd000] == 0xa7 and
              mem[2, 0xd001] == 0x51, "Default seed missing from the books")
    finally:
        gb.stop(save=True, ram_file=saved)
    check(saved.getvalue() == initial, "Startup changed the cartridge RAM image")
    return dict(fill=hex(fill), frames=gb.frame_count, sampled_low_sp=hex(low))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, default=DEFAULT)
    folder = parser.parse_args().build
    table = (folder / "undertaking.noi").read_text()
    names = dict(re.findall(r"^DEF (\S+) (0x[\da-fA-F]+)$", table, re.M))
    symbols = {k: int(v, 16) for k, v in names.items()}
    fixed_free = 0xd000 - symbols["s__INITIALIZED"] - symbols["l__INITIALIZED"]
    check(fixed_free >= 0, "Fixed WRAM overflow")
    check(symbols["_house"] == 0xdc10 and symbols["_album"] == 0xd400 and
          symbols["_realm"] == 0xd000, "Update the banked layout checks")
    report = dict(pyboy=version("pyboy"), fixed_wram_free=fixed_free, cartridges={})
    main_rom = (folder / "undertaking.gbc").read_bytes()
    for name in ("undertaking.gbc", "undertaking-volatile.gbc"):
        data = (folder / name).read_bytes()
        battery = name == "undertaking.gbc"
        header(data, battery)
        check(data[:0x147] == main_rom[:0x147] and data[0x14a:0x14d] == main_rom[0x14a:0x14d]
              and data[0x150:] == main_rom[0x150:], "Unexpected code changes between headers")
        trials = [replay(data, symbols, battery, x) for x in (0, 0x10, 0x55, 0xff)]
        report["cartridges"][name] = dict(sha256=sha256(data).hexdigest(), bytes=len(data),
                                          mapper=hex(data[0x147]), trials=trials)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
