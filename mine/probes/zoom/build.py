#!/usr/bin/env python3
"""Build the capacity ROM from frozen Undertaking source into an isolated output."""

import argparse
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SOURCE = Path(__file__).resolve().parent
BASIS = "c450efc3dce16ba1a8fb74aa28d7a9facced8652"
DEFAULT_OUT = ROOT / "acceptance/undertaking-zoom/capacity"
DEFAULT_GBDK = Path.home() / "Library/Application Support/modretro-chromatic/toolchain/.local/gbdk"
BANKS = (
    (), ("art_assets", "hud", "render"), ("ui",),
    ("sim_combat", "sim_freight", "sim_research"), ("title", "title_art"),
    ("book",), ("settlement", "settlement_art", "wildlife"), ("projection",),
)


def run(args, cwd):
    subprocess.run([str(arg) for arg in args], cwd=cwd, check=True)


def build(output, gbdk):
    output.mkdir(parents=True, exist_ok=True)
    lcc = gbdk / "bin/lcc"
    with tempfile.TemporaryDirectory(prefix="ono-040-") as work:
        build_dir = Path(work)
        tree = subprocess.check_output(["git", "archive", BASIS, "mine/src"], cwd=ROOT)
        subprocess.run(["tar", "-x"], input=tree, cwd=build_dir, check=True)
        source_dir = build_dir / "mine/src"
        for name in ("main.c", "projection.c", "probe.h"):
            (source_dir / name).write_bytes((SOURCE / name).read_bytes())
        run(["python3", SOURCE / "patterns.py", source_dir / "patterns.inc"], build_dir)
        objects = []
        (build_dir / "obj").mkdir()
        for source in sorted(source_dir.glob("*.c")):
            bank = next((index for index, members in enumerate(BANKS) if source.stem in members), 0)
            target = f"obj/{source.stem}.o"
            flags = [f"-Wf-bo{bank}"] if bank else []
            local_source = source.relative_to(build_dir)
            run([lcc, "-DMINE_BANKED_ROM", *flags, "-Imine/src", "-c", "-o", target, local_source], build_dir)
            objects.append(target)
        run([lcc, "-Wl-m", "-Wl-j", "-Wm-yC", "-Wm-ynONOZOOMCAP", "-Wm-yt0x19",
             "-Wm-yo8", "-o", "zoom-capacity.gbc", *objects], build_dir)
        for suffix in ("gbc", "noi", "map"):
            filename = f"zoom-capacity.{suffix}"
            (output / filename).write_bytes((build_dir / filename).read_bytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--gbdk", type=Path, default=Path(os.environ.get("GBDK_HOME", DEFAULT_GBDK)))
    cli = parser.parse_args()
    build(cli.out.resolve(), cli.gbdk.resolve())
