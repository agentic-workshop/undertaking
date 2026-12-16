#!/usr/bin/env python3
"""Carry the changed native witnesses forward to the shift-clock edition."""

import sys

from archive import HOURS, load


def opening():
    """Inspect both sides of the original sample, including its actual LCD."""
    import argparse
    import json
    from hashlib import sha256
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from PIL import Image

    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--rom", type=Path, required=True)
    args = parser.parse_args()
    archived = HOURS / "opening/pad.json"
    tape = json.loads(archived.read_text())
    frames = tape["checkpoints"]
    boundary = frames["steam-restored"]
    assert boundary == 20020
    # The field can be in the middle of reallocating steam on this VBlank.
    # Leave the controller stream alone and sample the full tick on both sides.
    frames["steam-restored"] = boundary - 1
    frames["allocation-boundary"] = boundary
    frames["after-allocation"] = boundary + 4
    with TemporaryDirectory() as work:
        pad = Path(work) / "pad.json"
        pad.write_text(json.dumps(tape, indent=2) + "\n")
        load("opening/replay.py")["replay"](args.rom.resolve(), pad, args.output)
    report = json.loads((args.output / "journey.json").read_text())
    checks = report["checkpoints"]
    names = ("steam-restored", "allocation-boundary", "after-allocation")
    before, during, after = (checks[name] for name in names)
    assert before["field_tick"] == 755
    assert during["field_tick"] == after["field_tick"] == 756
    assert before["steam"] == after["steam"] == 8
    assert (before["ore_beneath_rig"], before["pit_cash"]) == (23, 165)
    for key in ("coal", "sold", "rig_hp", "ore_beneath_rig", "pit_cash"):
        assert before[key] == during[key] == after[key], key
    lcd = []
    for name in names:
        with Image.open(args.output / (name + ".png")) as frame:
            meter = frame.convert("RGB").crop((0, 136, 40, 144))
            lcd.append(sha256(meter.tobytes()).hexdigest())
    assert len(set(lcd)) == 1
    assert lcd[0] == "b0629329ab255c195ef57ea4eb05db8c75ee6a261816380e264853d2af731d4a"
    proof = dict(rom_sha256=report["rom_sha256"], original_pad_sha256=sha256(archived.read_bytes()).hexdigest(),
                 replay_pad_sha256=report["pad_sha256"], steam_lcd_sha256=lcd[0],
                 samples={label: checks[label] for label in names})
    (args.output / "steam.json").write_text(json.dumps(proof, indent=2) + "\n")
    print("PASS original opening and recovery inputs, steam and on-screen supply across tick 756")


def selection(run):
    return tuple(run.u(field) for field in ("page", "ref", "tab", "leaf", "cursor"))


def refusal(run, reason, needs_work=False):
    from playtest import E

    run.check("CONFIRM")
    options = [(E["OP_BACK"], 0)]
    if needs_work:
        options.append((E["PG_SHIFT"], 0))
    assert run.options() == options, run.dump()
    assert run.u("cursor") == 0, run.dump()
    assert reason in run.lines() and "Return to the book" in run.lines(), run.dump()
    expect = "A/B Cancel  U/D Move" if needs_work else "A/B Cancel"
    assert run.lines()[17] == expect, run.dump()


def settlement():
    load("settlement/replay.py", (
        ('    run.back("FACTION")\n'
         '    run.pick(E["OP_REVIEW"] + E["ACT_FAVOUR"], UNION, "CONFIRM")\n'
         '    assert "Reopens in 2 bells." in words(run)\n'
         '    run.pick("OP_ACCEPT", target="BAD", allow_error=True)\n'
         '    assert run.u("result") == E["NOT_READY"] and observe(run) == after',
         '    run.back("FACTION")\n'
         '    bookmark = selection(run)\n'
         '    run.key("a", "CONFIRM")\n'
         '    refusal(run, "Reopens in 2 bells.")\n'
         '    assert observe(run) == after\n'
         '    run.capture("audience-refused")\n'
         '    run.key("a", "FACTION")\n'
         '    assert selection(run) == bookmark and observe(run) == after'),
    ), __name__="__main__", selection=selection, refusal=refusal)


def colliery():
    load("colliery/replay.py", (
        ('        run.pick(E["OP_REVIEW"] + E["ACT_RELIEVE"], HOME, "CONFIRM")\n'
         '        run.capture("joint-restoration-quote")\n'
         '        run.back("UPKEEP")\n'
         '        run.act("RELIEVE", HOME, error="SHORT_CASH")',
         '        run.highlight(E["OP_REVIEW"] + E["ACT_RELIEVE"], HOME)\n'
         '        bookmark = selection(run)\n'
         '        run.key("a", "CONFIRM")\n'
         '        refusal(run, "House cash is too low.", needs_work=True)\n'
         '        assert before["cash"] < debt + 24\n'
         '        text = " ".join(" ".join(run.lines()).split())\n'
         '        assert f"House pays ${debt + 24}" in text and "Find work $6 a shift" in text, run.dump()\n'
         '        assert sample(run) == before and run.m[run.s["_wages_owed"]] == debt\n'
         '        run.capture("joint-restoration-quote")\n'
         '        run.back("UPKEEP")\n'
         '        assert selection(run) == bookmark and sample(run) == before, run.dump()\n'
         '        run.key("a", "CONFIRM")\n'
         '        refusal(run, "House cash is too low.", needs_work=True)\n'
         '        run.highlight("PG_SHIFT")\n'
         '        assert run.lines()[17] == "A Find work  B Cancel  U/D Move", run.dump()\n'
         '        run.capture("joint-restoration-work-link")\n'
         '        run.key("a", "SHIFT")\n'
         '        assert sample(run) == before and run.m[run.s["_wages_owed"]] == debt\n'
         '        run.back("UPKEEP")\n'
         '        assert selection(run) == bookmark, run.dump()'),
    ), __name__="__main__", selection=selection, refusal=refusal)


def science():
    load("science/replay.py", (
        ('            if tech == E["HX_ARMOUR"]:',
         '            if tech == E["HX_ARMOUR"]:\n'
         '                assert rows[17] == "A Read  B Back  U/D Move", run.dump()'),
        ('                assert position(run) == gate and run.lines() == rows',
         '                assert position(run) == gate, run.dump()\n'
         '                assert run.lines()[:17] == rows[:17], run.dump()\n'
         '                assert run.lines()[17] == "A Open  B Back  U/D Move", run.dump()'),
    ), __name__="__main__")


def recovery():
    sys.path.insert(0, str(HOURS / "opening"))
    # The old route gives up control on a fixed pad frame. The changed
    # renderer can spend that frame on drawing the closed register.
    load("opening/recovery_links.py", (
        ('    assert before == (9, 0, 656, 0, 156, 0, 36)',
         '    tick = before[2]\n'
         '    assert tick in (655, 656), (before, game.dump())\n'
         '    assert before == (9, 0, tick, 0, 156, 0, 36), (before, game.dump())\n'
         '    cold = observe(game, lens)\n'
         '    assert (cold["steam"], cold["coal_burned"], cold["rig_hp"],\n'
         '            cold["ore_beneath_rig"], cold["orders_paid"]) == (0, 16, 0, 29, 64), cold\n'
         '    require_text(game, "Boilers cold.")\n'
         '    capture("cold-bunker")'),
        ('    assert values() == (10, 0, 656, 6, 154, 0, 36)',
         '    assert values() == (10, 0, tick, 6, 154, 0, 36)'),
        ('    assert values() == (11, 0, 656, 12, 154, 0, 36)\n'
         '    capture("coal-funds-earned")',
         '    assert values() == (11, 0, tick, 12, 154, 0, 36)\n'
         '    capture("coal-funds-earned")'),
        ('    assert values() == (11, 0, 656, 12, 154, 0, 36)\n'
         '    select_line(game, "Sign", "NEWS")',
         '    assert values() == (11, 0, tick, 12, 154, 0, 36)\n'
         '    select_line(game, "Sign", "NEWS")'),
        ('    assert values() == (11, 1, 656, 0, 154, 4, 36)',
         '    assert values() == (11, 1, tick, 0, 154, 4, 36)'),
        ('        assert selection(game) == old and values() == (11, 1, 656, 0, 154, 4, 36)',
         '        assert selection(game) == old and values() == (11, 1, tick, 0, 154, 4, 36)'),
    ), __name__="__main__")


def reader():
    from reader import ClockEdition

    load("flow/reader/replay.py", (
        ('    atlas = Atlas()', '    proof = ClockEdition(mine, Atlas)\n    atlas = proof'),
        ('            result = super().verify(art=art)',
         '            if art:\n'
         '                proof.observe_reader(self.t, self.title)\n'
         '            result = super().verify(art=art)'),
        ('            checks.append(sha256(image.tobytes()).hexdigest())',
         '            checks.append(proof.manual(run, image, leaf, output / "baseline"))'),
        ('                  revealed=known, manual_rgb_sha256=reference, verdict="pass")',
         '                  revealed=known, manual_rgb_sha256=reference,\n'
         '                  clock_edition=proof.witness(), verdict="pass")'),
    ), __name__="__main__", ClockEdition=ClockEdition)


if __name__ == "__main__":
    routes = {"opening": opening, "science": science, "recovery": recovery, "reader": reader,
              "settlement": settlement, "colliery": colliery}
    if len(sys.argv) < 2 or sys.argv[1] not in routes:
        raise SystemExit("Choose " + ", ".join(routes) + ".")
    routes[sys.argv.pop(1)]()
