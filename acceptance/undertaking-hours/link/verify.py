"""Verify the House of Hours cartridge pair and GBDK bank layout."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


MINE = Path(__file__).resolve().parents[3] / "mine"
sys.path.insert(0, str(MINE / "tools/replay"))
from qualify_rom import FIXED_SECTIONS, ROM_BANK_BYTES, check_bank_references, read_symbols


BANKS = 128
TITLE = b"UNDERTAKINGHRS"
HEADER_CHANGES = {0x147, 0x149, 0x14D, 0x14E, 0x14F}


def verify_header(data, *, volatile):
    if len(data) != BANKS * ROM_BANK_BYTES:
        raise ValueError("Expected a 2 MiB Hours cartridge")
    if data[0x134:0x143].rstrip(b"\0") != TITLE or data[0x143] != 0xC0:
        raise ValueError("Expected the CGB-only Hours cartridge title")
    expected = bytes((0x19, 6, 0) if volatile else (0x1B, 6, 2))
    if data[0x147:0x14A] != expected:
        raise ValueError("Unexpected Hours cartridge type, ROM capacity or SRAM capacity")
    if data[0x14D] != (-sum(data[0x134:0x14D]) - 25) % 256:
        raise ValueError("Incorrect Hours header checksum")
    if int.from_bytes(data[0x14E:0x150], "big") != (sum(data[:0x14E]) + sum(data[0x150:])) % 65536:
        raise ValueError("Incorrect Hours global checksum")


def fixed_ram_end(symbols):
    # A data symbol that crosses D000 aliases a different object on every
    # WRAM switch. Count the initializer copy as well as zeroed storage.
    end = max(symbols["s__" + area] + symbols["l__" + area]
              for area in ("DATA", "BSS", "INITIALIZED"))
    if symbols["s__DATA"] < 0xC0A0 or end > 0xD000:
        raise ValueError(f"Hours fixed WRAM must fit C0A0..CFFF (end 0x{end:04X} exclusive)")
    return end


def verify_layout(symbols):
    fixed_ram_end(symbols)
    fixed_end = max(symbols[f"s__{section}"] + symbols[f"l__{section}"] for section in FIXED_SECTIONS)
    usage = [fixed_end] + [0] * (BANKS - 1)
    for name, length in symbols.items():
        if not (match := re.fullmatch(r"l__CODE_(\d+)", name)) or not length:
            continue
        bank = int(match[1])
        if bank == 0:
            continue
        if bank >= BANKS or symbols[f"s__CODE_{bank}"] != (bank << 16) + ROM_BANK_BYTES:
            raise ValueError(f"Incorrect link address for Hours ROM bank {bank}")
        usage[bank] = length
    for bank, used in enumerate(usage):
        if used > ROM_BANK_BYTES:
            raise ValueError(f"Hours ROM bank {bank} exceeds 16 KiB ({used} bytes)")
    return usage


def verify_assignments(rom, objects):
    manifest = rom.with_name("hours-banks")
    assignments = {}
    for entry in manifest.read_text().split():
        name, bank = entry.split(":")
        if name in assignments:
            raise ValueError(f"Duplicate Hours bank assignment for {name}")
        assignments[name] = int(bank)
    hours_dir = rom.parent.resolve() / "hours"
    hours_objects = {obj.name: obj for obj in objects if obj.parent.resolve() == hours_dir}
    if assignments.keys() != hours_objects.keys():
        raise ValueError("Hours bank manifest and linked Hours object list differ")
    if len(set(assignments.values())) != len(assignments) or any(
        not 64 <= bank < 120 for bank in assignments.values()
    ):
        raise ValueError("Each Hours object must occupy a distinct bank between 64 and 119")
    for name, obj in hours_objects.items():
        rom_sections = re.findall(r"^A _CODE_(\d+) size ([0-9A-F]+) ", obj.read_text(), re.M)
        if any(int(size, 16) and int(bank) != assignments[name] for bank, size in rom_sections):
            raise ValueError(f"{name} contains code outside its assigned bank {assignments[name]}")
    return assignments


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--layout-only", action="store_true")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--objects", type=Path, nargs="+")
    args = parser.parse_args()
    if not args.layout_only and (args.out is None or not args.objects):
        parser.error("--out and --objects are required for full link verification")

    rom = args.rom
    primary = rom.read_bytes()
    verify_header(primary, volatile=False)
    noi = rom.with_suffix(".noi")
    symbols = read_symbols(noi)
    usage = verify_layout(symbols)
    if args.layout_only:
        return

    alternate = rom.with_name("undertaking-volatile.gbc").read_bytes()
    verify_header(alternate, volatile=True)
    changes = [offset for offset, (a, b) in enumerate(zip(primary, alternate)) if a != b]
    if not set(changes) <= HEADER_CHANGES:
        raise ValueError("The volatile cartridge changes bytes outside its header declarations and checksums")

    assignments = verify_assignments(rom, args.objects)
    calls = check_bank_references(symbols, args.objects, tail_calls=True)
    sites = sum(len(call["assembly_lines"]) for obj in calls.values() for call in obj.values())
    record = dict(
        verdict="pass", title=TITLE.decode(), rom_bytes=len(primary), sram_bytes=8192,
        rom_sha256=sha256(primary).hexdigest(), volatile_sha256=sha256(alternate).hexdigest(),
        symbols_sha256=sha256(noi.read_bytes()).hexdigest(), volatile_header_changes=changes,
        bank_bytes=usage, hours_object_banks=assignments, objects_checked=len(args.objects),
        fixed_ram_end=fixed_ram_end(symbols), fixed_ram_free=0xD000 - fixed_ram_end(symbols),
        cross_bank_call_sites=sites,
    )
    args.out.write_text(json.dumps(record, indent=2) + "\n")
    print(f"{BANKS} Hours ROM banks, {len(args.objects)} objects, {sites} cross-bank call sites")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, OSError) as error:
        raise SystemExit(str(error)) from error
