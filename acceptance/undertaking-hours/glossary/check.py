#!/usr/bin/env python3
"""Build isolated Codex fixtures and verify native ROM object budgets."""
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
MINE = ROOT / "mine"
HOURS = MINE / "campaign/hours"
HERE = Path(__file__).resolve().parent
OWNED = ("glossary", "glossary_estate", "glossary_studies")
LINKED = ("science", "research", "talents", "tactics", "cases", "standing", "relics", "treasury")
FLAGS = ("-DMINE_HOURS", "-DMINE_TRIAL", "-DMINE_HOUSE", "-DMINE_CAMPAIGN")


def run(*args, **options):
    subprocess.run(args, cwd=MINE, check=True, **options)


def main():
    with tempfile.TemporaryDirectory(prefix="hours-codex-") as workdir:
        work = Path(workdir)
        run("node", "house/art/export.mjs", work)
        fixtures = []
        for cycle in ("bell", "stag", "moth", "petitions"):
            out = work / f"{cycle}.c"
            run("node", "campaign/hours/docket.mjs", "--story", cycle, out)
            fixtures.append(out)

        includes = ("-Isrc", "-Icampaign", "-Icampaign/hours", "-Ihouse", f"-I{work}")
        host = work / "check"
        strip = "-Wl,-dead_strip" if sys.platform == "darwin" else "-Wl,--gc-sections"
        run(os.environ.get("CC", "cc"), "-std=c99", "-Os", "-ffunction-sections",
            "-fdata-sections", strip, *FLAGS, *includes,
            HERE / "check.c", *(HOURS / f"{name}.c" for name in OWNED + LINKED),
            *fixtures, "-o", host)
        run(host)
        if os.environ.get("HOURS_HOST_ONLY") == "1":
            print("Native glossary object budget check skipped in host-only mode.")
            return

        default = (Path.home() / "Library/Application Support/modretro-chromatic/"
                   "toolchain/.local/gbdk/bin/lcc")
        lcc = Path(os.environ.get("LCC", default))
        for bank, name in enumerate(OWNED, 70):
            obj = work / f"{name}.o"
            run(lcc, "-DMINE_BANKED_ROM", *FLAGS, *includes, f"-Wf-bo{bank}",
                "-c", "-o", obj, HOURS / f"{name}.c")
            address = re.search(rf"^A _CODE_{bank} size ([0-9A-F]+)", obj.read_text(), re.M)
            size = int(address[1], 16)
            assert 0 < size <= 15500, (name, size)
            print(f"{name}.c: {size:,} bytes in assigned ROM bank")


if __name__ == "__main__":
    main()
