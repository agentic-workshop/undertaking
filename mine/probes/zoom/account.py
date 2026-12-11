#!/usr/bin/env python3
"""Bind ONO-040's native evidence to its frozen baselines and bank projection."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile

from build import BASIS, DEFAULT_GBDK, DEFAULT_OUT, ROOT, SOURCE, build

BANK_BYTES = 0x4000
GUIDE_BASIS = "ee406a2"
ART_MEASUREMENTS = ROOT / "acceptance/undertaking-zoom/art-design/measurements.json"
FIXED_SECTIONS = ("CODE", "HOME", "BASE", "CODE_0", "INITIALIZER", "LIT", "GSINIT", "GSFINAL")
STACK_FLOOR = 0xDA00
SCRATCH_WORKSPACE_BYTES = 20 * 64 + 24 * 4 + 96 * 2 + (96 + 24 * 3 + 1) * 2 + 128


def digest(data):
    return sha256(data).hexdigest()


def git_show(revision, path):
    return subprocess.check_output(["git", "show", f"{revision}:{path}"], cwd=ROOT)


def read_json(path):
    return json.loads(path.read_text())


def layout(noi, bank_count):
    symbols = {name: int(value, 16) for name, value in re.findall(
        rb"^DEF (\S+) 0x([A-Fa-f0-9]+)$", noi, re.M)}

    def section(prefix, label, fallback=0):
        return symbols.get(f"{prefix}__{label}".encode(), fallback)

    used = [max(section("s", label) + section("l", label) for label in FIXED_SECTIONS)]
    for bank in range(1, bank_count):
        count = section("l", f"CODE_{bank}")
        assert not count or section("s", f"CODE_{bank}") == (bank << 16) + BANK_BYTES
        used.append(count)
    assert all(value <= BANK_BYTES for value in used)
    data_end = max(section("s", label) + section("l", label) for label in ("DATA", "INITIALIZED", "BSS"))
    return {
        "rom_banks": [{"bank": bank, "used_bytes": value, "free_bytes": BANK_BYTES - value}
                      for bank, value in enumerate(used)],
        "fixed_static_end_exclusive": data_end,
        "fixed_wram_free_bytes": 0xD000 - data_end,
        "stack_top": symbols[b".STACK"],
        "workspace_start": symbols.get(b"_probe_workspace"),
    }


def instance(rom, noi, link_map):
    bank_count = len(rom) // BANK_BYTES
    header = rom[0x134:0x150]
    assert len(rom) == bank_count * BANK_BYTES and bank_count in (4, 8)
    assert (rom[0x143], *rom[0x147:0x14A]) == (0xC0, 0x19, 1 if bank_count == 4 else 2, 0)
    assert (-sum(rom[0x134:0x14D]) - 25) & 255 == rom[0x14D]
    assert (sum(rom[:0x14E]) + sum(rom[0x150:])) & 65535 == int.from_bytes(rom[0x14E:0x150], "big")
    return {
        "bytes": len(rom), "rom_sha256": digest(rom), "noi_sha256": digest(noi), "map_sha256": digest(link_map),
        "header_0134_014f": header.hex(), **layout(noi, bank_count),
    }


def baseline(feature, folder, basis=None):
    receipt_path = ROOT / f"acceptance/{folder}/{feature}.json"
    receipt = read_json(receipt_path)
    paths = [f"mine/build/ono-sendai-mine.{suffix}" for suffix in ("gbc", "noi", "map")]
    if basis:
        artifacts = [git_show(basis, path) for path in paths]
        source = {suffix: f"{basis}:{path}" for suffix, path in zip(("rom", "noi", "map"), paths)}
    else:
        candidates = [ROOT / f"acceptance/{folder}/cartridge" / Path(path).name for path in paths]
        artifacts = [path.read_bytes() for path in candidates]
        source = {suffix: str(path.relative_to(ROOT)) for suffix, path in zip(("rom", "noi", "map"), candidates)}
    data = instance(*artifacts)
    assert data["rom_sha256"] == receipt["rom_sha256"] and data["noi_sha256"] == receipt["noi_sha256"]
    return {"feature_id": feature, "from": source, **data}


def full_layout(directory, gbdk):
    artifacts = [directory / f"ono-sendai-mine.{extension}" for extension in ("gbc", "noi", "map")]
    data = instance(*(artifact.read_bytes() for artifact in artifacts))
    receipt = read_json(directory / "rom-identity.json")
    assert data["rom_sha256"] == receipt["rom_sha256"] and data["noi_sha256"] == receipt["noi_sha256"]
    assert data["rom_banks"] == receipt["rom_banks"]
    assert data["fixed_wram_free_bytes"] == receipt["fixed_wram_bytes_free"]
    inputs = directory / "link-inputs.tar.gz"
    with tempfile.TemporaryDirectory(prefix="ono-040-full-layout-") as work:
        stage = Path(work)
        with tarfile.open(inputs) as archive:
            assert set(archive.getnames()) == set(receipt["inputs_sha256"])
            archive.extractall(stage, filter="data")
        for filename, expected in receipt["inputs_sha256"].items():
            assert digest((stage / filename).read_bytes()) == expected
        for filename in ("title.c", "title_art.c", "book.c"):
            path = f"src/{filename}"
            assert receipt["inputs_sha256"][path] == digest(git_show(BASIS, f"mine/{path}"))

        assets = (stage / "src/zoom_assets.h").read_text()
        count = int(re.search(r"^#define ZOOM_PATTERN_COUNT (\d+)u$", assets, re.M)[1])
        subprocess.run(["make", "-j4", "build/ono-sendai-mine.gbc"], check=True, cwd=stage,
                       env={**os.environ, "GBDK_HOME": str(gbdk)})
        for artifact in artifacts:
            assert (stage / "build" / artifact.name).read_bytes() == artifact.read_bytes(), (
                f"Full layout clean rebuild differs: {artifact.name}")
    data.update({"clean_rebuild_identical": True, "pattern_count": count, "pattern_bytes": count * 16,
                 "includes_frozen_title_and_reader": True, "cache_start": 0xD000,
                 "cache_ceiling": STACK_FLOOR, "cache_bytes": receipt["zoom_wram"]["size"],
                 "scope": "Link capacity only. Appearance, pad control and real cold timing are integration gates.",
                 "inputs_archive_sha256": digest(inputs.read_bytes()),
                 "receipt_sha256": digest((directory / "rom-identity.json").read_bytes())})
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--gbdk", type=Path, default=DEFAULT_GBDK)
    args = parser.parse_args()
    output = args.out.resolve()
    probe_artifacts = [(output / f"zoom-capacity.{suffix}").read_bytes() for suffix in ("gbc", "noi", "map")]
    candidate = instance(*probe_artifacts)
    with tempfile.TemporaryDirectory(prefix="ono-040-repro-") as work:
        stage = Path(work)
        build(stage, args.gbdk)
        for suffix, artifact in zip(("gbc", "noi", "map"), probe_artifacts):
            assert (stage / f"zoom-capacity.{suffix}").read_bytes() == artifact, f"Clean rebuild differs: {suffix}"
    guide = baseline("ONO-035", "mine-field-guide", GUIDE_BASIS)
    opening = baseline("ONO-039", "undertaking-opening")
    native = read_json(output / "native-results.json")
    cold = read_json(output / "cold-measurements.json")
    assert native["result"] == "pass"
    for name, expected in cold["artifacts"].items():
        assert digest((output / name).read_bytes()) == expected
    assert candidate["rom_sha256"] == native["identity"]["rom_sha256"]
    assert candidate["noi_sha256"] == native["identity"]["noi_sha256"]
    observed_stack = min(native["wram"]["lowest_frame_sp"], native["wram"]["lowest_hook_sp"])
    assert candidate["workspace_start"] == 0xD000 and SCRATCH_WORKSPACE_BYTES <= STACK_FLOOR - 0xD000
    assert candidate["fixed_wram_free_bytes"] > 0 and observed_stack > STACK_FLOOR
    art = read_json(ART_MEASUREMENTS)
    art_patterns = art["draft_unique_patterns"]
    full = full_layout(output / "full-layout", args.gbdk)
    version_header = (args.gbdk / "include/gbdk/version.h").read_text()
    sdk_version = re.search(r"__GBDK_VERSION\s+(\d+)", version_header)[1]
    sdcc = subprocess.check_output([str(args.gbdk / "bin/sdcc"), "--version"], text=True).splitlines()[0]
    source_files = [SOURCE / name for name in ("build.py", "main.c", "projection.c", "probe.h", "patterns.py",
                                              "verify.py", "account.py", "cold.py", "cold.c")]
    candidate["clean_rebuild_identical"] = True
    candidate["unchanged_source_basis"] = BASIS
    candidate["observed_stack_low"] = observed_stack
    candidate["observed_stack_used_bytes"] = candidate["stack_top"] - observed_stack
    candidate["scratch_workspace_bytes"] = SCRATCH_WORKSPACE_BYTES
    candidate["scratch_workspace_end_exclusive"] = 0xD000 + SCRATCH_WORKSPACE_BYTES
    candidate["margin_above_projected_workspace_bytes"] = observed_stack - STACK_FLOOR
    record = {
        "feature_id": "ONO-040", "toolchain": {"gbdk_version_code": sdk_version, "sdcc": sdcc},
        "basis": [guide, opening], "scratch_candidate": candidate,
        "full_zoom_link_capacity": full,
        "art_envelope": {"design_unique_patterns": art_patterns,
                         "design_pattern_bytes": art["draft_unique_pattern_bytes"],
                         "exact_link_pattern_count": full["pattern_count"],
                         "exact_link_pattern_bytes": full["pattern_bytes"]},
        "sources_sha256": {str(path.relative_to(ROOT)): digest(path.read_bytes()) for path in source_files},
        "stress_receipts": {"native-results.json": digest((output / "native-results.json").read_bytes()),
                            "cold-measurements.json": digest((output / "cold-measurements.json").read_bytes()),
                            "frozen_039": digest((ROOT / "acceptance/undertaking-opening/stress/stress-results.json").read_bytes())},
    }
    (output / "identity.json").write_text(json.dumps(record, indent=2) + "\n")
    print(json.dumps({"candidate": candidate, "full_zoom_link_capacity": full}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
