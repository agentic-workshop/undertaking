#!/usr/bin/env python3
"""Pack, verify or extract the historical Hours ROMs for qualification."""

import argparse
from hashlib import sha256
from pathlib import Path
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile, ZipInfo


ARCHIVE = Path(__file__).with_name("comparison-roms.zip")
TIMESTAMP = (1980, 1, 1, 0, 0, 0)
MEMBERS = {
    "candidate06/undertaking.gbc": (
        2097152, "dce184ffada2a29cd2bea30495e0737842a6a6066fe505521f3b2684429fe80f",
    ),
    "candidate06/undertaking.noi": (
        53418, "e8ec2dd86ae32741b6be428afd2f2728dadbb4c65042913b1f534a49b878a341",
    ),
    "candidate09/undertaking.gbc": (
        2097152, "2aee0694c6c21b2b1744412b5a5b05eceda72eddf9f735134c61f5a8d5c8d704",
    ),
    "candidate09/undertaking.noi": (
        54175, "f3eac159e1c2c3d9e05f68202c23d448b755218324a9446100e0a56278163770",
    ),
}


def validate(name, data):
    size, digest = MEMBERS[name]
    if len(data) != size or sha256(data).hexdigest() != digest:
        raise ValueError(f"{name} does not match its recorded size and SHA-256")
    return data


def pack(archive, sources):
    files = {}
    for name in MEMBERS:
        candidate, filename = name.split("/")
        files[name] = validate(name, (sources[candidate] / filename).read_bytes())

    with ZipFile(archive, "x") as output:
        for name, data in files.items():
            info = ZipInfo(name, TIMESTAMP)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            output.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)


def read_archive(archive):
    with ZipFile(archive) as source:
        if source.namelist() != list(MEMBERS):
            raise ValueError("archive members do not match the expected names and order")

        files = {}
        for info in source.infolist():
            name = info.filename
            if (info.date_time != TIMESTAMP or info.compress_type != ZIP_DEFLATED
                    or info.file_size != MEMBERS[name][0]):
                raise ValueError(f"{name} has unexpected ZIP metadata")
            files[name] = validate(name, source.read(info))
        return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    verifier = commands.add_parser("verify", help="check the archive against the recorded hashes")
    verifier.add_argument("--archive", type=Path, default=ARCHIVE)
    extractor = commands.add_parser("extract", help="verify and extract to a new directory")
    extractor.add_argument("--archive", type=Path, default=ARCHIVE)
    extractor.add_argument("directory", type=Path)
    builder = commands.add_parser("pack", help="recreate the archive from the exact original files")
    builder.add_argument("--candidate06", type=Path, required=True, help="original Candidate 06 directory")
    builder.add_argument("--candidate09", type=Path, required=True, help="original Candidate 09 directory")
    builder.add_argument("--archive", type=Path, default=ARCHIVE, help="new ZIP file to create")
    args = parser.parse_args()

    try:
        if args.command == "pack":
            pack(args.archive, {"candidate06": args.candidate06, "candidate09": args.candidate09})
        files = read_archive(args.archive)
        if args.command == "extract":
            args.directory.mkdir(parents=True)
            for name, data in files.items():
                path = args.directory / name
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(data)
    except (BadZipFile, OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")

    print(f"Verified {len(files)} files in {args.archive}")
    if args.command == "extract":
        print(f"Extracted to {args.directory}")


if __name__ == "__main__":
    main()
