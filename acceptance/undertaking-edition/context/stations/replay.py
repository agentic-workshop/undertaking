#!/usr/bin/env python3
"""Verify Stations focus, machine condition and nested returns with the native pad."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
from runpy import run_path
from subprocess import DEVNULL, run
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ACCEPTANCE = HERE.parents[2]
DRIVER = run_path(str(HERE.parent / "pit/replay.py"))
Pit, SAVE, E = (DRIVER[key] for key in ("Pit", "SAVE", "E"))
BUILD, CONFIRM_BUILD, CONFIRM_SITE, FIELD, INFO = (
    DRIVER[key] for key in ("BUILD", "CONFIRM_BUILD", "CONFIRM_SITE", "FIELD", "INFO")
)
CREW = E["OP_REVIEW"] + E["ACT_CREW"]
RESEARCH = E["OP_REVIEW"] + E["ACT_RESEARCH"]
OFFICE = E["OP_REVIEW"] + E["ACT_OFFICE"]


def face(out):
    """Read unshifted glyphs from a private run of the House type exporter."""
    with TemporaryDirectory(dir=out) as work:
        mine = ACCEPTANCE.parent / "mine"
        run(["node", "house/art/export.mjs", work], cwd=mine, check=True, stdout=DEVNULL)
        source = (Path(work) / "face.h").read_text()

    def values(table):
        body = source.split(table + " = {", 1)[1].split("};", 1)[0]
        return [int(n) for n in re.findall(r"\d+", body)]

    return values("advance[]"), values("face[][8][8]")


def row_ink(text, font):
    """Expected ink positions for the 152-pixel paper panel, excluding its rail."""
    advance, glyphs = font
    x = 5
    pixels = set()
    for ch in text:
        i = ord(ch) - 32
        for y, bits in enumerate(glyphs[64 * i:64 * i + 8]):
            for dx in range(8):
                if bits & (128 >> dx):
                    pixels.add((x + dx, y))
        x += advance[i]
    return pixels


def preview(game, font, name, first="", second="", page="CREWS"):
    game.check(page)
    if page == "CREWS":
        assert game.u("tab") == 1
    game.capture_lcd(name)
    image = game.p.screen.image.convert("RGB")
    for y, text in zip((112, 120), (first, second)):
        row = image.crop((0, y, 152, y + 8))
        background = row.getpixel((0, 0))
        shown = {(x, dy) for dy in range(8) for x in range(152)
                 if row.getpixel((x, dy)) != background}
        expected = row_ink(text, font)
        assert shown == expected, (name, text, len(shown ^ expected), game.dump())
    return dict(lines=[first, second], frame=game.p.frame_count,
                lcd_sha256=sha256(image.tobytes()).hexdigest())


def begin(game):
    game.key("a", "RESUME")
    game.choose("Resume the House", "MINE")
    game.take_command()


def heavy_drill(rom, out, font):
    game = Pit(out, rom, ram=SAVE.read_bytes())
    try:
        begin(game)
        pit = game.r("active")
        game.site((12, 8))
        game.focus("HEAVY DRILL")
        game.key("a", "TECHNIQUE")
        game.pick(RESEARCH, 1, "CONFIRM")
        game.pick("OP_ACCEPT", 0, "NEWS")
        game.key("b", "TECHNIQUE")
        game.resume()
        assert game.pad("a") == CONFIRM_SITE
        assert game.pad("a") == FIELD
        first, heavy = game.slot((7, 8)), game.slot((12, 8))
        game.site((12, 8))
        game.focus("INSPECT")
        assert game.pad("a") == INFO
        inspect = game.lens.menu_text()
        for text in ("HEAVY DRILL", "12", "18/18", "STAFFED"):
            assert any(text in line for line in inspect), inspect
        game.capture_lcd("01-heavy-drill-inspect")
        assert game.pad("b") == DRIVER["CONTEXT"]

        game.top()
        game.focus("RELIEVE THIS POST")
        origin = game.field_identity()
        game.key("a", "CREWS")
        assert game.lines()[1] == "Heavy drill 12,8"
        assert "[i] Condition 18/18" in game.lines()
        game.pick("PG_MANUAL", target="MANUAL")
        assert game.lines()[0].startswith("FIELD NOTES") and game.lines()[1] == "Equipment damage"
        game.capture_lcd("02-equipment-damage-field-notes")
        game.key("b", "CREWS")
        assert game.options()[game.u("cursor")][0] == E["PG_MANUAL"]
        assert game.lines()[1] == "Heavy drill 12,8"

        observations = {}
        game.tab(1)
        drill_relief, heavy_relief = (pit << 6) | (24 + first), (pit << 6) | (24 + heavy)
        assert game.options()[game.u("cursor")] == (CREW, drill_relief)
        drill_ink = ("Drill 7,8  Posted", "Condition 12/12")
        heavy_ink = ("Heavy drill 12,8  Posted", "Condition 18/18")
        observations["first"] = preview(game, font, "03-stations-first", *drill_ink)
        game.key("down", "CREWS")
        assert game.options()[game.u("cursor")] == (CREW, heavy_relief)
        observations["second"] = preview(game, font, "04-stations-second", *heavy_ink)
        game.key("up", "CREWS")
        observations["first_again"] = preview(game, font, "05-stations-first-again", *drill_ink)
        game.key("down", "CREWS")
        game.key("down", "CREWS")
        assert game.options()[game.u("cursor")] == (E["OP_READ"], 0)
        observations["reading_focus"] = preview(game, font, "06-stations-read-button")
        game.key("a", "CREWS")
        details = game.lines()
        assert any("Heavy drill 12,8 Posted" in line for line in details)
        assert any("Condition 18/18" in line for line in details)
        game.capture_lcd("07-stations-details")
        game.key("b", "CREWS")
        assert game.options()[game.u("cursor")] == (E["OP_READ"], 0)
        game.key("up", "CREWS")
        observations["after_reading"] = preview(game, font, "08-stations-after-details", *heavy_ink)
        game.key("a", "CONFIRM")
        assert game.u("arg") == heavy_relief and "Heavy drill 12,8" in game.lines()
        game.key("b", "CREWS")
        observations["after_cancel"] = preview(game, font, "09-stations-after-cancel", *heavy_ink)
        game.key("a", "CONFIRM")
        game.pick("OP_ACCEPT", 0, "NEWS")
        game.key("b", "CREWS")
        assert game.options()[game.u("cursor")] == (CREW, (pit << 6) | heavy)
        observations["vacant"] = preview(game, font, "10-stations-vacant",
                                         "Heavy drill 12,8  Vacant", "Condition 18/18")
        game.resume()
        assert game.field_identity() == origin
        assert game.focus_text() == "STAFF THIS POST"
        return dict(previews=observations, inspection=inspect, details=details,
                    origin=origin, returned=game.field_identity())
    finally:
        game.p.stop(save=False)


def no_idle_hand(rom, out):
    game = Pit(out, rom, ram=SAVE.read_bytes())
    try:
        begin(game)
        game.site((12, 4))
        game.focus("BUILD")
        assert game.pad("a") == BUILD
        game.focus("TURRET")
        assert game.pad("a") == CONFIRM_BUILD
        assert game.pad("a") == FIELD
        game.site((12, 4))
        game.focus("STAFF THIS POST")
        origin = game.field_identity()
        game.key("a", "CREWS")
        assert game.lines()[1:3] == ["Tower 12,4", "Vacant   Idle hands 0"]
        assert "Hire, then post here." in game.lines()
        game.capture_lcd("01-tower-needs-a-hand")
        game.tab(1)
        assert game.find(CREW, (game.r("active") << 6) | game.slot((12, 4))) is None
        game.pick("OP_READ", 0, "CREWS")
        details = game.lines()
        row = next(i for i, line in enumerate(details) if "Tower 12,4 Vacant" in line)
        assert [line.replace("\ufffd", "") for line in details[row + 1:row + 3]] == [
            "Condition 14/14", "No idle hand.",
        ], details
        game.capture_lcd("02-no-idle-hand-details")
        game.key("b", "CREWS")
        game.resume()
        assert game.field_identity() == origin
        assert game.focus_text() == "STAFF THIS POST"
        return dict(details=details, origin=origin, returned=game.field_identity())
    finally:
        game.p.stop(save=False)


def house_offices(rom, out, font):
    game = Pit(out, rom, ram=SAVE.read_bytes())
    try:
        game.key("a", "RESUME")
        game.choose("Resume the House", "MINE")
        game.key("select", "DESK")
        game.tab(1)
        game.nav("OFFICERS", 0)
        game.nav("OFFICER", 0)
        game.nav("OFFICE", 0)
        game.pick(OFFICE, 1, "CONFIRM")
        game.pick("OP_ACCEPT", 0, "NEWS")
        game.key("b", "OFFICE")
        relinquish = preview(game, font, "01-inez-master-of-works", "Mine and rail authority +1.",
                             "Master of Works", page="OFFICE")

        game.key("select", "DESK")
        game.tab(1)
        game.nav("CANDIDATES", 0)
        game.nav("CANDIDATE", 14)
        game.pick(E["OP_REVIEW"] + E["ACT_RECRUIT"], 14, "CONFIRM")
        game.pick("OP_ACCEPT", 0, "NEWS")
        game.nav("OFFICE", 1)
        game.key("down", "OFFICE")
        assert game.options()[game.u("cursor")] == (OFFICE, 2), game.dump()
        works = preview(game, font, "02-elsa-works-incumbent", "Mine and rail authority +1.",
                        "Held by Inez Shaw", page="OFFICE")
        game.key("down", "OFFICE")
        assert game.options()[game.u("cursor")] == (OFFICE, 18), game.dump()
        purse = preview(game, font, "03-elsa-purse-vacant", "Holding upgrades cost $1 less.",
                        "Vacant", page="OFFICE")
        game.key("up", "OFFICE")
        works_again = preview(game, font, "04-elsa-works-incumbent-again", *works["lines"], page="OFFICE")
        return dict(relinquish=relinquish, works=works, purse=purse, works_again=works_again)
    finally:
        game.p.stop(save=False)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    rom, out = args.rom.resolve(), args.out.resolve() / "report.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    font = face(out.parent)
    report = {
        "rom_sha256": sha256(rom.read_bytes()).hexdigest(),
        "save_sha256": sha256(SAVE.read_bytes()).hexdigest(),
        "heavy_drill": heavy_drill(rom, out.parent / "drill", font),
        "no_idle_hand": no_idle_hand(rom, out.parent / "tower"),
        "house_offices": house_offices(rom, out.parent / "offices", font),
    }
    out.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
