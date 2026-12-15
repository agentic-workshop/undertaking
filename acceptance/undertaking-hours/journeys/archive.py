#!/usr/bin/env python3
"""Pack, verify, or restore the signed House of Hours controller evidence."""

from argparse import ArgumentParser
from binascii import crc_hqx
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile, ZipInfo


NAME = re.compile(r"[a-z0-9][a-z0-9_-]*")
HASH = re.compile(r"[0-9a-f]{64}")
ENDINGS = (None, "Warden", "Usurper", "Ascendant", "Empty Chair")
PAD_KEYS = {"a", "b", "up", "down", "left", "right", "start", "select"}
INDEX = "index.json"
PNG_SIGNATURE = bytes.fromhex("89504e470d0a1a0a")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def matches(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def parse_trace(data, stage):
    def unique_keys(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), f"{stage}: duplicate trace key")
        return obj

    trace = json.loads(data, object_pairs_hook=unique_keys)
    require(isinstance(trace, dict), f"{stage}: trace must be an object")
    frames = trace.get("frames")
    hold = trace.get("hold_frames")
    require(
        type(frames) is int and frames > 0 and type(hold) is int and hold > 0,
        f"{stage}: invalid frame count or default hold",
    )
    pad = trace.get("pad")
    require(isinstance(pad, list), f"{stage}: invalid controller log")
    previous = 0
    for event in pad:
        require(isinstance(event, list) and len(event) in (2, 3), f"{stage}: invalid controller event")
        frame, key, *duration = event
        require(
            type(frame) is int
            and previous <= frame < frames
            and isinstance(key, str)
            and key in PAD_KEYS
            and all(type(n) is int and n > 0 for n in duration),
            f"{stage}: invalid controller event {event!r}",
        )
        previous = frame
    captures = trace.get("captures")
    require(isinstance(captures, dict) and captures, f"{stage}: missing captures")
    for name, capture in captures.items():
        require(matches(NAME, name) and isinstance(capture, dict), f"{stage}: invalid capture")
        frame = capture.get("frame")
        require(
            type(frame) is int and 0 <= frame <= frames and matches(HASH, capture.get("sha256")),
            f"{stage}/{name}.png: invalid capture frame or hash",
        )
    final = trace.get("final")
    require(
        isinstance(final, dict) and type(final.get("shift")) is int and final["shift"] >= 0,
        f"{stage}: missing final shift",
    )
    ending = final.get("ending")
    require(
        type(ending) is int
        and 0 <= ending < len(ENDINGS)
        and "ending" in trace
        and trace["ending"] == ENDINGS[ending],
        f"{stage}: inconsistent ending",
    )
    if ending:
        require(
            captures.get("ending", {}).get("page") == "END"
            and captures.get("score", {}).get("page") == "SCORE",
            f"{stage}: missing native ending or score capture",
        )
    return trace


def journal_records(book, stage):
    """Check both v7 slots using the cartridge's journal header and CRC."""
    require(len(book) == 8192, f"{stage}/book.sav: expected 8192 bytes")
    records = []
    for number in (0, 1):
        start = number * 4096
        header = book[start + 4080 : start + 4093]
        if header[:2] != b"UT":
            continue
        version, sequence, mate = header[2:5]
        size = int.from_bytes(header[10:12], "little")
        require(
            version == 7
            and sequence ^ mate == 255
            and header[9] == 124
            and 0 < header[12] < 8
            and 0 < size <= 4080,
            f"{stage}/book.sav: invalid v7 header in slot {number}",
        )
        body = book[start : start + size]
        crc = crc_hqx(header[7:13], crc_hqx(body, 65535) ^ sequence ^ version)
        require(
            crc == int.from_bytes(header[5:7], "little"), f"{stage}/book.sav: invalid CRC in slot {number}"
        )
        records.append(
            dict(
                number=number,
                turn=int.from_bytes(header[7:9], "little"),
                size=size,
                sha256=digest(body + header),
                version=version,
            )
        )
    require(records, f"{stage}/book.sav: no signed v7 slots")
    return records


def check_graph(stages):
    require("deed" in stages and stages["deed"]["parent"] is None, "Missing root stage deed")
    finished = {"deed"}
    for stage, item in stages.items():
        parent = item["parent"]
        if stage == "deed":
            require(item["source_sha256"] is None, "deed: root has a source journal")
            continue
        require(isinstance(parent, str) and parent in stages, f"{stage}: missing parent stage")
        require(stages[parent]["ending"] is None, f"{stage}: parent is a terminal stage")
        require(
            item["source_sha256"] == stages[parent]["battery_sha256"],
            f"{stage}: source journal differs from {parent}/book.sav",
        )
    for stage in stages:
        chain = set()
        while stage not in finished:
            require(stage not in chain, f"{stage}: parent cycle")
            chain.add(stage)
            stage = stages[stage]["parent"]
        finished.update(chain)
    found = {item["ending"] for item in stages.values()}
    require(set(ENDINGS[1:]) <= found, "The evidence must contain all four endings")


def collect(stages, read):
    files, index, identities = {}, {}, set()
    for stage in sorted(stages):
        require(matches(NAME, stage), f"Invalid stage name {stage!r}")
        trace_path, book_path = f"{stage}/trace.json", f"{stage}/book.sav"
        files[trace_path] = read(trace_path)
        trace = parse_trace(files[trace_path], stage)
        identity = trace.get("rom_sha256"), trace.get("symbols_sha256")
        require(all(matches(HASH, item) for item in identity), f"{stage}: missing ROM or symbol hash")
        identities.add(identity)
        require("parent" in trace and "source_sha256" in trace, f"{stage}: missing parent provenance")
        book = files[book_path] = read(book_path)
        records = journal_records(book, stage)
        require(trace.get("battery_sha256") == digest(book), f"{book_path}: SHA-256 mismatch")
        require(trace.get("journal_records") == records, f"{book_path}: trace does not claim every slot")
        captures = {}
        for name, capture in trace["captures"].items():
            path = f"{stage}/{name}.png"
            png = files[path] = read(path)
            require(
                png.startswith(PNG_SIGNATURE) and digest(png) == capture["sha256"],
                f"{path}: invalid PNG or SHA-256 mismatch",
            )
            captures[name] = capture["sha256"]
        index[stage] = dict(
            parent=trace["parent"],
            last_shift=trace["final"]["shift"],
            ending=trace["ending"],
            inputs=len(trace["pad"]),
            frames=trace["frames"],
            source_sha256=trace["source_sha256"],
            battery_sha256=trace["battery_sha256"],
            trace_sha256=digest(files[trace_path]),
            captures=captures,
        )
    require(len(identities) == 1, "Expected one linked ROM and symbols identity across all stages")
    check_graph(index)
    rom, symbols = identities.pop()
    summary = dict(
        format_version=1,
        root="deed",
        rom_sha256=rom,
        symbols_sha256=symbols,
        stage_count=len(index),
        capture_count=sum(len(row["captures"]) for row in index.values()),
        input_count=sum(row["inputs"] for row in index.values()),
        frame_count=sum(row["frames"] for row in index.values()),
        stages=index,
    )
    files[INDEX] = (json.dumps(summary, indent=2, sort_keys=True) + "\n").encode("utf-8")
    return files, summary


def pack(source, target):
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    root = os.open(source, directory_flags)
    try:
        stages = []
        with os.scandir(root) as entries:
            for child in entries:
                require(not child.is_symlink(), f"{child.name}: symlink in route directory")
                if child.is_dir(follow_symlinks=False):
                    stages.append(child.name)

        def read(name):
            stage, filename = name.split("/")
            folder = os.open(stage, directory_flags, dir_fd=root)
            try:
                fd = os.open(filename, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder)
                with os.fdopen(fd, "rb") as stream:
                    require(stat.S_ISREG(os.fstat(fd).st_mode), f"{name}: expected a regular file")
                    return stream.read()
            finally:
                os.close(folder)

        files, summary = collect(stages, read)
    finally:
        os.close(root)
    with TemporaryDirectory(dir=target.parent) as work:
        pending = Path(work) / "evidence.zip"
        with ZipFile(pending, "w") as archive:
            for name, data in sorted(files.items()):
                entry = ZipInfo(name)
                entry.create_system = 3
                entry.external_attr = (stat.S_IFREG | 0o644) << 16
                archive.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
        os.link(pending, target)
    return summary


def verify(target):
    with ZipFile(target) as archive:
        names = set()
        stages = []
        for entry in archive.infolist():
            name = entry.orig_filename
            mode = stat.S_IFMT(entry.external_attr >> 16)
            require(mode in (0, stat.S_IFREG), f"{name!r}: expected a regular ZIP member")
            parts = name.split("/")
            require(
                name == INDEX
                or (
                    len(parts) == 2
                    and matches(NAME, parts[0])
                    and (
                        parts[1] in ("trace.json", "book.sav")
                        or (parts[1].endswith(".png") and matches(NAME, parts[1][:-4]))
                    )
                ),
                f"{name!r}: invalid ZIP member path",
            )
            require(name not in names, f"{name!r}: duplicate ZIP member")
            names.add(name)
            if parts[-1] == "trace.json":
                stages.append(parts[0])

        def read(name):
            require(name in names, f"{name}: missing ZIP member")
            if name.endswith("/book.sav"):
                require(archive.getinfo(name).file_size == 8192, f"{name}: expected 8192 bytes")
            return archive.read(name)

        files, summary = collect(stages, read)
        require(names == files.keys(), "Unexpected or missing ZIP members")
        require(read(INDEX) == files[INDEX], "index.json differs from verified stage evidence")
    return files, summary


def restore(target, destination):
    require(
        not destination.is_symlink()
        and (not destination.exists() or (destination.is_dir() and not any(destination.iterdir()))),
        f"{destination}: restore requires an empty directory",
    )
    files, summary = verify(target)
    with TemporaryDirectory(dir=destination.parent) as work:
        pending = Path(work) / "evidence"
        pending.mkdir()
        for stage in summary["stages"]:
            (pending / stage).mkdir()
        for name, data in files.items():
            (pending / name).write_bytes(data)
        pending.rename(destination)
    return summary


def main():
    parser = ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    pack_parser = commands.add_parser("pack", help="create a new deterministic evidence ZIP")
    pack_parser.add_argument("source", type=Path)
    pack_parser.add_argument("archive", type=Path)
    verify_parser = commands.add_parser("verify", help="verify an archive without extracting")
    verify_parser.add_argument("archive", type=Path)
    restore_parser = commands.add_parser("restore", help="verify and restore into an empty directory")
    restore_parser.add_argument("archive", type=Path)
    restore_parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "pack":
            summary = pack(args.source, args.archive)
        elif args.command == "verify":
            _, summary = verify(args.archive)
        else:
            summary = restore(args.archive, args.destination)
    except (BadZipFile, OSError, ValueError, RuntimeError, EOFError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")
    print(
        f"{args.command}: {summary['stage_count']} stages, {summary['capture_count']} captures, "
        f"{summary['input_count']} inputs, {summary['frame_count']} frames"
    )


if __name__ == "__main__":
    main()
