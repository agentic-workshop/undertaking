#!/usr/bin/env python3
"""Stage refreshed Pit Books evidence from a qualified build in a new scratch directory."""

import argparse
from datetime import datetime, timezone
import io
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tarfile

sys.dont_write_bytecode = True
import verify

ROOTS = ("mine", "references", "SignalLostResearchStation/build/web/js")
OUTPUTS = Path("mine/build/campaign")
COMMAND = ("make", "-C", "mine", "-j4", "campaign-player")
PRODUCTS = (
    "undertaking.gbc", "undertaking-volatile.gbc", "undertaking.noi",
    "Undertaking.html", "atlas.json", "codex.json", "ink.json",
)
REPORTS = {
    "qualification.json": "playtest/qualification.json",
    "offline.json": "playtest/offline.json",
    "album-qa.json": "playtest/album-qa.json",
    "codex-qualification.json": "codex-proof/qualification.json",
}
HIGHLIGHTS = re.compile(
    r"^(Journal v5|PASS (pit reserves|whole orders, paid work|\d+ page layouts|\d+ mixed v4/v5|\d+ suites|"
    r"combined LCD|mine 1x|offline v4|Reach \d+|embedded cartridge|\d+ Codex))"
)


def git(checkout, *args):
    return subprocess.check_output(("git", "-C", str(checkout), *args))


def file_info(path):
    return {"sha256": verify.digest(path), "bytes": path.stat().st_size}


def write_json(path, record):
    path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def is_input(name):
    return name != "mine/build" and not name.startswith("mine/build/")


def snapshot_inputs(checkout, source):
    revision = git(checkout, "rev-parse", "HEAD").decode().strip()
    archive = git(checkout, "archive", revision, "--", *ROOTS)
    with tarfile.open(fileobj=io.BytesIO(archive)) as members:
        members.extractall(source, (entry for entry in members if is_input(entry.name)),
                           filter="data")

    paths = git(checkout, "diff", "--name-only", "--no-renames", "-z", revision, "--", *ROOTS)
    paths += git(checkout, "ls-files", "--others", "--exclude-standard", "-z", "--", *ROOTS)
    overlays = {}
    for name in sorted(set(os.fsdecode(path) for path in paths.split(b"\0") if path)):
        if not is_input(name):
            continue
        original = checkout / name
        target = source / name
        if original.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(original, target)
            overlays[name] = file_info(target)
        else:
            target.unlink()
            overlays[name] = None
    manifest = {p.relative_to(source).as_posix(): file_info(p)
                for p in sorted(source.rglob("*")) if p.is_file()}
    return revision, overlays, manifest


def version(*args):
    result = subprocess.check_output(args, stderr=subprocess.STDOUT, text=True)
    return result.splitlines()[0]


def toolchain():
    gbdk = Path(os.environ.get("GBDK_HOME", str(
        Path.home() / "Library/Application Support/modretro-chromatic/toolchain/.local/gbdk"
    )))
    return {
        "platform": platform.platform(),
        "make": version("make", "--version"),
        "node": json.loads(version("node", "-p", "JSON.stringify(process.versions)")),
        "python": version("python3", "--version"),
        "sdcc": version(str(gbdk / "bin/sdcc"), "--version"),
        "gbdk_binary_hashes": {
            binary: file_info(gbdk / "bin" / binary)
            for binary in ("lcc", "sdcc", "sdasgb", "sdldgb", "makebin")
        },
    }


def collect_gate_reports(build, log, staged, rom_sha256):
    for name, relative in REPORTS.items():
        report = (build / relative).read_bytes()
        verify.require(not any(prefix in report for prefix in (b"/Users/", b"/private/", b"file://")),
                       f"Private paths found in {relative}")
        (staged / name).write_bytes(report)
    playtest = verify.load(staged / "qualification.json")
    codex = verify.load(staged / "codex-qualification.json")
    lines = [line for line in log.read_text(encoding="utf-8").splitlines() if HIGHLIGHTS.match(line)]
    for expected in (f"PASS {len(playtest['suites'])} suites",
                     f"PASS embedded cartridge {rom_sha256}",
                     f"PASS {len(codex['checks'])} Codex checks, {rom_sha256}"):
        verify.require(expected in lines, f"Missing gate log result {expected}")
    (staged / "gate-highlights.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def stage(checkout, scratch, gate_log, rom_sha256):
    build = checkout / OUTPUTS
    verify.check_hash(build / "undertaking.gbc", rom_sha256)
    started = datetime.now(timezone.utc)
    source = scratch / "source"
    source.mkdir()
    staged = scratch / "evidence"
    staged.mkdir()
    revision, overlays, manifest = snapshot_inputs(checkout, source)
    write_json(staged / "source-manifest.json", manifest)
    sdk = toolchain()
    expected = {name: file_info(build / name) for name in PRODUCTS}

    with (scratch / "build.log").open("xb") as log:
        subprocess.run(COMMAND, cwd=source, stdout=log, stderr=subprocess.STDOUT, check=True)

    receipt_products = {}
    for name, qualified in expected.items():
        clean = file_info(source / OUTPUTS / name)
        verify.require(file_info(build / name) == qualified, f"Qualified build changed for {name}")
        verify.require(clean == qualified, f"Clean and qualified builds differ for {name}")
        receipt_products[name] = {"clean": clean, "candidate": qualified, "match": True}
    receipt = {
        "base_revision": revision,
        "baseline_source_roots": ROOTS,
        "excluded_from_archive": ["mine/build"],
        "working_tree_overlays": overlays,
        "source_manifest": {"name": "source-manifest.json", "file_count": len(manifest),
                            "sha256": verify.digest(staged / "source-manifest.json")},
        "started_at": started.isoformat(),
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "toolchain": sdk,
        "command": COMMAND,
        "comparison": "SHA-256 and byte count against the completed qualification build",
        "products": receipt_products,
        "all_products_match": True,
    }
    write_json(staged / "clean-rebuild.json", receipt)
    collect_gate_reports(build, gate_log, staged, rom_sha256)
    shutil.copy2(Path(verify.__file__), staged / "verify.py")
    subprocess.run((sys.executable, str(staged / "verify.py"), "--checkout", str(checkout), "check"),
                   check=True)
    print(f"Verified replacement evidence staged at {staged}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scratch", type=Path, help="existing empty scratch directory")
    parser.add_argument("--checkout", type=Path, default=Path.cwd())
    parser.add_argument("--gate-log", type=Path, required=True)
    parser.add_argument("--rom-sha256", required=True, help="expected full hash of the qualified ROM")
    args = parser.parse_args()
    try:
        stage(args.checkout.resolve(), args.scratch.resolve(), args.gate_log, args.rom_sha256)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Evidence refresh failed. {error}\n")


if __name__ == "__main__":
    main()
