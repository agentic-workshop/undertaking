#!/usr/bin/env python3
"""Package the numbered Undertaking source and verify a fresh build."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import zipfile
import zlib


ROOT = Path(__file__).resolve().parents[3]
RELEASE = "acceptance/undertaking-edition/release"
NUMBER_MODULE = ROOT / "mine/campaign/hours/build-number.mjs"
BUILD_LABEL = subprocess.check_output([
    "node", "--input-type=module", "-e",
    "console.log((await import(process.argv[1])).BUILD_LABEL)", NUMBER_MODULE.as_uri()
], text=True).strip()
if not re.fullmatch(r"Build [0-9]{3,}", BUILD_LABEL):
    raise ValueError(f"Unrecognised cartridge label {BUILD_LABEL}")
TAG = "Undertaking-" + BUILD_LABEL.replace(" ", "-")
OUTPUT = Path("build/campaign-hours")
TARGETS = ("undertaking.gbc", "undertaking.noi", "link.json", "Undertaking.html")
RUNTIME = "SignalLostResearchStation/build/web/js"
INPUTS = (
    f"{RELEASE}/source.py",
    "acceptance/undertaking-hours/link/verify.py",
    "references/undertaking-zoom-state-machine.md",
    f"{RUNTIME}/README.md",
    f"{RUNTIME}/binjgb.js",
    f"{RUNTIME}/binjgb.wasm",
    "mine/Makefile",
    "mine/assets/glyphs.txt",
    "mine/src/*.c", "mine/src/*.h", "mine/src/*.def",
    "mine/tools/fsm_graph.py",
    "mine/tools/replay/qualify_rom.py",
    "mine/house/*.c", "mine/house/*.h", "mine/house/*.inc", "mine/house/pack.mjs",
    "mine/house/art/*.mjs",
    "mine/campaign/*.c", "mine/campaign/*.h", "mine/campaign/*.inc",
    "mine/campaign/*.mk", "mine/campaign/cartridge.mjs",
    "mine/campaign/player.html", "mine/campaign/player/skyline.mjs",
    "mine/campaign/art/*.mjs", "mine/campaign/art/restored/*.mjs",
    "mine/campaign/codex/*/*.c", "mine/campaign/codex/*/*.h",
    "mine/campaign/codex/*/*.mjs", "mine/campaign/codex/entries/*/*.mjs",
    "mine/campaign/hours/*.c", "mine/campaign/hours/*.h",
    "mine/campaign/hours/*.inc", "mine/campaign/hours/*.mk",
    "mine/campaign/hours/*.mjs", "mine/campaign/hours/stories/*.mjs",
    "mine/campaign/menu/*.c", "mine/campaign/menu/*.h",
    "mine/campaign/menu/*.inc", "mine/campaign/menu/*.mk",
    "mine/campaign/menu/*.py", "mine/campaign/menu/*.mjs",
    "mine/campaign/menu/*.json", "mine/campaign/menu/entries/*.json",
    "mine/campaign/menu/banners/*.mjs",
    "mine/campaign/menu/bestiary/*.json",
    "mine/campaign/mine/*.mjs", "mine/campaign/mine/*.inc",
    "mine/campaign/scenery/*.mjs",
    "mine/campaign/trial/*.inc", "mine/campaign/trial/codex.mjs",
)
EXCLUDED = {
    "mine/campaign/codex/compiler/verify.mjs",
    "mine/src/book.c", "mine/src/title.c", "mine/src/title_art.c",
}
GBDK_DEFAULT = Path.home() / "Library/Application Support/modretro-chromatic/toolchain/.local/gbdk"
WARNING = re.compile(r": warning [0-9]+:")


def fingerprint(path):
    data = path.read_bytes()
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def source_paths(root):
    paths = set()
    for pattern in INPUTS:
        matches = list(root.glob(pattern))
        if not matches:
            raise ValueError(f"Missing source input {pattern}")
        for path in matches:
            name = path.relative_to(root).as_posix()
            if name in EXCLUDED or path.name.endswith(("_test.c", "_test.inc")):
                continue
            if not path.is_file() or path.resolve() != path:
                raise ValueError(f"Expected a regular source file at {path}")
            paths.add(name)
    return sorted(paths)


def source_notes():
    # An extracted archive already has an edition-specific top-level README.
    readme = ROOT / RELEASE / "source.md"
    if not readme.is_file():
        return (ROOT / "README.md").read_bytes()
    text = readme.read_text(encoding="utf-8")
    if BUILD_LABEL != "Build 001":
        text = text.replace("Build 001", BUILD_LABEL)
        companion = ("acceptance/undertaking-stewards/" if BUILD_LABEL == "Build 002" else "acceptance/")
        text = text.replace("in `acceptance/undertaking-edition/` in the full checkout",
                            f"in `{companion}` in the full checkout")
    return text.encode("utf-8")


def package(path):
    payloads = {name: (ROOT / name).read_bytes() for name in source_paths(ROOT)}
    payloads["README.md"] = source_notes()
    payloads["SHA256SUMS"] = "".join(
        f"{sha256(data).hexdigest()}  {name}\n" for name, data in sorted(payloads.items())
    ).encode()
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in sorted(payloads.items()):
            member = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            member.create_system = 3
            member.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(member, data, zipfile.ZIP_DEFLATED, compresslevel=9)


def extract(path, root):
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        names = {member.filename for member in members}
        if len(names) != len(members) or "SHA256SUMS" not in names:
            raise ValueError("Expected unique ZIP members and SHA256SUMS")
        checksums = [line.split("  ", 1) for line in archive.read("SHA256SUMS").decode().splitlines()]
        expected = {name: digest for digest, name in checksums}
        if len(expected) != len(checksums) or names != set(expected) | {"SHA256SUMS"}:
            raise ValueError("SHA256SUMS differs from ZIP contents")
        for member in members:
            name = member.filename
            key = PurePosixPath(name)
            mode = member.external_attr >> 16
            if (key.is_absolute() or ".." in key.parts or "\\" in name
                    or name != key.as_posix() or not stat.S_ISREG(mode)):
                raise ValueError(f"Invalid source member {name!r}")
            data = archive.read(member)
            if name != "SHA256SUMS" and sha256(data).hexdigest() != expected[name]:
                raise ValueError(f"Source checksum mismatch for {name}")
            dest = root / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        if names != set(source_paths(root)) | {"README.md", "SHA256SUMS"}:
            raise ValueError("Archive contains files outside the source allowlist")
    return {**fingerprint(path), "name": path.name, "regular_files": len(members),
            "uncompressed_bytes": sum(member.file_size for member in members),
            "input_checksums_verified": len(expected)}


def run(command, cwd, env):
    # Parallel GNU Make can interrupt a long write to a pipe while reaping
    # compiler processes. Redirect the combined log to a regular file.
    with tempfile.TemporaryFile(mode="w+b", dir=env.get("TMPDIR")) as stream:
        result = subprocess.run(command, cwd=cwd, env=env, stdout=stream, stderr=subprocess.STDOUT)
        stream.seek(0)
        log = stream.read().decode("utf-8", errors="replace")
    if result.returncode:
        raise RuntimeError(f"{command[0]} exited with status {result.returncode}\n"
                           + "\n".join(log.splitlines()[-30:]))
    return log


def warnings(log):
    return sorted(line.strip() for line in log.splitlines() if WARNING.search(line))


def compare_outputs(build, expected):
    results = {}
    for name, reference in expected.items():
        output = build / name
        data = output.read_bytes()
        if data != reference.read_bytes():
            raise ValueError(f"{name} differs from {reference}. Rebuilt SHA-256 {sha256(data).hexdigest()}")
        results[name] = {**fingerprint(output), "byte_identical_to_release": True}
    return results


def pack_player(mine, env):
    return run(["node", "house/pack.mjs", "--campaign", "--hours", "--input",
                str(OUTPUT / "undertaking.gbc"), "--output", str(OUTPUT / "Undertaking.html")], mine, env)


def edit_check(mine, build, command, env, expected, source, old, new, generated, objects, stamp):
    path = mine / source
    original = path.read_bytes()
    if original.count(old) != 1:
        raise ValueError(f"Incremental test expected one edit site in {source}")
    generated = [build / name for name in generated]
    tracked = [build / name for name in (*objects, stamp, "undertaking.gbc", "link.json")]
    before = {p: fingerprint(p) for p in generated}
    before_rom = fingerprint(build / "undertaking.gbc")
    timestamps = {p: p.stat().st_mtime_ns for p in tracked}
    time.sleep(1.1)
    path.write_bytes(original.replace(old, new))
    try:
        output = run(command, mine, env)
        for artifact, timestamp in timestamps.items():
            if artifact.stat().st_mtime_ns <= timestamp:
                raise ValueError(f"{artifact.relative_to(build)} was stale after editing {source}")
        changed = [str(p.relative_to(build)) for p in generated if fingerprint(p) != before[p]]
        if not changed or fingerprint(build / "undertaking.gbc") == before_rom:
            raise ValueError(f"Expected generated data and cartridge bytes to change after editing {source}")
    finally:
        time.sleep(1.1)
        path.write_bytes(original)

    restore = run(command, mine, env)
    if before != {p: fingerprint(p) for p in generated}:
        raise ValueError(f"Generated data differed after restoring {source}")
    pack_player(mine, env)
    return {"source": source, "changed_generated_files": changed,
            "single_make_rebuilt": [str(p.relative_to(build)) for p in tracked],
            "sdcc_warnings": warnings(output), "restore_sdcc_warnings": warnings(restore),
            "restored_outputs": compare_outputs(build, expected)}


def verify(args, scratch, archive, expected):
    root = scratch / "source"
    inventory = extract(archive, root)
    home = scratch / "home"
    home.mkdir()
    temp = scratch / "temp"
    temp.mkdir()
    python = Path(sys.executable)
    # Preserve tool discovery, including a version-managed Node installation.
    env = {"PATH": str(python.parent) + os.pathsep + os.environ.get("PATH", os.defpath),
           "HOME": str(home), "TMPDIR": str(temp), "LC_ALL": "C", "TZ": "UTC",
           "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    mine = root / "mine"
    gbdk = args.gbdk_home.expanduser().resolve()
    command = ["make", f"-j{args.jobs}", "HOURS=1", f"GBDK_HOME={gbdk}",
               f"PYTHON={python.name}", "NODE=node", "campaign-hours-check"]
    build = mine / OUTPUT
    if (mine / "build").exists():
        raise ValueError("Expected a fresh extraction without build outputs")
    sdcc = run([str(gbdk / "bin/sdcc"), "--version"], mine, env).splitlines()[0]
    version = (gbdk / "include/gbdk/version.h").read_text()
    gbdk_version = re.search(r"^#define __GBDK_VERSION\s+(\d+)", version, re.M)
    if not gbdk_version:
        raise ValueError(f"Cannot identify the GBDK release at {gbdk}")
    major, minor_patch = divmod(int(gbdk_version[1]), 100)
    minor, patch = divmod(minor_patch, 10)
    tools = {"gbdk": f"{major}.{minor}.{patch}", "sdcc": sdcc, "python": platform.python_version(),
             "make": run(["make", "--version"], mine, env).splitlines()[0],
             "node": json.loads(run(["node", "-p", "JSON.stringify(process.versions)"], mine, env)),
             "zip_zlib": zlib.ZLIB_RUNTIME_VERSION}

    print("Building the cartridge from the extracted source archive", flush=True)
    log = run(command, mine, env)
    pack_player(mine, env)
    outputs = compare_outputs(build, expected)
    link = json.loads((build / "link.json").read_text())
    proof = {"verdict": "pass", "archive": inventory, "tools": tools, "outputs": outputs,
             "build": {"target": "HOURS=1 campaign-hours-check", "fresh_extraction": True,
                       "pythonpath_unset": "PYTHONPATH" not in env, "sdcc_warnings": warnings(log),
                       "objects_checked": link["objects_checked"],
                       "cross_bank_call_sites": link["cross_bank_call_sites"]}}
    if args.incremental:
        print("Checking build number, menu data and artwork edits independently", flush=True)
        number = int(BUILD_LABEL.split()[-1])
        proof["incremental"] = [
            edit_check(mine, build, command, env, expected, "campaign/hours/build-number.mjs",
                       f"BUILD_NUMBER = {number};".encode(), f"BUILD_NUMBER = {number + 1};".encode(),
                       ("cover.h",), ("cover.o",), "atlas.stamp"),
            edit_check(mine, build, command, env, expected, "campaign/menu/entries/controls.json",
                       b"before you travel", b"before you set out",
                       ("menu/reader.json", "menu/link_0.c"),
                       ("menu/keywords.o", "menu/link_0.o", "hours/glossary.o"), "menu/text.stamp"),
            edit_check(mine, build, command, env, expected, "campaign/menu/bestiary/reliquary.json",
                       b"100820 59163a", b"100820 69363a", ("menu/bestiary.inc",),
                       ("hours/glossary_studies.o",), "menu/bestiary.inc"),
            edit_check(mine, build, command, env, expected, "campaign/menu/voices-lines.mjs",
                       b"Mind the bit.", b"Mind that bit.",
                       ("menu/speech.inc",), ("menu/voices.o", "menu/speech.o"), "menu/voices_gen.h"),
            edit_check(mine, build, command, env, expected, "campaign/hours/portrait-sitters.mjs",
                       b"00000011111000000111121000000000", b"10000011111000000111121000000000",
                       ("hours/portraits_local.inc", "hours/portraits_reach.inc"),
                       ("hours/portraits.o", "hours/portraits_reach.o"), "hours/portraits.stamp"),
            edit_check(mine, build, command, env, expected, "campaign/hours/machines.mjs",
                       b"rect(3,9,3,10,8)", b"rect(3,9,4,10,8)",
                       ("obj/zoom_patterns_a.c", "obj/zoom_patterns_b.c", "obj/zoom_patterns_c.c"),
                       ("obj/zoom_patterns_a.o", "obj/zoom_patterns_b.o", "hours/machinery.o"), "pit.stamp"),
        ]
    return proof


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True, help="release ROM, beside undertaking.noi and link.json")
    parser.add_argument("--player", type=Path, required=True, help="release standalone HTML player")
    parser.add_argument("--out", type=Path, required=True, help="destination for ZIP and build-proof.json")
    parser.add_argument("--archive", type=Path, help="verify an existing trusted source ZIP")
    parser.add_argument("--scratch", type=Path, help="parent directory for an isolated temporary extraction")
    parser.add_argument("--gbdk-home", type=Path, default=os.environ.get("GBDK_HOME") or GBDK_DEFAULT)
    parser.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1))
    parser.add_argument("--incremental", action="store_true", help="also verify menu and portrait edits, then restore")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    rom = args.rom.resolve()
    expected = dict(zip(TARGETS, [rom, rom.with_suffix(".noi"), rom.with_name("link.json"), args.player.resolve()]))
    try:
        for path in expected.values():
            if not path.is_file():
                raise ValueError(f"Missing release input {path}")
        args.out.mkdir(parents=True, exist_ok=True)
        if args.scratch:
            args.scratch.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="undertaking-source-", dir=args.scratch) as directory:
            scratch = Path(directory).resolve()
            archive = args.archive.resolve() if args.archive else scratch / (
                f"{TAG}-{fingerprint(rom)['sha256'][:8]}-source.zip"
            )
            if not args.archive:
                package(archive)
            proof = verify(args, scratch, archive, expected)
            if archive != (args.out / archive.name).resolve():
                shutil.copyfile(archive, args.out / archive.name)
            (args.out / "build-proof.json").write_text(json.dumps(proof, indent=2) + "\n", encoding="utf-8")
        print(f"Verified {archive.name} and wrote {args.out / 'build-proof.json'}")
    except (OSError, RuntimeError, ValueError, zipfile.BadZipFile) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
