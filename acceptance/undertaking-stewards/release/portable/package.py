#!/usr/bin/env python3
"""Package Build 002 controller tests from the checkout and the qualified build."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
from stat import S_IFREG
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
ARCHIVE_ROOT = "Undertaking-Developer-Tests"
STAGE = "mine/build/campaign-hours"
STAGE_FILES = (
    "undertaking.gbc", "undertaking.noi", "Undertaking.html", "link.json",
    "codex.json", "face.h", "menu/reader.json",
)
RELEASE = "acceptance/undertaking-edition/release"
SIGNED = {
    "Undertaking-Build-001-7ff2f4da.zip": "d177b057f81d5b6b48f8e4b070360c38aa831f2a846c963b76fed058e50e024e",
    "undertaking.gbc": "7ff2f4da26597593316c11bb064f44ec0e46ab8bc1adb4a04a95c0a17f90ce8c",
    "undertaking.noi": "953f637e5cca57edc0672854da81d49cc3f8a2b0b2e3a05e3c7deb6b02b473ef",
}
PRACTICE = (
    "Undertaking/Practice/01-Nine-Bells.sav",
    "Undertaking/Practice/07-Red-Abbey.sav",
)
TEXT = {
    ".c", ".css", ".def", ".h", ".html", ".inc", ".js", ".json", ".md",
    ".mjs", ".noi", ".pad", ".py", ".tsv", ".txt",
}
MACHINE_PATHS = (b"/Users/", b"/home/", b"/private/tmp/", b"/var/folders/")


def safe_path(name):
    path = PurePosixPath(name)
    if (not path.parts or str(path) != name or path.is_absolute() or
            any(part in (".", "..") for part in path.parts) or
            any(char in name for char in "\\:\r\n\0")):
        raise ValueError(f"Unsafe archive path {name!r}")
    return path


def read_file(root, name):
    safe_path(name)
    path = root / name
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"Expected a regular file at {path}")
    return path.read_bytes()


def check_hash(data, expected, label):
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"SHA-256 mismatch for {label}")


def add(files, name, data):
    path = safe_path(name)
    if name in files:
        raise ValueError(f"Duplicate archive path {name}")
    if path.suffix in TEXT and any(prefix in data for prefix in MACHINE_PATHS):
        raise ValueError(f"Machine-specific path in {name}")
    files[name] = data


def write_zip(target, files, prefix=""):
    with ZipFile(target, "w") as archive:
        for name, data in sorted(files.items()):
            info = ZipInfo(prefix + name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (S_IFREG | 0o644) << 16
            archive.writestr(info, data, ZIP_DEFLATED, compresslevel=9)


def qualified_build(qa):
    verified = json.loads(read_file(qa, "verification.json"))
    files = {name: read_file(qa, name) for name in STAGE_FILES}
    link = json.loads(files["link.json"])
    if verified["verdict"] != "pass" or link["verdict"] != "pass":
        raise ValueError("Expected a qualified cartridge")
    for name, key in (("undertaking.gbc", "rom_sha256"),
                      ("undertaking.noi", "symbols_sha256"),
                      ("Undertaking.html", "html_sha256")):
        check_hash(files[name], verified[key], name)
        if key != "html_sha256" and link[key] != verified[key]:
            raise ValueError(f"The linker and verifier disagree on {name}")
    return files, verified["rom_sha256"]


def include_signed_comparison(files):
    # Preserve the two public saves the legacy checks actually open. The
    # original kit digest is checked before taking its exact save bytes.
    for name, expected in SIGNED.items():
        data = read_file(ROOT, f"{RELEASE}/{name}")
        check_hash(data, expected, name)
        if name.endswith(".zip"):
            with ZipFile(BytesIO(data)) as original:
                saves = {member: original.read(member) for member in PRACTICE}
            sliced = BytesIO()
            write_zip(sliced, saves)
            data = sliced.getvalue()
        add(files, f"{RELEASE}/{name}", data)


def assemble(qa, output):
    files = {}
    for name in read_file(HERE, "files.txt").decode().splitlines():
        if name and not name.startswith("#"):
            add(files, name, read_file(ROOT, name))
    for name in ("README.md", "BINJGB-LICENSE.txt", "run.py"):
        add(files, name, read_file(HERE, name))
    build, rom = qualified_build(qa)
    for name, data in build.items():
        add(files, f"{STAGE}/{name}", data)
    include_signed_comparison(files)
    checksums = "".join(f"{sha256(data).hexdigest()}  {name}\n" for name, data in sorted(files.items()))
    add(files, "SHA256SUMS", checksums.encode("ascii"))

    output.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=output.parent, delete=False) as draft:
        temp = Path(draft.name)
    try:
        prefix = ARCHIVE_ROOT + "/"
        write_zip(temp, files, prefix)
        with ZipFile(temp) as archive:
            if archive.namelist() != [prefix + name for name in sorted(files)]:
                raise ValueError("Unexpected archive contents")
            for name, data in files.items():
                if archive.read(prefix + name) != data:
                    raise ValueError(f"Archive verification failed for {name}")
        temp.replace(output)
    finally:
        temp.unlink(missing_ok=True)
    print(f"{output} ({len(files)} files, ROM {rom})")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--qa", required=True, type=Path, help="Qualified build output directory")
    parser.add_argument("--output", required=True, type=Path, help="Destination ZIP")
    args = parser.parse_args()
    assemble(args.qa.resolve(), args.output.resolve())


if __name__ == "__main__":
    main()
