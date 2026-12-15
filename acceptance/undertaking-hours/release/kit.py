#!/usr/bin/env python3
"""Build or verify the self-contained House of Hours playtest from its signed visits."""

import argparse
from contextlib import redirect_stdout
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, BadZipFile, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
HOURS = HERE.parent
ROOT = HOURS.parents[1]
sys.path[:0] = [str(HOURS / "journeys"), str(HOURS / "fieldbook")]
import archive
import build
from visits import make_manifest

MASTER = HOURS / "journeys/journals.zip"
PLAYER = "Undertaking.html"
GUIDE = "START-HERE.html"
ROM = "undertaking.gbc"
SYMBOLS = "undertaking.noi"
SUMS = "SHA256SUMS"


def digest(data):
    return sha256(data).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def hashes(files):
    return "".join(f"{digest(data)}  {name}\n" for name, data in sorted(files.items())).encode()


def kit_name(identity):
    return "Undertaking-Hours-" + identity[:8] + ".zip"


def zip_content(files):
    """Normalise order, timestamps and modes so no workstation paths enter the kit."""
    buf = BytesIO()
    with ZipFile(buf, "w") as output:
        for name, data in sorted(files.items()):
            entry = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            output.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    return buf.getvalue()


def inputs(linked, evidence):
    payload = {name: (linked / name).read_bytes() for name in (ROM, SYMBOLS, PLAYER)}
    identity = digest(payload[ROM])
    with TemporaryDirectory(prefix="undertaking-kit-") as work:
        temp = Path(work)
        routes = temp / "routes"
        genealogy = archive.restore(evidence, routes)
        require(genealogy["rom_sha256"] == identity, "Journeys use a different ROM")
        require(
            genealogy["symbols_sha256"] == digest(payload[SYMBOLS]), "Journeys use different linker symbols"
        )
        manifest = make_manifest(routes)
        with redirect_stdout(StringIO()):
            build.build(linked / ROM, manifest, temp / GUIDE)
        payload[GUIDE] = (temp / GUIDE).read_bytes()
        for entry in json.loads(manifest.read_text(encoding="utf-8"))["visits"]:
            path = f"journals/undertaking-{entry['id']}.sav"
            payload[path] = (routes / entry["save"]).read_bytes()

    licence = (ROOT / "SignalLostResearchStation/build/web/js/README.md").read_bytes()
    require(licence in payload[PLAYER], "The emulator notice is missing")
    payload["binjgb-LICENSE.txt"] = b"Copyright (c) 2016 Ben Smith\n\n" + licence
    instructions = (HERE / "quick-start.txt").read_text(encoding="utf-8").replace("{ROM_SHA256}", identity)
    payload["START-HERE.txt"] = instructions.encode("utf-8")
    return payload, identity


def assemble(linked, evidence, output):
    require(
        not output.is_symlink()
        and (not output.exists() or (output.is_dir() and not any(output.iterdir()))),
        f"Choose a new or empty output directory: {output}",
    )
    files, identity = inputs(linked, evidence)
    name = kit_name(identity)
    packed = zip_content(dict(files, SHA256SUMS=hashes(files)))
    files[name] = packed
    files[SUMS] = hashes(files)
    for key, data in files.items():
        (output / key).parent.mkdir(parents=True, exist_ok=True)
        (output / key).write_bytes(data)


def verify(folder, evidence):
    # The same generator derives checks from the validated native traces and
    # the packed player. Verification uses no compiler, browser or emulator.
    files, identity = inputs(folder, evidence)
    name = kit_name(identity)
    packed = (folder / name).read_bytes()
    contents = dict(files, SHA256SUMS=hashes(files))
    with ZipFile(BytesIO(packed)) as bundle:
        require(sorted(bundle.namelist()) == sorted(contents), "Missing or unexpected archive member")
        for key, expected in contents.items():
            member = bundle.getinfo(key)
            require(
                member.file_size == len(expected) and bundle.read(member) == expected,
                f"Archive member differs: {key}",
            )
    files[name] = packed
    require((folder / SUMS).read_bytes() == hashes(files), "Checksum list does not match the kit")
    for key, expected in files.items():
        require(
            not (folder / key).is_symlink() and (folder / key).read_bytes() == expected,
            f"Standalone artifact differs: {key}",
        )
    print(f"Verified {name} with {len(contents)} members and {len(files) - 7} portable journals")
    print(f"Cartridge {identity}")
    print(f"Offline player {digest(files[PLAYER])}")
    print(f"Field book {digest(files[GUIDE])}")
    print(f"Kit {digest(packed)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE, help="Package folder to verify or build")
    parser.add_argument(
        "--from-build",
        type=Path,
        metavar="CAMPAIGN_HOURS",
        help="Assemble into a new or empty --out, then verify",
    )
    parser.add_argument("--journeys", type=Path, default=MASTER)
    args = parser.parse_args()
    try:
        if args.from_build:
            assemble(args.from_build, args.journeys, args.out)
        verify(args.out, args.journeys)
    except (OSError, ValueError, BadZipFile, KeyError) as error:
        parser.exit(1, f"Kit check failed: {error}\n")


if __name__ == "__main__":
    main()
