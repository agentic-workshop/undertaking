#!/usr/bin/env python3
"""Exercise native page builders with controlled Album assignments.

This is a rendering probe. Direct entry does not establish reachability.
"""
from argparse import ArgumentParser
import json
from pathlib import Path

from sweep import (
    ALIASES, CHECKPOINTS, E, FORM, LIST, MN, PAGES, READING, ROOT, STATION_CELL, WELL_CELL,
    Run, TABLE,
    boot, digest, name, press, read_state, render, restore, settle, snapshot, verify,
)

FIXTURE = {
    "APPROACH": [71], "BAD": [E["SHORT_CASH"], E["NEED_GOODS"], E["BAD_SITE"]],
    "BLOCK": [71], "CANDIDATE": [0, 3, 9, 47], "CASE": [0, 1, 2, 3],
    "APPEAL": [255], "COUNCIL": [5], "CREWS": [0], "FACTION": [0, 4],
    "FREIGHT": [0, 4], "GOOD": list(range(7)), "HOURS_MARKET": [0, 3, 6],
    "LAND": [0, 3], "LINES": [255], "LINK": [0, 33], "MILL": list(range(4)),
    "NOTEBOOK": [0, 3], "OFFICE": [16, 17, 18, 19, 255], "OFFICER": [0, 4, 11],
    "OVERVIEW": [0, WELL_CELL, 71, STATION_CELL, E["TOWN_SIZE"] - 1],
    "PORT": [0, 3, 255], "POST": [0, 5, 255],
    "PRECINCT": [0, 3], "PRIVILEGE": [0, 4, 8], "RECIPES": list(range(7)),
    "RELIC": [0], "REPORT": [0, 5, 8], "RIDE": [0, 115],
    "SHEET": [0, 1, 16, 17], "SOCKET": list(range(4)),
    "TECHNIQUE": [0, 1], "TRAINING": [0, 11], "UPKEEP": [0, 5],
    "WARD": [0, 3], "WATCH": [0, 11], "WAYBILL": [0, 17, 34, 39, 49],
    "WELL": list(range(7)), "STATION": [0],
    "PICK_PIT": [E[f"PG_{page}"] for page in ("MINE", "WORKS", "CREWS", "SUPPLY", "PLANS", "UPKEEP")],
}
CONTROLLED = {
    "BAD", "END", "FREIGHT", "NEWS", "RESTART", "RESTORE", "SCORE", "WOKE",
}
EXCLUDED = {"NONE", "CODEX", "MANUAL", "PRIMER", "HOURS_REVIEW", "LESSON",
            "CLASH", "OATH", "TRACE", "RANGE", "SERVICE", "WILD", "CONFIRM"}


def fixtures(game, page):
    if page == "REGION":
        return sorted({game.r("posts", i) for i in range(E["PLACES"])} | {0, E["ATLAS_SIZE"] - 1})
    return FIXTURE.get(page, [0])


def write_album(game, **kwargs):
    base = game.s["_album"]
    for field, value in kwargs.items():
        offset, size = TABLE["Album"][field]
        for i in range(size):
            game.m[2, base + offset + i] = value >> (i * 8) & 255


def place(game, page, ref, tab, leaf):
    for key in ("offset", "details", "paint", "tab_wave"):
        game.m[2, game.s["_menu_state"] + MN[key]] = 0
    write_album(game, page=page, ref=ref, tab=tab, leaf=leaf, cursor=0, city=71,
                mark=0, ready=0, first=1, depth=0)


def run(game, out, targets):
    original = snapshot(game)
    inspected = 0
    issues = []
    coverage = {}
    art_rows = {}
    witnessed = set()
    for page_id, raw_name in PAGES.items():
        page = ALIASES.get(raw_name, raw_name)
        if page in EXCLUDED or targets and page not in targets:
            continue
        for ref in fixtures(game, page):
            tabs = 1
            tab = 0
            while tab < tabs:
                leaves = 1
                leaf = 0
                while leaf < leaves:
                    restore(game, original)
                    place(game, page_id, ref, tab, leaf)
                    label = (page, ref, tab, leaf)
                    try:
                        settle(game)
                    except RuntimeError as err:
                        issues.append(dict(probe=label, transient=str(err)))
                        break
                    state = read_state(game)
                    if name(game) != page:
                        issues.append(dict(probe=label, transient="Builder left the requested page",
                                           observed=state))
                        break
                    inspected += 1
                    tabs = min(6, max(tabs, state["tabs"]))
                    leaves = min(16, max(leaves, state["leaves"]))
                    coverage.setdefault(page, set()).add((ref, tab, leaf))
                    if state["paint"] in (LIST, READING, FORM):
                        art_rows.setdefault(page, set()).add((state["paint"], tab, state["first_row"]))
                    faults = verify(game, state)
                    if not state["lines"][17] and page not in CONTROLLED:
                        faults.append("Blank footer")
                    for index in range(max(1, state["choices"])):
                        current = read_state(game)
                        if current["leaf"] != leaf:
                            break
                        faults += verify(game, current)
                        if faults:
                            ticket = (page, tab, leaf, tuple(sorted(set(faults))))
                            if ticket not in witnessed:
                                witnessed.add(ticket)
                                screenshot = f"probe-{len(issues)+1:03}-{page.lower()}.png"
                                render(game, out / screenshot)
                                issues.append(dict(probe=label, screenshot=screenshot,
                                                   faults=sorted(set(faults)), observed=current))
                                print(f"PROBE {label}: {sorted(set(faults))}", flush=True)
                            break
                        if current["cursor"] + 1 == state["choices"] or current["paint"] == READING:
                            break
                        press(game, "down")
                    leaf += 1
                tab += 1
    return dict(inspected=inspected, issues=issues,
                coverage={k: sorted(v) for k, v in coverage.items()},
                menu_art_rows={k: sorted(v) for k, v in art_rows.items()},
                excluded=sorted(EXCLUDED), terminal_fixtures=sorted(CONTROLLED))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--checkpoint", choices=CHECKPOINTS, required=True)
    parser.add_argument("pages", nargs="*")
    args = parser.parse_args()
    unknown = set(args.pages) - {ALIASES.get(page, page) for page in PAGES.values()}
    if unknown:
        parser.error("Unknown pages: " + ", ".join(sorted(unknown)))
    ram = ROOT / "acceptance" / CHECKPOINTS[args.checkpoint]
    game = Run(args.output, ram.read_bytes(), trace=False, rom=args.rom)
    try:
        setup = boot(game)
        report = run(game, args.output, set(args.pages))
        report.update(rom_sha256=digest(args.rom), checkpoint=args.checkpoint,
                      symbols_sha256=digest(args.rom.with_suffix(".noi")),
                      setup=setup, automatic_tips=bool(game.r("tutor")),
                      journal=CHECKPOINTS[args.checkpoint], journal_sha256=digest(ram))
        (args.output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    finally:
        game.p.stop(save=False)


if __name__ == "__main__":
    main()
