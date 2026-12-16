#!/usr/bin/env python3
"""Read the Hours controller guide and first-city lesson on a linked ROM."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[3]
MINE = ROOT / "mine"
CHECKPOINT = ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints/a-spare-hand.sav"
sys.dont_write_bytecode = True
sys.path[:0] = [str(MINE / folder) for folder in ("campaign", "tools/replay", "campaign/menu")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

from book import enum_ids
from playtest import E, ROM, Run


def read(game):
    return " ".join(" ".join(game.lines()).replace("\ufffd", "").split())


def replay(work, rom):
    journal = CHECKPOINT.read_bytes()
    terms = enum_ids()
    game = Run(work, ram=journal, rom=rom)
    try:
        game.key("a", "RESUME")
        game.pick("OP_LOAD")
        game.key("select", "DESK")
        game.tab(4)
        game.pick("PG_MANUAL", terms["HI_NAVIGATION"], "MANUAL")
        assert "Menu controls" in read(game), game.dump()
        assert "Press Select to open Core" in read(game), game.dump()
        # Follow the first visible definition and return to the same selected word.
        op, term = game.options()[game.u("cursor")]
        assert op == E["PG_MANUAL"], game.dump()
        position = (game.u("ref"), game.u("leaf"), game.u("cursor"), game.lines())
        game.key("a", "MANUAL")
        assert game.u("ref") == term, game.dump()
        definition = read(game)
        game.key("b", "MANUAL")
        assert position == (game.u("ref"), game.u("leaf"), game.u("cursor"), game.lines()), game.dump()
        controls = []
        for leaf in range(game.u("leaves")):
            game.leaf(leaf)
            controls.append(read(game))
        for expected in (r"Start (?:to open|opens) the Journal", r"Hold B for half a second"):
            assert re.search(expected, " ".join(controls)), (expected, controls)
        game.key("b", "DESK")
        game.nav("TUTOR", 0)
        game.nav("TUTOR", 1)
        lessons = json.loads((MINE / "campaign/menu/lessons.json").read_text())
        rider = 1 + next(i for i, lesson in enumerate(lessons) if lesson["id"] == "TIP_RIDER")
        game.pick("OP_TUTOR", rider, "HOURS_REVIEW")
        op, term = game.options()[game.u("cursor")]
        assert op == E["PG_MANUAL"], game.dump()
        position = (game.u("ref"), game.u("leaf"), game.u("cursor"), game.lines())
        game.key("a", "MANUAL")
        assert game.u("ref") == term, game.dump()
        game.key("b", "HOURS_REVIEW")
        assert position == (game.u("ref"), game.u("leaf"), game.u("cursor"), game.lines()), game.dump()
        lesson = []
        for leaf in range(game.u("leaves")):
            game.leaf(leaf)
            lesson.append(read(game))
        for place in ("Central Station", "Cinder Club", "Exchange Bank", "Saint's Well"):
            assert place in " ".join(lesson), (place, lesson)
        game.key("b", "TUTOR")
    finally:
        evidence, saved = game.stop()
    assert saved == journal, "Reading help must leave the signed journal intact"
    return dict(rom_sha256=sha256(rom.read_bytes()).hexdigest(), controls=controls,
                definition=definition, lesson=lesson, **evidence)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as work:
        result = json.dumps(replay(Path(work), args.rom), indent=2)
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "report.json").write_text(result + "\n")
    print(result)
