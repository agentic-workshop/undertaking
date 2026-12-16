#!/usr/bin/env python3
"""Check the Hours footer on the emulated cartridge with ordinary pad presses."""

from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[4]
MINE = ROOT / "mine"
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
from playtest import E, ROM, Run, TABLE, journal_records


def position(run):
    return tuple(run.u(name) for name in ("page", "ref", "tab", "leaf", "cursor"))


def account(run):
    base = run.s["_realm"] + TABLE["Realm"]["hours"][0]
    return (run.r("turn"), run.r("cash"), run.read("Hours", base, "quarter"))


def prove(run, font, name, expected):
    line = run.lines()[17]
    assert line == expected, (expected, run.dump())
    start = run.s["_album"] + TABLE["Album"]["printed"][0] + 9 * 40
    assert bytes(run.m[start:start + 40]).split(b"\0")[0].decode() == line
    widths, glyphs = font
    letters = [ord(c) - 32 for c in line]
    pixels = sum(widths[i] for i in letters) - 1
    assert pixels <= 152, (line, pixels)
    x = (160 - pixels) // 2
    expected_ink = set()
    for i in letters:
        for y, row in enumerate(glyphs[i * 64:i * 64 + 8]):
            for dx in range(8):
                if row & (128 >> dx):
                    expected_ink.add((x + dx, y))
        x += widths[i]
    image = run.p.screen.image.crop((0, 136, 160, 144)).convert("RGB")
    background = image.getpixel((0, 0))
    seen = {(x, y) for y in range(8) for x in range(160)
            if image.getpixel((x, y)) != background}
    assert seen == expected_ink, (name, seen ^ expected_ink, run.dump())
    run.capture(name)
    run.captures[name].update(footer=line, width=pixels)
    return image.tobytes()


def papers(run, font):
    run.launch()
    run.desk()
    assert run.u("tabs") == 5
    prove(run, font, "cabinet", "A Return  B Back  L/R Tabs U/D")
    run.nav("CANDIDATES")
    run.nav("CANDIDATE", 0)
    before = account(run)
    read = prove(run, font, "inez-authority", "A Read  B Back  U/D Move")
    run.key("down", "CANDIDATE")
    help_row = position(run)
    run.key("a", "MANUAL")
    prove(run, font, "help-article", "B Back")
    run.back("CANDIDATE")
    assert position(run) == help_row and account(run) == before
    run.highlight(E["OP_REVIEW"] + E["ACT_RECRUIT"], 0)
    review = prove(run, font, "inez-retainer", "A Review  B Back  U/D Move")
    assert review != read and account(run) == before
    retainer = position(run)
    run.key("a", "CONFIRM")
    assert run.find("OP_ACCEPT") is None
    prove(run, font, "inez-blocked", "A/B Cancel  U/D Move")
    run.highlight("PG_SHIFT")
    prove(run, font, "inez-wages", "A Find work  B Cancel  U/D Move")
    run.back("CANDIDATE")
    assert position(run) == retainer and account(run) == before

    run.shifts(earn=12)
    assert position(run) == retainer
    before = account(run)
    run.key("a", "CONFIRM")
    run.highlight("OP_ACCEPT")
    prove(run, font, "inez-signature", "A Sign  B Cancel")
    run.back("CANDIDATE")
    assert position(run) == retainer and account(run) == before
    run.key("a", "CONFIRM")
    run.pick("OP_ACCEPT", target="NEWS")
    prove(run, font, "inez-receipt", "A Open  B Close  U/D Move")
    assert account(run) != before
    run.back("CANDIDATE")
    run.desk()
    run.nav("RISK")
    run.tab(1)
    assert run.u("leaves") == 4 and run.u("first_row") == 24
    prove(run, font, "forecast-first", "A Read  B Back  L/R Tabs U/D")
    run.leaf(3)
    assert run.u("marker") == 136 and run.u("scroll") == 108
    prove(run, font, "forecast-last", "A Read  B Back  L/R Tabs U/D")
    run.key("start", "GUIDE")
    prove(run, font, "guide", "A Save  B Back  L/R Tabs")
    run.nav("HELP")
    prove(run, font, "guide-controls", "A Read  B Back  L/R Tabs")


def lots(run, width):
    run.resume(20)
    run.district(4)
    salt = E["SALT"]
    run.nav("GOOD", salt)
    before = account(run)
    run.highlight(E["OP_ACTION"] + E["ACT_BUY_GOOD"], salt)
    prove(run, width, "counter", "A Quote  B Back  U/D Move")
    run.key("a", "GOOD")
    prove(run, width, "lot-quote", "A Sign  B Cancel")
    assert run.u("mark") == 1
    run.key("right", "GOOD")
    assert run.u("mark") == 2 and account(run) == before
    run.back("GOOD")
    assert not run.u("mark") and account(run) == before
    run.key("a", "GOOD")
    run.key("a", "GOOD")
    prove(run, width, "lot-receipt", "B Close")
    after = account(run)
    assert after != before and run.u("mark") == 0x81
    run.key("a", "GOOD")
    assert account(run) == after and run.u("mark") == 0x81

    run.back("GOOD")
    run.back("MARKET")
    empty = next(i for i in range(7) if not run.r("inventory", i))
    run.nav("GOOD", empty)
    run.pick(E["OP_ACTION"] + E["ACT_SELL_GOOD"], empty, "GOOD")
    assert account(run) == after and run.u("mark") == 0x80
    prove(run, width, "lot-blocked", "B Close")

    run.back("GOOD")
    run.key("start", "GUIDE")
    run.tab(1)
    run.nav("RESTORE")
    prove(run, width, "restore", "A/B Cancel  U/D Move")
    run.key("down", "RESTORE")
    prove(run, width, "restore-confirm", "A Restore  B Cancel  U/D Move")
    assert account(run) == after
    run.back("GUIDE")
    assert run.u("tab") == 1 and account(run) == after


def replace(run, width):
    run.key("a", "RESUME")
    run.key("b", "ORIGIN")
    run.pick_seed(0x51A7)
    run.launch(fresh=False)
    run.key("start", "GUIDE")
    prove(run, width, "guide-review-replacement", "A Review  B Back  L/R Tabs")
    before = account(run)
    run.key("a", "RESTORE")
    assert run.u("ref") == 1 and run.u("cursor") == 0
    assert "Shift 20" in run.lines()[7] and "Shift 0" in run.lines()[8]
    prove(run, width, "keep-old-house", "A/B Cancel  U/D Move")
    run.key("a", "GUIDE")
    assert account(run) == before
    run.key("a", "RESTORE")
    run.highlight("OP_SAVE")
    prove(run, width, "replace-house", "A Replace  B Cancel  U/D Move")
    run.buttons.append((run.p.frame_count, "a+down"))
    run.p.button("a", delay=4)
    run.p.button("down", delay=4)
    run.advance(8)
    run.check("RESTORE")
    assert run.u("cursor") == 1 and account(run) == before
    run.back("GUIDE")
    assert account(run) == before
    run.key("a", "RESTORE")
    assert "Shift 20" in run.lines()[7]
    run.pick("OP_SAVE", target="FILE")
    prove(run, width, "new-house-saved", "A/B Close")
    assert account(run) == before


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    args = parser.parse_args()
    header = (args.rom.parent / "face.h").read_text()
    font = tuple([int(n) for n in re.findall(r"\d+", header.split(name + " = {", 1)[1].split("};", 1)[0])]
                 for name in ("advance[]", "face[][8][8]"))
    fixture = (ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints/glass-for-white-stair.sav").read_bytes()
    results = {"rom_sha256": sha256(args.rom.read_bytes()).hexdigest(), "routes": {}}
    for name, route, save in (("papers", papers, None), ("lots", lots, fixture),
                              ("replace", replace, fixture)):
        run = Run(args.output / name, save, rom=args.rom)
        try:
            route(run, font)
        except BaseException:
            run.p.stop(save=False)
            raise
        trace, battery = run.stop()
        if name == "replace":
            assert any(record["turn"] == 0 for record in journal_records(battery))
        elif save:
            assert journal_records(save) == journal_records(battery)
        trace["captures"] = {key: item for key, item in trace["captures"].items() if "footer" in item}
        results["routes"][name] = trace
        print(f"PASS {name}: {trace['frames']} frames, {len(trace['pad'])} presses")
    (args.output / "native.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
