#!/usr/bin/env python3
"""Assemble the editable source for the matching Undertaking Clock Edition PDFs."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


EDITION = "Undertaking-Clock-Edition-Source"
HERE = Path(__file__).resolve().parent
DEFAULT_HOURS = HERE.parent.parent / "undertaking-hours"
TIMESTAMP = (1980, 1, 1, 0, 0, 0)
TEXT_TYPES = {".json", ".md", ".mjs", ".py", ".txt"}
SOURCE_TYPES = TEXT_TYPES | {".png", ".ppm"}
SOURCE_DIRS = (
    "art", "atlas-sittings", "craft-current", "opening", "ore-example",
    "recovery", "scenes", "supplemental", "trade-current", "training", "works",
)
BROWSER_DIR = "output/playwright/journey-manual"
IGNORED_DIRS = {"__pycache__", "book", "node_modules", "output"}
REQUIRED = {
    "art/frontispiece.png", "art/marks.json", "gazetteer.py", "check_manual.py",
    "manual.py", "press.py", "rebind_atlas.py", "validate_atlas.py", "validate_print.py",
}
MAPS = ("atlas-data.json", "city-grid.json", "inquiry-map.json")
VOLUMES = ("first-shift", "gazetteer")
JOURNAL = (
    "companion/journal/chronicle-route-labels.json",
    "companion/journal/chronicle-choices.json",
)
DOCS = {
    "ATLAS.md": HERE / "ATLAS.md",
    "README.md": HERE / "MANUSCRIPT.md",
    "SOURCE.md": HERE / "SOURCE.md",
}
PRESS_HOURS = "H=ROOT/'acceptance'/'undertaking-hours'"
PACKAGED_HOURS = "H=HM/'support'\nif not H.is_dir():\n " + PRESS_HOURS
PATH_COMPONENT = re.compile(r"[a-zA-Z0-9_][a-zA-Z0-9._-]*\Z")
LOCAL_PATH = re.compile(
    rb"file:(?://|/)|(?<![a-zA-Z0-9_/])/(?:Users|home|var|private|tmp|Volumes|opt|etc|mnt|root)/"
    rb"|(?<![a-zA-Z0-9])[A-Za-z]:\\(?:\\|[a-zA-Z0-9_])",
    re.IGNORECASE,
)


def add(sources: dict[str, Path], root: Path, file: Path) -> None:
    relative = file.relative_to(root)
    name = relative.as_posix()
    check_name(name)
    if not stat.S_ISREG(file.lstat().st_mode):
        raise ValueError(f"Source must be a regular file: {name}")
    sources[name] = file


def check_name(name: str) -> None:
    if not all(PATH_COMPONENT.fullmatch(part) and not part.endswith(".") for part in name.split("/")):
        raise ValueError(f"Invalid archive path {name}")


def raise_walk_error(error: OSError) -> None:
    raise error


def collect(root: Path) -> dict[str, Path]:
    sources = {}
    for file in root.iterdir():
        if file.name in DOCS or file.name.startswith("."):
            continue
        if file.suffix in TEXT_TYPES:
            add(sources, root, file)

    for name in SOURCE_DIRS:
        start = root / name
        if start.is_symlink() or not start.is_dir():
            raise ValueError(f"Missing or invalid source directory: {name}")
        for directory, subdirs, files in os.walk(start, onerror=raise_walk_error):
            parent = Path(directory)
            subdirs[:] = [d for d in subdirs if not d.startswith(".") and d not in IGNORED_DIRS]
            for dirname in subdirs:
                if (parent / dirname).is_symlink():
                    raise ValueError(f"Source directory is a symlink: {parent.relative_to(root) / dirname}")
            for filename in files:
                file = parent / filename
                if not filename.startswith(".") and file.suffix in SOURCE_TYPES:
                    add(sources, root, file)

    missing = REQUIRED - sources.keys()
    if missing:
        raise ValueError(f"Missing source files: {', '.join(sorted(missing))}")
    return sources


def json_file(path: Path):
    return json.loads(path.read_bytes())


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_references(source: Path, book: Path, rom_hash: str) -> tuple[str, set[str]]:
    checksums = {}
    refs = set()
    for volume in VOLUMES:
        name = f"{volume}.pdf"
        checksum = sha(book / name)
        check = json_file(book / f"{volume}-check.json")
        if check["sha256"] != checksum:
            raise ValueError(f"Validation report differs from the current {name}")
        checksums[volume] = checksum
        layout = json_file(book / f"{volume}.json")
        refs.update(ref for page in layout["pictures"].values() for ref, *_ in page)

    guide = json_file(book / "manual-usage-check.json")
    atlas = json_file(book / "gazetteer-journeys.json")
    if guide["rom_sha256"] != rom_hash or atlas["rom_sha256"] != rom_hash:
        raise ValueError("The Guide or Atlas was built for another cartridge")
    if guide["pdf_sha256"] != checksums["first-shift"]:
        raise ValueError("The Guide usage report differs from the current PDF")
    for picture in MAPS:
        if json_file(source / picture)["atlasROM_SHA256"] != rom_hash:
            raise ValueError(f"Map accompanies another cartridge: {picture}")
    return "".join(f"{checksum}  book/{volume}.pdf\n" for volume, checksum in checksums.items()), refs


def fixture_files(root: Path, hours: Path, refs: set[str]) -> dict[str, Path]:
    browser = root / BROWSER_DIR
    for directory in (browser, browser.parent, browser.parent.parent):
        if directory.is_symlink() or not directory.is_dir():
            raise ValueError(f"Missing or invalid capture directory: {directory.relative_to(root)}")
    fixtures = {}
    for ref in sorted(refs):
        if ref.startswith("#"):
            add(fixtures, root, browser / f"{ref[1:]}.png")

    support = {}
    external_images = {f"{ref[1:]}.png" for ref in refs if ref.startswith("+")}
    for name in sorted(set(JOURNAL) | external_images):
        check_name(name)
        add(support, hours, hours / name)
    fixtures.update((f"support/{name}", path) for name, path in support.items())
    return fixtures


def verify_journeys(source: Path, rom_hash: str, files: dict[str, Path]) -> None:
    for entry in json_file(source / "album-final.json"):
        trace_name = f"scenes/{entry['id']}/trace.json"
        trace = json_file(files[trace_name])
        if trace["rom_sha256"] != rom_hash:
            raise ValueError(f"Recorded journey accompanies another cartridge: {trace_name}")
        for capture, expected in trace["captures"].items():
            frame_name = f"scenes/{entry['id']}/{capture}.png"
            if sha(files[frame_name]) != expected["sha256"]:
                raise ValueError(f"Capture differs from its native trace: {frame_name}")


def read_source(name: str, file: Path) -> bytes:
    contents = file.read_bytes()
    if name == "press.py":
        if PACKAGED_HOURS.encode() not in contents:
            original = PRESS_HOURS.encode()
            if contents.count(original) != 1:
                raise ValueError("Review the press.py journal lookup before packaging")
            contents = contents.replace(original, PACKAGED_HOURS.encode(), 1)
    if file.suffix in TEXT_TYPES and LOCAL_PATH.search(contents):
        raise ValueError(f"Source may contain a machine-local path: {name}")
    return contents


def write_entry(archive: ZipFile, name: str, contents: bytes) -> None:
    info = ZipInfo(f"{EDITION}/{name}", TIMESTAMP)
    info.create_system = 3
    info.external_attr = (stat.S_IFREG | 0o644) << 16
    archive.writestr(info, contents, compress_type=ZIP_DEFLATED, compresslevel=9)


def build(source: Path, book: Path, rom: Path, hours: Path, output: Path, text_out: Path | None) -> int:
    rom_hash = sha(rom)
    pdf_hashes, refs = verify_references(source, book, rom_hash)
    sources = collect(source)
    sources.update(fixture_files(source, hours, refs))
    verify_journeys(source, rom_hash, sources)
    sources.update(DOCS)
    generated = {
        "ROM.sha256": f"{rom_hash}  undertaking.gbc\n".encode("ascii"),
        "PDF.sha256": pdf_hashes.encode("ascii"),
    }
    names = sorted(sources.keys() | generated.keys())
    if len(names) != len({name.lower() for name in names}):
        raise ValueError("Archive contains paths that collide on case-insensitive filesystems")

    output.parent.mkdir(parents=True, exist_ok=True)
    checksums = []
    mirror = {}
    with NamedTemporaryFile(dir=output.parent, prefix=f".{output.name}.", delete=False) as temporary:
        staged = Path(temporary.name)
    try:
        with ZipFile(staged, "w") as archive:
            for name in names:
                contents = generated[name] if name in generated else read_source(name, sources[name])
                write_entry(archive, name, contents)
                checksums.append(f"{hashlib.sha256(contents).hexdigest()}  {name}\n")
                if text_out and Path(name).suffix in TEXT_TYPES and not name.startswith("scenes/"):
                    mirror[name] = contents
            write_entry(archive, "SHA256SUMS", "".join(checksums).encode("ascii"))
        staged.chmod(0o644)
        staged.replace(output)
    finally:
        staged.unlink(missing_ok=True)
    if text_out:
        for name, contents in mirror.items():
            file = text_out / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(contents)
    return len(names)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Clock Edition manuscript directory")
    parser.add_argument("--book", type=Path, help="Reference PDFs and validation, defaults to SOURCE/book")
    parser.add_argument("--rom", type=Path, default=os.environ.get("CLOCK_ROM"), help="Matching cartridge, defaults to CLOCK_ROM")
    parser.add_argument("--hours", type=Path, help="Directory with companion journal tables, defaults to SOURCE/support or the game checkout")
    parser.add_argument("--out", type=Path, required=True, help="Destination ZIP archive")
    parser.add_argument("--text-out", type=Path, help="Optional destination for the human-edited text snapshot")
    args = parser.parse_args()
    if args.out.suffix.lower() != ".zip":
        parser.error("--out must end in .zip")
    if args.rom is None:
        parser.error("set CLOCK_ROM or supply --rom")
    try:
        source = args.source.resolve(strict=True)
        support = source / "support"
        hours = args.hours or (support if support.is_dir() else DEFAULT_HOURS)
        count = build(source, args.book or source / "book", args.rom, hours, args.out, args.text_out)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"source kit: {error}\n")
    print(f"Wrote {count} source files and SHA256SUMS to {args.out}")


if __name__ == "__main__":
    main()
