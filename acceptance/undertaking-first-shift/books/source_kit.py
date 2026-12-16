#!/usr/bin/env python3
"""Package the editable Undertaking field edition using the Python standard library."""

from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path
import re
import stat
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


EDITION = "Undertaking-Field-Edition"
TIMESTAMP = (1980, 1, 1, 0, 0, 0)
TEXT_TYPES = {".json", ".md", ".mjs", ".py", ".txt"}
SOURCE_TYPES = TEXT_TYPES | {".png", ".ppm"}
SOURCE_DIRS = (
    "art", "atlas-sittings", "craft-current", "opening", "ore-example",
    "recovery", "scenes", "supplemental", "trade-current", "training", "works",
)
# The Atlas loads these browser captures from their original source path.
BROWSER_DIR = "output/playwright/journey-manual"
BROWSER_VIEWS = (
    "browse", "decisions", "library", "one-glass", "sale", "sav-import", "visit",
    "visit-export",
)
# The Guide uses the selected print captures alongside the lesson card.
UNUSED_CAPTURES = {
    "training/browser/book-button-0.png",
    "training/browser/campaign-guide-title-full.png",
    "training/browser/campaign-guide-title.png",
    "training/browser/lesson-guide-05-full.png",
    "training/browser/lesson-guide-05.png",
    "training/browser/lesson-session-controls-05.png",
}
IGNORED_DIRS = {"__pycache__", "book", "node_modules", "output"}
REQUIRED = {
    "ATLAS.md", "README.md", "art/frontispiece.png", "art/marks.json", "gazetteer.py",
    "manual.py", "press.py", "validate_atlas.py", "validate_print.py",
}
PATH_COMPONENT = re.compile(r"[a-zA-Z0-9_][a-zA-Z0-9._-]*\Z")
LOCAL_PATH = re.compile(
    rb"file:(?://|/)|(?<![a-zA-Z0-9_/])/(?:Users|home|var|private|tmp|Volumes|opt|etc|mnt|root)/"
    rb"|(?<![a-zA-Z0-9])[A-Za-z]:\\(?:\\|[a-zA-Z0-9_])",
    re.IGNORECASE,
)


def add(sources: dict[str, Path], root: Path, file: Path) -> None:
    relative = file.relative_to(root)
    name = relative.as_posix()
    if name in UNUSED_CAPTURES:
        return
    if not all(PATH_COMPONENT.fullmatch(part) and not part.endswith(".") for part in relative.parts):
        raise ValueError(f"Invalid archive path {name}")
    if not stat.S_ISREG(file.lstat().st_mode):
        raise ValueError(f"Source must be a regular file: {name}")
    sources[name] = file


def raise_walk_error(error: OSError) -> None:
    raise error


def collect(root: Path) -> dict[str, Path]:
    sources = {}
    for file in root.iterdir():
        if not file.name.startswith(".") and file.suffix in TEXT_TYPES:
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

    browser = root / BROWSER_DIR
    for directory in (browser, browser.parent, browser.parent.parent):
        if directory.is_symlink() or not directory.is_dir():
            raise ValueError(f"Missing or invalid source directory: {directory.relative_to(root)}")
    for stem in BROWSER_VIEWS:
        add(sources, root, browser / f"{stem}.png")

    missing = REQUIRED - sources.keys()
    if missing:
        raise ValueError(f"Missing source files: {', '.join(sorted(missing))}")
    sources.setdefault("SOURCE.md", Path(__file__).resolve().parent / "edition/SOURCE.md")
    normalized = [name.lower() for name in sources]
    if len(normalized) != len(set(normalized)):
        raise ValueError("Archive contains paths that collide on case-insensitive filesystems")
    return sources


def write_entry(archive: ZipFile, name: str, contents: bytes) -> None:
    info = ZipInfo(f"{EDITION}/{name}", TIMESTAMP)
    info.create_system = 3
    info.external_attr = (stat.S_IFREG | 0o644) << 16
    archive.writestr(info, contents, compress_type=ZIP_DEFLATED, compresslevel=9)


def build(source: Path, output: Path) -> int:
    sources = collect(source)
    output.parent.mkdir(parents=True, exist_ok=True)
    checksums = []
    with NamedTemporaryFile(dir=output.parent, prefix=f".{output.name}.", delete=False) as temporary:
        staged = Path(temporary.name)
    try:
        with ZipFile(staged, "w") as archive:
            for name, file in sorted(sources.items()):
                contents = file.read_bytes()
                if file.suffix in TEXT_TYPES and LOCAL_PATH.search(contents):
                    raise ValueError(f"Source may contain a machine-local path: {name}")
                write_entry(archive, name, contents)
                checksums.append(f"{hashlib.sha256(contents).hexdigest()}  {name}\n")
            write_entry(archive, "SHA256SUMS", "".join(checksums).encode("ascii"))
        staged.chmod(0o644)
        staged.replace(output)
    finally:
        staged.unlink(missing_ok=True)
    return len(sources)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Field edition manuscript directory")
    parser.add_argument("--out", type=Path, required=True, help="Destination ZIP archive")
    args = parser.parse_args()
    if args.out.suffix.lower() != ".zip":
        parser.error("--out must end in .zip")
    try:
        count = build(args.source.resolve(strict=True), args.out)
    except (OSError, ValueError) as error:
        parser.exit(1, f"source kit: {error}\n")
    print(f"Wrote {count} source files and SHA256SUMS to {args.out}")


if __name__ == "__main__":
    main()
