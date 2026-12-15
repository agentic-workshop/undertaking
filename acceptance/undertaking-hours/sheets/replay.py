#!/usr/bin/env python3
"""Exercise real menu controls and pixels on the signed-deed Hours cartridge."""
import argparse
import json
import os
from pathlib import Path
import sys

MINE = Path(__file__).resolve().parents[3] / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ.setdefault("UNDERTAKING_HOURS", "1")

from playtest import E, ROM, Run, SIZE, digest


def position(run):
    return tuple(run.u(key) for key in ("page", "ref", "tab", "leaf", "cursor"))


def realm_bytes(run):
    base = run.s["_realm"]
    return bytes(run.m[2, base:base + SIZE["Realm"]])


def selected(run, op, ref=None):
    run.highlight("PG_" + op, ref)
    bookmark = position(run)
    run.key("a", op)
    return bookmark


def walk(run, ref):
    assert run.page == "SHEET" and run.u("ref") == ref
    before = realm_bytes(run)
    opened = []
    for tab in range(4):
        run.tab(tab)
        assert f'[{["State", "Work", "Risk", "Orders"][tab]}]' in run.lines()[0]
        for leaf in range(run.u("leaves")):
            run.leaf(leaf)
            links = [(index, arg) for index, (op, arg) in enumerate(run.options())
                     if op == E["PG_MANUAL"]]
            for index, arg in links:
                run.highlight("PG_MANUAL", arg)
                if index != run.u("cursor"):
                    # A second line may consult the same exact article.
                    while run.u("cursor") < index:
                        run.key("down", "SHEET")
                assert run.u("cursor") == index
                bookmark = position(run)
                pixels = run.p.screen.image.tobytes()
                run.key("a", "MANUAL")
                assert run.u("ref") == arg and run.lines()[1]
                opened.append((bookmark, arg, run.lines()[1]))
                run.back("SHEET")
                assert position(run) == bookmark
                assert run.p.screen.image.tobytes() == pixels
                assert realm_bytes(run) == before
    run.tab(0)
    return opened


def assigned_steward(run, owner, ward, workshop):
    """Build the owner-to-steward trail with ordinary signed orders."""
    run.shifts(earn=55)
    run.travel(E["CITY"])
    run.district(0)
    run.act("BUY", E["DISTRICT"])
    assert run.lease(E["DISTRICT"], "owned")
    run.desk()
    run.nav("CANDIDATES")
    run.nav("CANDIDATE", 0)
    run.act("RECRUIT", 0)
    assert run.agent(0, "hired")
    run.desk()
    run.nav("OFFICERS")
    run.nav("OFFICER", 0)
    run.nav("WATCH", 0)
    run.act("ASSIGN", (E["DISTRICT"] << 4) | 1)
    assert run.lease(E["DISTRICT"], "officer") == 1
    run.desk()
    selected(run, "SHEET", owner)
    before = realm_bytes(run)
    owner_row = selected(run, "SHEET", ward)
    ward_row = selected(run, "SHEET", workshop)
    run.capture("held-workshop")
    workshop_row = selected(run, "SHEET", E["SHEET_PERSON"])
    assert run.lines()[1] == "Inez Shaw"
    run.capture("incumbent")
    linked = walk(run, E["SHEET_PERSON"])
    for bookmark in (workshop_row, ward_row, owner_row):
        run.back("SHEET")
        assert position(run) == bookmark
    assert realm_bytes(run) == before
    return linked


def run_replay(folder, rom):
    run = Run(folder, rom=rom)
    try:
        run.launch()
        run.desk()
        owner = E["SHEET_OWNER"]
        house = E["SHEET_HOUSE"]
        ward = E["SHEET_WARD"]
        site = E["SHEET_SITE"]
        crew = E["SHEET_CREW"]
        selected(run, "SHEET", owner)
        starting = realm_bytes(run)
        run.capture("owner")
        linked = walk(run, owner)
        owner_row = selected(run, "SHEET", ward)
        run.capture("ward")
        linked += walk(run, ward)
        ward_row = selected(run, "SHEET", site + E["DISTRICT"])
        run.capture("workshop")
        linked += walk(run, site + E["DISTRICT"])
        run.back("SHEET")
        assert position(run) == ward_row
        run.back("SHEET")
        assert position(run) == owner_row
        owner_row = selected(run, "SHEET", house)
        linked += walk(run, house)
        run.leaf(1)
        house_row = selected(run, "SHEET", site + E["HOME_PIT"])
        run.capture("mine")
        linked += walk(run, site + E["HOME_PIT"])
        run.tab(2)
        run.leaf(1)
        assert run.u("bar") and run.u("scroll") > run.u("first_row")
        run.capture("mine-defences")
        run.tab(0)
        mine_row = selected(run, "SHEET", crew + E["HOME_PIT"])
        run.capture("crew")
        linked += walk(run, crew + E["HOME_PIT"])
        for bookmark in (mine_row, house_row, owner_row):
            run.back("SHEET")
            assert position(run) == bookmark
        assert realm_bytes(run) == starting
        linked += assigned_steward(run, owner, ward, site + E["DISTRICT"])
    finally:
        result, _ = run.stop()
    result["rom_sha256"] = digest(rom)
    result["information_returns"] = linked
    (folder / "sheets.json").write_text(json.dumps(result, indent=2) + "\n")
    print(f"Hours sheets passed {len(linked)} information returns in {len(result['pad'])} presses.")
    assert not result["journal_records"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    options = parser.parse_args()
    run_replay(options.folder, options.rom)
