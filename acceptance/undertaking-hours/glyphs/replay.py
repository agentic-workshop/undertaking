#!/usr/bin/env python3
"""Verify inline goods ink through the Hours cartridge using controller input."""
import argparse
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MINE = ROOT / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ.setdefault("UNDERTAKING_HOURS", "1")

from playtest import BUILD, E, Run, TABLE, digest

NAMES = (b"Cinder", b"Salt", b"Ichor", b"Glass", b"Tonic", b"Coil", b"Seal")
MARK_FACE = (MINE / "campaign/hours/marks.h").read_text().split("mark_face[][7]={", 1)[1].split("};", 1)[0]
MARK_ROWS = [int(x, 16) for x in re.findall(r"0x[0-9a-f]+", MARK_FACE)]
FONT = (BUILD / "face.h").read_text().split("advance[] = {", 1)[1].split("};", 1)[0]
ADVANCE = [int(x) for x in re.findall(r"\d+", FONT)]


def glyphs(text):
    while text:
        if text.startswith(b"[i]"):
            yield 0x87, 8
            text = text[3:]
            continue
        c, text = text[0], text[1:]
        if 0x80 <= c <= 0x86:
            yield c, 8
        else:
            yield c, 4 if c in b"[]" else ADVANCE[c - 32]


def check_row(run, y, marks):
    base = run.s["_album"] + TABLE["Album"]["line"][0] + 40 * y
    text = bytes(run.m[base:base + 40]).split(b"\0", 1)[0]
    parts = list(glyphs(text))
    width = sum(w for _, w in parts) - 1
    style = run.u("style", y)
    scrolling = run.u("bar") and run.u("first_row") <= 8 * y + 7 < 136
    edge = 151 if scrolling else 159
    x = (edge + 1 - width) // 2 if style == 3 else {4: 14, 5: 25}.get(style, 5)
    assert x + width <= edge, (text, x, width, edge)
    image = run.p.screen.image.convert("RGB")
    background = image.getpixel((0, y * 8))
    found = []
    for c, w in parts:
        if c >= 0x80:
            mark = c - 0x80
            found.append(mark)
            if mark < len(NAMES):
                assert bytes([c]) + NAMES[mark] in text, text
            expected = MARK_ROWS[7 * mark:7 * (mark + 1)]
            actual = [sum((image.getpixel((x + p, y * 8 + r)) != background) << (7 - p)
                          for p in range(8)) for r in range(7)]
            assert actual == expected, (run.page, y, text, actual, expected)
        x += w
    assert found == marks, (run.page, y, text, found, marks)
    return {"row": y, "pixels": width, "text": text.decode("ascii", "ignore"), "marks": marks}


def replay(rom, out):
    run = Run(out, rom=rom)
    rows = {}
    salt, glass, city = (E[name] for name in ("SALT", "GLASS", "CITY"))

    def sample(name, checks):
        run.check()
        rows[name] = [check_row(run, y, marks) for y, marks in checks]
        run.capture(name)

    def second_sitting():
        run.desk()
        run.nav("CASES")
        run.tab(2)
        run.nav("CASE", 12)

    try:
        run.launch(seed=0x51A6)
        sample("pit-salt", [(7, [salt])])
        run.desk()
        run.nav("BAG")
        sample("warehouse-raw", [(9 + n, [n]) for n in range(3)])
        run.tab(1)
        sample("warehouse-products", [(6 + n, [n]) for n in range(3, 7)])

        run.travel(city)
        run.district(4)
        sample("exchange", [(7 + n, [n]) for n in range(7)])
        run.nav("GOOD", salt)
        for _ in range(6):
            if run.r("cash") >= 65:
                break
            run.act("WORK")
        run.highlight(E["OP_ACTION"] + E["ACT_BUY_GOOD"], salt)
        run.key("a", "GOOD")
        assert run.u("mark") == 1
        sample("salt-offer", [(5, [salt])])
        before = run.r("inventory", salt)
        run.key("a", "GOOD")
        assert run.r("inventory", salt) == before + 1
        sample("salt-receipt", [(5, [salt])])
        run.back("GOOD")
        run.nav("RECIPES", salt)
        sample("salt-recipes", [(10, [salt]), (12, [glass, E["TONIC"]])])

        second_sitting()
        run.act("CASE", 12)
        run.leaf(1)
        sample("salt-testimony", [(7, [salt]), (16, [7])])
        before = run.r("inventory", salt)
        run.act("CASE", 12 | (1 << 5))
        assert run.r("inventory", salt) == before - 1
        run.travel(E["DEPOT_YARD"])
        second_sitting()
        run.act("CASE", 12 | (2 << 5))
        run.travel(city)
        second_sitting()
        run.act("CASE", 12 | (3 << 5))
        run.nav("RELIC", 12)
        run.pick(E["OP_REVIEW"] + E["ACT_RELIC"], 12, "CONFIRM")
        sample("iris-plate-offer", [(8, [glass])])
        before = run.r("inventory", glass)
        run.pick("OP_ACCEPT", target="NEWS")
        assert run.r("inventory", glass) == before + 2
        sample("iris-plate-award", [(8, [glass])])
    finally:
        report, _ = run.stop()

    report["captures"] = {name: report["captures"][name] for name in rows}
    report.update(rom_sha256=digest(rom), symbols_sha256=digest(rom.with_suffix(".noi")), verified_rows=rows)
    (out / "replay.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"Verified {sum(map(len, rows.values()))} rows across {len(rows)} native captures.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    replay(args.rom, args.out)
