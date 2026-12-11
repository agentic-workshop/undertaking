"""Rebuild in an empty directory, validate the cartridge header and record build identity."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


MINE = Path(__file__).resolve().parents[2]
SDK = Path(os.environ.get(
    "GBDK_HOME", Path.home() / "Library/Application Support/modretro-chromatic/toolchain/.local/gbdk"
)).expanduser().resolve()
ROM_PATH = Path("build/ono-sendai-mine.gbc")
ROM_BANK_BYTES = 0x4000
ROM_BANK_COUNT = 8
ROM_SIZE_FLAGS = {4: 0x01, 8: 0x02}
ROM_TITLE = "UNDERTAKING"
LINKER_FLAGS = ["-Wl-m", "-Wl-j", "-Wm-yC", f"-Wm-yn{ROM_TITLE}", "-Wm-yt0x19", f"-Wm-yo{ROM_BANK_COUNT}"]
FIXED_SECTIONS = ("CODE", "HOME", "BASE", "CODE_0", "INITIALIZER", "LIT", "GSINIT", "GSFINAL")
FIXED_BANK_SYMBOLS = ("_main", "_game_frame", "_hal_boot", "_hal_bg_row", "_hal_sky_palette",
                      "_vsync", "___sdcc_bcall_ehl")
RENDER_BANK_SYMBOLS = ("_render_init", "_mine_bg_tiles", "_mine_panel_font", "_mine_panel_bounds",
                       "_hud_init", "_mine_hud_icons")
UI_BANK_SYMBOLS = ("_ui_input", "_ui_menu_line")
SIM_BANK_SYMBOLS = ("_sim_threat_tick", "_sim_freight_tick", "_sim_research")
SETTLEMENT_BANK_SYMBOLS = ("_settlement_update", "_settlement_row", "_settlement_art")
REQUIRED_SYMBOLS = {
    4: (FIXED_BANK_SYMBOLS, RENDER_BANK_SYMBOLS, (*UI_BANK_SYMBOLS, "_ui_menu_icon"),
        (*SIM_BANK_SYMBOLS, *SETTLEMENT_BANK_SYMBOLS)),
    8: (FIXED_BANK_SYMBOLS, (*RENDER_BANK_SYMBOLS, "_render_book_icons"), (*UI_BANK_SYMBOLS, "_ui_title_init"),
        SIM_BANK_SYMBOLS,
        ("_title_render", "_title_tile_data", "_title_tile_map", "_title_tile_attributes", "_title_bg_palette"),
        ("_book_open", "_book_input", "_book_render", "_mine_book_font", "_mine_book_palettes"),
        (*SETTLEMENT_BANK_SYMBOLS, "_settlement_sky", "_wildlife_update"),
        ()),
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_input_hashes(qualifier):
    paths = sorted((MINE / "src").glob("*")) + [MINE / "Makefile", MINE / qualifier]
    return {path.relative_to(MINE).as_posix(): digest(path) for path in paths if path.is_file()}


def read_symbols(path):
    return {name: int(address, 16) for name, address in re.findall(
        r"^DEF (\S+) 0x([A-Fa-f0-9]+)$", path.read_text(), re.M)}


def read_rom_layout(symbols, bank_count):
    banks = []
    required = REQUIRED_SYMBOLS[bank_count]
    for bank, names in enumerate(required):
        if bank == 0:
            sections = [(symbols[f"s__{name}"], symbols[f"l__{name}"]) for name in FIXED_SECTIONS]
            # The cartridge header and entry vectors also occupy the fixed bank.
            used = max(start + length for start, length in sections)
        else:
            name = f"CODE_{bank}"
            used = symbols.get(f"l__{name}", 0)
            if used and symbols[f"s__{name}"] != (bank << 16) + ROM_BANK_BYTES:
                raise ValueError(f"Incorrect linker origin for ROM bank {bank}")
        if not 0 <= used <= ROM_BANK_BYTES:
            raise ValueError(f"ROM bank {bank} exceeds its 16 KiB window")
        if not used and names:
            raise ValueError(f"ROM bank {bank} lacks required code or data")

        cpu_start = 0 if bank == 0 else ROM_BANK_BYTES
        for name in names:
            symbol_bank, address = divmod(symbols[name], 0x10000)
            if symbol_bank != bank or not cpu_start <= address < cpu_start + used:
                raise ValueError(f"{name} is outside its expected ROM bank {bank}")
        banks.append({"bank": bank, "used_bytes": used, "free_bytes": ROM_BANK_BYTES - used})
    return banks


def check_bank_references(symbols, objects):
    """Check SDCC object relocations for near references into another ROM bank."""
    for obj in objects:
        content = obj.read_text()
        areas = re.findall(r"^A _CODE_(\d+) size [1-9A-F][0-9A-F]* ", content, re.M)
        if len(areas) > 1:
            raise ValueError(f"{obj.name} contains code in multiple switchable ROM banks")
        caller_bank = int(areas[0]) if areas else 0
        references = set(re.findall(r"^S (\S+) Ref[0-9A-F]+$", content, re.M))
        for name in sorted(references):
            if name not in symbols:
                raise ValueError(f"{obj.name} references {name}, which is missing from the ROM symbols")
            address = symbols[name]
            target_bank = address >> 16
            if target_bank in (0, caller_bank):
                continue
            bank_symbol = f"b{name}"
            if bank_symbol not in references or symbols.get(bank_symbol) != target_bank:
                raise ValueError(f"{obj.name} references {name} in ROM bank {target_bank} without a banked call")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=MINE / "build/rom-identity.json")
    parser.add_argument("--rom", type=Path, default=MINE / ROM_PATH)
    parser.add_argument("--layout-only", action="store_true", help="check the just-linked ROM and symbols")
    parser.add_argument("--banks", type=int, choices=ROM_SIZE_FLAGS,
                        help="require the given ROM bank count in layout-only mode")
    parser.add_argument("--objects", nargs="+", type=Path, default=[], help="check cross-bank object references")
    args = parser.parse_args()
    if args.banks is not None and not args.layout_only:
        parser.error("--banks requires --layout-only")
    built = args.rom
    noi = built.with_suffix(".noi")
    rom = built.read_bytes()
    bank_count, partial = divmod(len(rom), ROM_BANK_BYTES)
    expected_banks = args.banks if args.layout_only else ROM_BANK_COUNT
    if partial or bank_count not in ROM_SIZE_FLAGS or (expected_banks is not None and bank_count != expected_banks):
        capacity = f"{expected_banks * 16} KiB" if expected_banks is not None else "64 or 128 KiB"
        raise SystemExit(f"Expected exactly {capacity} of cartridge ROM")
    checksum = (-sum(rom[0x134:0x14d]) - 25) & 255
    if (rom[0x143], rom[0x147:0x14a], rom[0x14d]) != (0xc0, bytes((0x19, ROM_SIZE_FLAGS[bank_count], 0)), checksum):
        raise SystemExit("Expected a CGB-only MBC5 cartridge with matching ROM size, no save RAM and a valid header")
    title = rom[0x134:0x143].rstrip(bytes(1))
    if bank_count == ROM_BANK_COUNT and title != ROM_TITLE.encode("ascii"):
        raise SystemExit(f"Expected the cartridge title {ROM_TITLE}")
    global_sum = (sum(rom[:0x14e]) + sum(rom[0x150:])) & 65535
    if global_sum != int.from_bytes(rom[0x14e:0x150], "big"):
        raise SystemExit("Global ROM checksum mismatch")
    noi_bytes = noi.read_bytes()
    symbols = read_symbols(noi)
    try:
        rom_banks = read_rom_layout(symbols, bank_count)
        check_bank_references(symbols, args.objects)
        static_end = max(symbols[f"s__{name}"] + symbols[f"l__{name}"]
                         for name in ("DATA", "INITIALIZED", "BSS"))
        if (symbols["_shadow_OAM"] != 0xc000 or symbols["s__DATA"] != 0xc0a0
                or static_end >= 0xd000 or symbols[".STACK"] != 0xe000):
            raise ValueError("Static WRAM layout or stack origin exceeds the cartridge contract")
    except KeyError as error:
        raise SystemExit(f"Missing linker symbol {error}") from error
    except ValueError as error:
        raise SystemExit(str(error)) from error
    if args.layout_only:
        return
    qualifier = Path(__file__).resolve().relative_to(MINE)
    inputs = build_input_hashes(qualifier)
    with tempfile.TemporaryDirectory(prefix="mine-rom-check-") as tmp:
        clean = Path(tmp)
        shutil.copytree(MINE / "src", clean / "src")
        shutil.copy2(MINE / "Makefile", clean)
        (clean / qualifier.parent).mkdir(parents=True)
        shutil.copy2(MINE / qualifier, clean / qualifier)
        # Build target by filename. The ordinary rom target also checks the repository graph.
        rebuilt = clean / ROM_PATH
        result = subprocess.run(["make", "-j4", ROM_PATH.as_posix()], cwd=clean,
                                env={**os.environ, "GBDK_HOME": str(SDK)}, text=True,
                                capture_output=True)
        if result.returncode:
            raise SystemExit(result.stderr + result.stdout)
        if rom != rebuilt.read_bytes():
            raise SystemExit("Fresh cartridge differs from the candidate")
        if noi_bytes != rebuilt.with_suffix(".noi").read_bytes():
            raise SystemExit("Fresh linker symbols differ from the candidate")
    if build_input_hashes(qualifier) != inputs or built.read_bytes() != rom or noi.read_bytes() != noi_bytes:
        raise SystemExit("Build inputs, candidate ROM or symbols changed during qualification")
    version = re.search(r"__GBDK_VERSION\s+(\d+)", (SDK / "include/gbdk/version.h").read_text())[1]
    sdcc = subprocess.check_output([str(SDK / "bin/sdcc"), "--version"], text=True)
    record = {
        "verdict": "pass", "rom": built.name, "rom_sha256": hashlib.sha256(rom).hexdigest(),
        "bytes": len(rom), "independent_empty_build_identical": True,
        "noi_sha256": hashlib.sha256(noi_bytes).hexdigest(), "independent_empty_symbols_identical": True,
        "title": title.decode("ascii"), "cgb_flag": rom[0x143],
        "cart_type": rom[0x147], "rom_size_flag": rom[0x148], "ram_size_flag": rom[0x149],
        "header_checksum": checksum, "global_checksum": global_sum, "gbdk_version_code": version,
        "sdcc": sdcc.splitlines()[0], "build_command": "make -C mine rom",
        "linker_flags": LINKER_FLAGS, "rom_banks": rom_banks,
        "static_bytes_including_shadow_oam": static_end - 0xc000,
        "fixed_wram_bytes_free": 0xd000 - static_end, "stack_top": symbols[".STACK"],
        "inputs_sha256": inputs,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(record, indent=2) + "\n")
    print(f"{len(rom)} bytes reproduced, {record['fixed_wram_bytes_free']} bytes fixed WRAM free, "
          f"SHA-256 {record['rom_sha256']}")


if __name__ == "__main__":
    main()
