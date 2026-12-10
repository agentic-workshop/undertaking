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
SDK = Path(os.environ.get("GBDK_HOME", Path.home() / "Library/Application Support/modretro-chromatic/toolchain/.local/gbdk"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=MINE / "build/rom-identity.json")
    args = parser.parse_args()
    built = MINE / "build/ono-sendai-mine.gbc"
    rom = built.read_bytes()
    checksum = (-sum(rom[0x134:0x14d]) - 25) & 255
    if (len(rom), rom[0x143], rom[0x147:0x14a], rom[0x14d]) != (32768, 0xc0, bytes(3), checksum):
        raise SystemExit("Header, size or cartridge configuration differs from the mine contract")
    global_sum = (sum(rom[:0x14e]) + sum(rom[0x150:])) & 65535
    if global_sum != int.from_bytes(rom[0x14e:0x150], "big"):
        raise SystemExit("Global ROM checksum mismatch")
    with tempfile.TemporaryDirectory(prefix="mine-rom-check-") as tmp:
        clean = Path(tmp)
        shutil.copytree(MINE / "src", clean / "src")
        shutil.copy2(MINE / "Makefile", clean)
        # Build target by filename. The ordinary rom target also checks the repository graph.
        result = subprocess.run(["make", "-j4", "build/ono-sendai-mine.gbc"], cwd=clean,
                                env={**os.environ, "GBDK_HOME": str(SDK)}, text=True,
                                capture_output=True)
        if result.returncode:
            raise SystemExit(result.stderr + result.stdout)
        if rom != (clean / "build" / built.name).read_bytes():
            raise SystemExit("Fresh cartridge differs from the candidate")
    symbols = dict((name, int(address, 16)) for name, address in re.findall(
        r"^DEF (\S+) 0x([A-Fa-f0-9]+)$", built.with_suffix(".noi").read_text(), re.M))
    static_end = symbols["s__INITIALIZED"] + symbols["l__INITIALIZED"]
    if symbols["_shadow_OAM"] != 0xc000 or static_end > 0xd000 or symbols[".STACK"] != 0xe000:
        raise SystemExit("Static WRAM layout or stack origin exceeds the cartridge contract")
    version = re.search(r"__GBDK_VERSION\s+(\d+)", (SDK / "include/gbdk/version.h").read_text())[1]
    sdcc = subprocess.check_output([str(SDK / "bin/sdcc"), "--version"], text=True)
    paths = sorted((MINE / "src").glob("*")) + [MINE / "Makefile"]
    record = {
        "verdict": "pass", "rom": built.name, "rom_sha256": digest(built),
        "bytes": len(rom), "independent_empty_build_identical": True,
        "title": rom[0x134:0x143].rstrip(bytes(1)).decode("ascii"), "cgb_flag": rom[0x143],
        "cart_type": rom[0x147], "rom_size_flag": rom[0x148], "ram_size_flag": rom[0x149],
        "header_checksum": checksum, "global_checksum": global_sum, "gbdk_version_code": version,
        "sdcc": sdcc.splitlines()[0], "build_command": "make -C mine rom",
        "linker_flags": ["-Wl-m", "-Wl-j", "-Wm-yC", "-Wm-ynONOSENDAI"],
        "static_bytes_including_shadow_oam": static_end - 0xc000,
        "fixed_wram_bytes_free": 0xd000 - static_end, "stack_top": symbols[".STACK"],
        "inputs_sha256": {p.relative_to(MINE).as_posix(): digest(p) for p in paths if p.is_file()},
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(record, indent=2) + "\n")
    print(f"{len(rom)} bytes reproduced, {record['fixed_wram_bytes_free']} bytes fixed WRAM free, SHA-256 {digest(built)}")


if __name__ == "__main__":
    main()
