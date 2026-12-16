#!/usr/bin/env python3
"""Build the crew and simulation fixtures in an isolated directory."""

from pathlib import Path
import os
import shlex
from subprocess import run
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
MINE = HERE.parents[2] / "mine"
CC = shlex.split(os.getenv("CC", "cc"))
OPTIONS = ["-Wall", "-Wextra", "-Werror", "-DMINE_HOURS",
           "-I", MINE / "src", "-I", MINE / "campaign", "-I", MINE / "campaign/menu"]
LINK = "-Wl,-dead_strip" if sys.platform == "darwin" else "-Wl,--gc-sections"


def check():
    with TemporaryDirectory(prefix="undertaking-crew-") as tmp:
        out = Path(tmp)
        run(["node", MINE / "campaign/menu/voices-index.mjs", out / "voices_gen.h"], check=True)
        run([*CC, "-std=c11", *OPTIONS, "-I", out, HERE.parent / "voices/lines/selector-test.c",
             "-o", out / "speech"], check=True)
        run([out / "speech"], check=True)
        field = "fsm world world_ore world_sites placement sim sim_combat sim_freight".split()
        hours = "beasts crews engineering geology".split()
        run([*CC, "-std=c99", "-pedantic", *OPTIONS, "-ffunction-sections", "-fdata-sections", LINK,
             "-DMINE_CAMPAIGN", "-DMINE_HOUSE", "-DMINE_HOST", "-I", MINE / "house",
             "-I", MINE / "campaign/hours",
             *(MINE / f"src/{name}.c" for name in field),
             *(MINE / f"campaign/hours/{name}.c" for name in hours),
             HERE / "simulation/response.c", "-o", out / "response"], check=True)
        run([out / "response"], check=True)


if __name__ == "__main__":
    check()
