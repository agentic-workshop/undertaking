#!/usr/bin/env python3
"""Compare the two linked dial renderers with the sequence pixel reference."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
from pathlib import Path
import re
from struct import pack, unpack_from

from pyboy import PyBoy

# The facing plate and glyphs are the independent reference from
# ../sequence/verify.py, expressed in native 2-bit shades.
CASING = (
    "000000001222222100000000",
    "000000123111111221000000",
    "000011211000000112110000",
    "000012100000000001210000",
    "000221000000000000122000",
    "012110000000000000011210",
    "011210000000000000012110",
    "120210000000000000012021",
    "130210000000000000012031",
    "120110000000000000011021",
    "011210000000000000012110",
    "001121000000000000121100",
    "010012100000000001210010",
    "021011210000000012110120",
    "001211122111111221112100",
    "000112211222222112211000",
    "012322222222222222222210",
    "110000000000000000000011",
    "210000000000000000000012",
    "310000000000000000000013",
    "210000000000000000000012",
    "110000000000000000000011",
    "012211111111111111112210",
    "000111111111111111111000",
)
DIGITS = (
    "###/#.#/#.#/#.#/###",
    ".#./##./.#./.#./###",
    "###/..#/###/#../###",
    "###/..#/###/..#/###",
    "#.#/#.#/###/..#/..#",
    "###/#../###/..#/###",
    "###/#../###/#.#/###",
    "###/..#/..#/.#./.#.",
    "###/#.#/###/#.#/###",
    "###/#.#/###/..#/###",
)
WIDE = (100, 101, 999, 1000, 9999, 10000, 23478, 65535)
LANDMARKS = (0, 1, 9, 10, 99) + WIDE
DRUM = slice(7 * 16, 8 * 16)
FACE_BYTES = 9 * 16
SCRATCH = 0xC000
OUTPUT = 0xC100
PIT_VRAM = 0x9770  # CGB bank 1, signed background tiles 119 to 127.


def check(condition, message):
    if not condition:
        raise SystemExit(message)


def base_pixels(quarter):
    shades = [list(map(int, row)) for row in CASING]
    for y, width in enumerate((2, 4, 5, 5, 6, 6), 2):
        for x in range(12, 12 + width):
            for sector, (u, v) in enumerate(((x, y), (x, 15 - y), (23 - x, 15 - y), (23 - x, y))):
                shades[v][u] = 2 if quarter > sector else 0
    for (x, y), shade in {
        (11, 2): 1, (11, 3): 1, (11, 12): 1, (11, 13): 1,
        (6, 8): 1, (7, 8): 1, (16, 8): 1, (17, 8): 1,
        (11, 7): 3, (12, 7): 3, (11, 8): 2, (12, 8): 1,
    }.items():
        shades[y][x] = shade
    return shades


def pack_face(shades):
    return bytes(
        sum(((shade >> plane) & 1) << (7 - column)
            for column, shade in enumerate(shades[y][x:x + 8]))
        for top in range(0, 24, 8)
        for x in range(0, 24, 8)
        for y in range(top, top + 8)
        for plane in range(2)
    )


def reference(turn, quarter):
    shades = base_pixels(quarter)
    digits = str(turn)
    left = (24 - (4 * len(digits) - 1)) // 2
    for i, char in enumerate(digits):
        for y, row in enumerate(DIGITS[int(char)].split("/"), 17):
            for x, ink in enumerate(row, left + i * 4):
                if ink == "#":
                    shades[y][x] = 3
    return pack_face(shades)


def rom_offset(bank, address):
    return bank * 0x4000 + address % 0x4000


def linked_table(rom, bank, code, at, opcode, size):
    # Read the little-endian immediate from the linked LD instruction.
    check(code[at] == opcode, f"Unexpected linked instruction at offset {at:#x}")
    address, = unpack_from("<H", code, at + 1)
    check(0x4000 <= address <= 0x8000 - size, "Table leaves the switchable bank")
    offset = rom_offset(bank, address)
    data = rom[offset:offset + size]
    check(len(data) == size, f"Incomplete ROM table at {bank:02X}:{address:04X}")
    return data, dict(bank=bank, cpu_address=f"0x{address:04X}",
                      file_offset=f"0x{offset:06X}", bytes=size, sha256=sha256(data).hexdigest())


def verify(rom_path, noi_path):
    rom, noi = rom_path.read_bytes(), noi_path.read_bytes()
    symbols = {name: int(value, 16) for name, value in
               re.findall(r"^DEF (\S+) (0x[0-9A-Fa-f]+)$", noi.decode(), re.M)}
    bank, draw = divmod(symbols["_shift_dial_draw"], 0x10000)
    fast_bank, fast = divmod(symbols["_shift_dial_pit_digit"], 0x10000)
    check(bank == fast_bank and bank < 256, "Unexpected dial routine banks")
    draw_offset = rom_offset(bank, draw)
    fast_offset = rom_offset(bank, fast)
    draw_code = rom[draw_offset:fast_offset]
    fast_code = rom[fast_offset:rom_offset(bank, symbols["_shift_dial_book"] & 0xFFFF)]

    # Operand positions from the Clock Edition's SDCC listing.
    drum, drum_info = linked_table(rom, bank, fast_code, 0, 0x01, 100 * 16)
    faces, faces_info = linked_table(rom, bank, draw_code, 0x42, 0x11, 4 * FACE_BYTES)
    glyphs, glyphs_info = linked_table(rom, bank, draw_code, 0xDD, 0x21, 50)
    check(faces == b"".join(pack_face(base_pixels(q)) for q in range(4)), "Quarter face data mismatch")
    expected_glyphs = bytes(sum((ink == "#") << (2 - i) for i, ink in enumerate(row))
                            for glyph in DIGITS for row in glyph.split("/"))
    check(glyphs == expected_glyphs, "Glyph data mismatch")
    check(drum == b"".join(reference(turn, 0)[DRUM] for turn in range(100)), "Fast drum data mismatch")

    p = PyBoy(str(rom_path), symbols=str(noi_path), window="null",
              sound_emulated=False, ram_file=BytesIO(bytes(8192)))
    p.set_emulation_speed(0)
    memory = p.memory
    dirty = symbols["_shift_dial_dirty"]
    trampoline = symbols["___sdcc_bcall_ehl"]
    check(draw_code[0x10] == 0x11 and draw_code[0x1A] == 0x21, "Unexpected clock field loads")
    turn_addr, = unpack_from("<H", draw_code, 0x11)
    quarter_addr, = unpack_from("<H", draw_code, 0x1B)

    def run(address, argument):
        # Run an SDCC banked call from work RAM and spin at its return site.
        # DI; LD SP,$C800; push argument; LD E,bank; LD HL,address;
        # CALL the linked bank trampoline; JR back to itself.
        setup = bytes.fromhex("F3 31 00 C8")
        call = bytes((0x1E, bank, 0x21)) + pack("<H", address) + b"\xCD" + pack("<H", trampoline)
        code = setup + argument + call + b"\x18\xFE"
        memory[SCRATCH:SCRATCH + len(code)] = list(code)
        p.register_file.PC = SCRATCH
        p.tick(2, False, False)
        check(p.register_file.PC == SCRATCH + len(code) - 2, f"Call at {address:#x} did not return")

    full_hash, fast_hash = sha256(), sha256()
    boundaries = []
    try:
        p.tick(80, False, False)
        memory[0xFF40] = 0  # LCD off, signed BG tile addressing.
        memory[0xFF70] = 2  # Call in the House's own WRAM mapping.
        # The game can have halted for vblank before the fixture takes over.
        memory[0xFFFF] = 1
        memory[0xFF0F] = 1
        for turn in (*range(100), *WIDE):
            for quarter in range(4):
                clock = f"{turn} + {quarter}/4"
                expected = reference(turn, quarter)
                memory[2, turn_addr:turn_addr + 2] = list(pack("<H", turn))
                memory[2, quarter_addr] = quarter
                memory[dirty] = 0xFF
                memory[OUTPUT:OUTPUT + FACE_BYTES] = [0xFF] * FACE_BYTES
                run(draw, b"\x21" + pack("<H", OUTPUT) + b"\xE5")
                memory[0xFFFF] = 0
                full = bytes(memory[OUTPUT:OUTPUT + FACE_BYTES])
                check(full == expected and memory[dirty] == 0, f"Full renderer mismatch for {clock}")
                full_hash.update(full)
                if turn < 100:
                    old = bytearray(reference(max(0, turn - 1), quarter))
                    if turn == 0:
                        old[DRUM] = b"\xFF" * 16
                    memory[1, PIT_VRAM:PIT_VRAM + FACE_BYTES] = list(old)
                    memory[dirty] = turn or 0xFF
                    run(fast, bytes((0x3E, turn, 0xF5, 0x33)))
                    actual = bytes(memory[1, PIT_VRAM:PIT_VRAM + FACE_BYTES])
                    check(actual == full and memory[dirty] == 0, f"Fast renderer mismatch for {clock}")
                    check(actual[DRUM] == drum[turn * 16:(turn + 1) * 16], f"Linked table mismatch for {clock}")
                    fast_hash.update(actual)
                if turn in LANDMARKS:
                    boundaries.append(dict(turn=turn, quarter=quarter, sha256=sha256(full).hexdigest()))
    finally:
        p.stop(save=False)

    return dict(verdict="pass", rom_sha256=sha256(rom).hexdigest(), noi_sha256=sha256(noi).hexdigest(),
                pyboy=version("pyboy"), fast_table_faces=400, live_fast_eligible_faces=396,
                full_path_faces=400 + 4 * len(WIDE), wide_count_cases=list(WIDE),
                fast_faces_sha256=fast_hash.hexdigest(), full_faces_sha256=full_hash.hexdigest(),
                linked_tables=dict(drum=drum_info, quarters=faces_info, numerals=glyphs_info),
                landmarks=boundaries)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--noi", type=Path, help="Defaults to the ROM path with a .noi extension")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    report = verify(args.rom, args.noi or args.rom.with_suffix(".noi"))
    args.out.write_text(json.dumps(report, indent=2) + "\n")
    print(f"Verified {report['fast_table_faces']} fast faces and {report['full_path_faces']} full faces.")


if __name__ == "__main__":
    main()
