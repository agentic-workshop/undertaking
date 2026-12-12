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
ZOOM_WRAM_START = 0xD000
ZOOM_WRAM_CEILING = 0xDA00
ZOOM_OAM_ROLES_BYTES = 40
ROM_SIZE_FLAGS = {4: 0x01, 8: 0x02}
ROM_TITLE = "UNDERTAKING"
LINKER_FLAGS = ["-Wl-m", "-Wl-j", "-Wm-yC", f"-Wm-yn{ROM_TITLE}", "-Wm-yt0x19", f"-Wm-yo{ROM_BANK_COUNT}"]
FIXED_SECTIONS = ("CODE", "HOME", "BASE", "CODE_0", "INITIALIZER", "LIT", "GSINIT", "GSFINAL")
FIXED_BANK_SYMBOLS = ("_main", "_game_frame", "_hal_boot", "_hal_bg_row", "_hal_sky_palette",
                      "_vsync", "___sdcc_bcall_ehl")
RENDER_BANK_SYMBOLS = ("_render_init", "_mine_bg_tiles", "_mine_panel_font", "_mine_panel_bounds",
                       "_mine_hud_icons")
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
ZOOM_REQUIRED_SYMBOLS = {
    0: ("_hal_zoom_view", "_zoom_is_small_pan",),
    1: ("_hud_paint_ink", "_hud_paint_icons", "_hud_paint_alert"),
    2: ("_zoom_request_scale", "_zoom_freight_sprites", "_hud_init", "_hud_restore", "_hud_draw", "_zoom_object_stamp"),
    3: ("_zoom_patterns_c_write",),
    4: ("_zoom_patterns_a_write",),
    5: ("_zoom_patterns_b_write", "_zoom_surface_tile", "_zoom_surface_span", "_zoom_surface_relief_span"),
    7: ("_zoom_map_update", "_zoom_map_invalidate",
        "_mine_zoom_cache_bytes", "_zoom_bg_roles",
        "_zoom_upload_bg_pattern", "_zoom_upload_obj_pattern"),
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_input_hashes(qualifier):
    paths = sorted((MINE / "src").glob("*")) + [MINE / "Makefile", MINE / qualifier]
    return {path.relative_to(MINE).as_posix(): digest(path) for path in paths if path.is_file()}


def read_symbols(path):
    return {name: int(address, 16) for name, address in re.findall(
        r"^DEF (\S+) 0x([A-Fa-f0-9]+)$", path.read_text(), re.M)}


def read_rom_layout(symbols, bank_count, *, zoom=False):
    banks = []
    if zoom and bank_count != ROM_BANK_COUNT:
        raise ValueError("Zoom requires the 128 KiB ROM layout")
    required = REQUIRED_SYMBOLS[bank_count]
    for bank, names in enumerate(required):
        if zoom:
            names += ZOOM_REQUIRED_SYMBOLS.get(bank, ())
        elif bank == 1:
            names += ("_hud_init",)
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


def check_bank_references(symbols, objects, *, tail_calls=False):
    """Check switchable ROM references at their SDCC-generated call sites."""
    audited = {}
    for obj in objects:
        content = obj.read_text()
        references = re.findall(r"^S (\S+) Ref[0-9A-F]+$", content, re.M)
        if missing := sorted(set(references) - symbols.keys()):
            raise ValueError(f"{obj.name} references symbols missing from the ROM: {missing}")
        targets = {name: symbols[name] >> 16 for name in references if symbols[name] >> 16}
        if not targets:
            continue

        assembly = obj.with_suffix(".asm")
        instructions = [(line, code.split(";", 1)[0].strip())
                        for line, code in enumerate(assembly.read_text().splitlines(), 1)]
        instructions = [(line, code) for line, code in instructions if code and not code.startswith(".globl")]
        accounted = set()
        checked = {}
        caller_bank = 0
        for index, (line, code) in enumerate(instructions):
            if code.startswith(".area"):
                area = re.match(r"^\.area\s+_CODE_(\d+)\b", code)
                caller_bank = int(area[1]) if area else 0
                continue
            names = set(re.findall(r"[A-Za-z_.][\w.$]*", code))
            for name in names & targets.keys():
                accounted.add(name)
                if caller_bank == targets[name]:
                    continue
                expected = [f"lde,#b{name}", f"ldhl,#{name}", "call___sdcc_bcall_ehl"]
                sequence = [re.sub(r"\s+", "", text) for _, text in instructions[index - 1:index + 2]]
                # SDCC can tail-call the same bank-restoring trampoline when
                # the caller immediately returns its result. Still require
                # the exact two loads and the linked bank number.
                if tail_calls and sequence[-1] == "jp___sdcc_bcall_ehl":
                    expected[-1] = "jp___sdcc_bcall_ehl"
                if sequence != expected or symbols.get(f"b{name}") != targets[name]:
                    raise ValueError(f"{assembly.name}:{line} has an unchecked reference to {name} "
                                     f"in ROM bank {targets[name]}")
                checked.setdefault(name, []).append(line)
        if missing := sorted(targets.keys() - accounted):
            raise ValueError(f"{assembly.name} cannot account for its references to {missing}")
        if checked:
            audited[obj.name] = {name: {"bank": targets[name], "assembly_lines": lines}
                                 for name, lines in sorted(checked.items())}
    return audited


def zoom_wram_layout(rom, symbols, *, required):
    if not required:
        return None
    start = symbols["_mine_zoom_cache"]
    ceiling = symbols["_mine_zoom_cache_ceiling"]
    oam_roles = symbols["_mine_zoom_oam_roles"]
    if (start, ceiling) != (ZOOM_WRAM_START, ZOOM_WRAM_CEILING) or oam_roles + ZOOM_OAM_ROLES_BYTES != ceiling:
        raise ValueError("Zoom cache is outside its reserved WRAM bank 1 range")
    bank, address = divmod(symbols["_mine_zoom_cache_bytes"], 0x10000)
    if bank != 7 or not ROM_BANK_BYTES <= address < 2 * ROM_BANK_BYTES - 1:
        raise ValueError("Zoom cache size is outside its renderer ROM bank")
    offset = bank * ROM_BANK_BYTES + address - ROM_BANK_BYTES
    size = int.from_bytes(rom[offset:offset + 2], "little")
    if not 0 < size <= oam_roles - start:
        raise ValueError(f"Zoom cache uses {size} bytes and exceeds its WRAM reservation")
    return {"bank": 1, "start": start, "size": size, "end": start + size,
            "oam_roles_start": oam_roles, "oam_roles_bytes": ZOOM_OAM_ROLES_BYTES,
            "reserved_end": ceiling, "stack_reservation_bytes": symbols[".STACK"] - ceiling}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=MINE / "build/rom-identity.json")
    parser.add_argument("--rom", type=Path, default=MINE / ROM_PATH)
    parser.add_argument("--layout-only", action="store_true", help="check the just-linked ROM and symbols")
    parser.add_argument("--banks", type=int, choices=ROM_SIZE_FLAGS,
                        help="require the given ROM bank count in layout-only mode")
    parser.add_argument("--zoom", action="store_true", help="require the production zoom layout")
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
    zoom = args.zoom or "_mine_zoom_cache" in symbols
    try:
        rom_banks = read_rom_layout(symbols, bank_count, zoom=zoom)
        check_bank_references(symbols, args.objects)
        zoom_wram = zoom_wram_layout(rom, symbols, required=zoom)
        static_end = max(symbols[f"s__{name}"] + symbols[f"l__{name}"]
                         for name in ("DATA", "INITIALIZED", "BSS"))
        if (symbols["_shadow_OAM"] != 0xc000 or symbols["s__DATA"] != 0xc0a0
                or static_end >= 0xd000 or symbols[".STACK"] != 0xe000):
            raise ValueError("Static WRAM layout or stack origin exceeds the cartridge contract")
    except KeyError as error:
        raise SystemExit(f"Missing linker symbol {error}") from error
    except (OSError, ValueError) as error:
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
        clean_objects = sorted((clean / "build/obj").glob("*.o"))
        try:
            banked_calls = check_bank_references(symbols, clean_objects)
        except (OSError, ValueError) as error:
            raise SystemExit(str(error)) from error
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
        "zoom_wram": zoom_wram, "cross_rom_bank_calls": banked_calls,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(record, indent=2) + "\n")
    print(f"{len(rom)} bytes reproduced, {record['fixed_wram_bytes_free']} bytes fixed WRAM free, "
          f"SHA-256 {record['rom_sha256']}")


if __name__ == "__main__":
    main()
