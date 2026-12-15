#!/usr/bin/env python3
"""Check the House on a built Undertaking House of Hours cartridge."""
import argparse
import json
import os
import sys
from pathlib import Path

MINE = Path(__file__).resolve().parents[3] / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ.setdefault("UNDERTAKING_HOURS", "1")

from playtest import E, ROM, Run, digest


def position(run):
    return tuple(run.u(field) for field in ("page", "ref", "tab", "leaf", "cursor"))


def economy(run):
    return tuple(run.r(field) for field in ("cash", "turn", "receipts", "expenses"))


def branch(run, tab, leaf, page, arg=None, capture=None):
    run.tab(tab)
    run.leaf(leaf)
    run.highlight("PG_" + page, arg)
    before = position(run)
    run.key("a", page)
    if capture:
        run.capture(capture)
    run.back("DESK")
    assert position(run) == before


def replay(folder):
    run = Run(folder)
    try:
        run.launch()
        pit = position(run)
        run.desk()
        assert run.u("art") == E["I_HOURS_SEAL"]
        assert run.u("tabs") == 5 and run.u("leaves") == 2
        assert run.lines()[7].startswith("Here")
        run.capture("house-from-pit")

        before = economy(run)
        branch(run, 0, 0, "MANUAL")
        branch(run, 0, 0, "POST", E["HOME_PIT"])
        branch(run, 1, 0, "CANDIDATES", capture="house-hiring-hall")
        branch(run, 2, 2, "LINES")
        branch(run, 2, 2, "PORT")
        branch(run, 3, 1, "SCIENCE")
        branch(run, 4, 0, "SHEET", E["SHEET_OWNER"])
        branch(run, 4, 0, "CASES")
        branch(run, 4, 1, "GUIDE")
        assert economy(run) == before
        run.key("start", "GUIDE")
        run.back("DESK")
        run.back("MINE")
        assert position(run) == pit

        run.travel(E["CITY"])
        run.check("TOWN")
        town = (position(run), run.u("city"))
        before = economy(run)
        run.desk()
        assert "Saint Orra" in run.lines()[7]
        run.capture("house-from-city")
        branch(run, 2, 2, "TOWN")
        branch(run, 3, 0, "TREASURY")
        branch(run, 4, 0, "FACTIONS")
        assert economy(run) == before
        run.back("TOWN")
        assert (position(run), run.u("city")) == town
    finally:
        result, _ = run.stop()
    result["rom_sha256"] = digest(ROM)
    (folder / "house.json").write_text(json.dumps(result, indent=2) + "\n")
    print(f"House route passed in {result['frames']} frames")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    replay(parser.parse_args().folder)
