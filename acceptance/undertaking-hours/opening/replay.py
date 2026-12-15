#!/usr/bin/env python3
"""Replay a manually driven cold-start journey using only the cartridge pad."""

import argparse
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys

MINE = Path(__file__).resolve().parents[3] / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

import deep_test
from native import ore_stock
from playtest import E, ROM, Run, TABLE, digest, intro

RIG = (7, 8)


def observe(run, lens):
    field = lens.snapshot()
    address = run.s["_realm"] + TABLE["Realm"]["hours"][0]
    crew = address + TABLE["Hours"]["crew"][0]
    report = dict(
        page=run.page,
        shift=run.r("turn"),
        quarter=run.read("Hours", address, "quarter"),
        opening_note=run.house(intro.LOAN),
        opening_note_paid=run.word(run.h + intro.PAID),
        opening_condition=run.house(intro.CONDITION),
        house_cash=run.r("cash"),
        pit_cash=field.mine["cash"],
        field_tick=field.mine["tick"],
        coal=run.read("HoursCrew", crew, "bunker"),
        coal_burned=run.read("HoursCrew", crew, "usage"),
        wages_paid=field.mine["wages_paid"],
        sold=field.mine["sold"],
        extracted=field.mine["extracted"],
        revenue=field.mine["revenue"],
        steam=field.mine["power"],
        orders_paid=field.mine["spent"],
        lift_hp=field.lift["hp"],
        lift_cargo=field.lift["load"],
        steward=run.lease(E["HOME_PIT"], "officer"),
    )
    rig = field.machine(*RIG)
    if rig:
        report["rig_hp"] = rig["hp"]
        report["ore_beneath_rig"] = ore_stock(lens.topology(), *RIG)
    if run.page.startswith("opening-"):
        if not run.house(intro.PAGE) and field.ui["interaction"]:
            report["text"] = lens.menu_text()
    else:
        report["text"] = [line for line in run.lines() if line]
    return report


def verify(checkpoints):
    def at(name):
        return checkpoints[name]

    def text(name, value):
        assert any(value in line for line in at(name)["text"]), at(name)

    accident, signing, fit, first = map(at, (
        "accident-report", "repair-note-signed", "freight-tip", "first-sale"))
    assert not accident["lift_hp"] and not accident["opening_note"]
    assert signing["opening_note"] == 1 and not signing["lift_hp"]
    assert fit["lift_hp"] and fit["pit_cash"] == signing["pit_cash"] - 12
    assert first["sold"] > 0 and first["wages_paid"] >= 4 and first["house_cash"] == 0
    assert first["revenue"] == first["sold"] * 5 and first["opening_note_paid"] > 0
    text("payroll-help", "every 96 ticks")
    text("first-supplies", "Coal reserve")

    cold, quote, refusal = map(at, (
        "cold-bunker", "unaffordable-coal", "returned-from-unaffordable-quote"))
    assert cold["coal"] == cold["steam"] == cold["house_cash"] == 0
    assert cold["coal_burned"] == 16 and cold["pit_cash"] > 24
    assert cold["rig_hp"] == 0 and cold["ore_beneath_rig"] > 0
    text("cold-bunker", "Boilers cold.")
    text("unaffordable-coal", "House cash is too low.")
    assert quote["page"] == "CONFIRM" and refusal["page"] == "SUPPLY"
    for field in ("shift", "quarter", "field_tick", "coal", "house_cash", "pit_cash"):
        assert cold[field] == quote[field] == refusal[field]
        assert refusal[field] == at("coal-help")[field]

    job1, job2, confirmed = map(at, ("first-job", "second-job", "four-sacks-signed"))
    assert job1["house_cash"] == 6 and job2["house_cash"] == 12
    assert job2["shift"] == cold["shift"] + 2
    assert job2["field_tick"] == cold["field_tick"] and not job2["coal"]
    assert confirmed["house_cash"] == 0 and confirmed["coal"] == 4
    text("four-sacks-signed", "Coal delivered 4")

    wreck, cancelled, repaired, steam, sold = map(at, (
        "wrecked-rig", "rig-quote-cancelled", "rig-repaired", "steam-restored", "ore-selling-again"))
    assert wreck["rig_hp"] == cancelled["rig_hp"] == 0
    for field in ("field_tick", "orders_paid", "pit_cash"):
        assert cancelled[field] == wreck[field]
    assert repaired["rig_hp"] and repaired["orders_paid"] == wreck["orders_paid"] + 8
    assert steam["steam"] > 0 and steam["ore_beneath_rig"] < wreck["ore_beneath_rig"]
    assert sold["sold"] > wreck["sold"] and sold["wages_paid"] > cold["wages_paid"]

    posted, full, broken_lift, fixed_lift, end = map(at, (
        "shaw-posted", "twelve-sacks-signed", "lift-out", "lift-repaired", "next-freight-sold"))
    assert posted["steward"] and posted["house_cash"] == at("draw-surplus-signed")["house_cash"] - 8
    text("shaw-posted", "Steward    Inez Shaw")
    assert full["coal"] == 12 and full["house_cash"] < posted["house_cash"]
    assert not broken_lift["lift_hp"] and fixed_lift["lift_hp"]
    assert fixed_lift["orders_paid"] == broken_lift["orders_paid"] + 12
    assert end["sold"] > sold["sold"] and end["revenue"] > sold["revenue"]
    assert end["wages_paid"] > sold["wages_paid"] and end["steward"] == posted["steward"]


def replay(rom, source, output):
    route = json.loads(source.read_text())
    assert rom.with_suffix(".noi").is_file(), "Use the matching symbols beside the cartridge"
    run = Run(output, rom=rom)
    deep_test.ROM = rom
    lens = deep_test.Lens(run)
    timeline = [(frame, "button", key) for frame, key in route["buttons"]]
    timeline += [(frame, "capture", name) for name, frame in route["checkpoints"].items()]
    checkpoints = {}
    buttons = []
    report = dict(edition="The House of Hours", rom_sha256=digest(rom),
                  symbols_sha256=digest(rom.with_suffix(".noi")), pad_sha256=digest(source),
                  emulator=f'PyBoy {version("pyboy")}', deed=route["deed"],
                  tutorial=route["tutorial"], checkpoints=checkpoints, buttons=buttons)
    delay = 0

    def press(button):
        buttons.append([run.p.frame_count, button])
        run.p.button(button, delay=route["hold_frames"])

    try:
        # Captures at a button's frame show the LCD before that input.
        for frame, kind, value in sorted(timeline, key=lambda step: (step[0], step[1] != "capture")):
            frame += delay
            assert frame >= run.p.frame_count
            run.advance(frame - run.p.frame_count)
            if kind == "button":
                # Candidate 03 adds the selectable starting XP line before
                # the retainer. Move past it on the same visible route.
                if value == "a" and run.page == "CANDIDATE":
                    selected = run.lines()[run.u("row", run.u("cursor"))]
                    if selected.startswith("[i] Starting XP"):
                        press("down")
                        run.advance(48)
                        delay += 48
                press(value)
            else:
                checkpoints[value] = observe(run, lens)
                run.capture(value)
                checkpoints[value].update(frame=frame, screenshot_sha256=run.captures[value]["sha256"])
        verify(checkpoints)
        report["verdict"] = "pass"
    finally:
        (output / "journey.json").write_text(json.dumps(report, indent=2) + "\n")
        run.p.stop(save=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--pad", type=Path, default=Path(__file__).with_name("pad.json"))
    args = parser.parse_args()
    replay(args.rom.resolve(), args.pad, args.output)
    print(f"Opening and recovery passed on {args.rom.name}")


if __name__ == "__main__":
    main()
