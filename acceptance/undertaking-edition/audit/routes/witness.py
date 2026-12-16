#!/usr/bin/env python3
"""Capture cartridge screens and replay their tab, reading and return controls."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

from PIL import Image

from sweep import (
    CHECKPOINTS, E, FULL, HALF, QUARTER, READING, ROOT, STATION_CELL, WELL_CELL,
    Run, boot, campaign_position,
    choice, close_linked_tip, digest, hover, mn, name, press, read_state, render,
    restore, settle, signature, snapshot, tick, verify,
)
from playtest import ATLAS


def focus_map(game, target):
    city = name(game) == "TOWN"
    assert city or name(game) == "WORLD", read_state(game)

    def point(cell):
        return (cell % E["TOWN_COLS"], cell // E["TOWN_COLS"]) if city else ATLAS[cell]

    focus = game.u("city") if city else game.r("focus")
    x, y = point(focus)
    tx, ty = point(target)
    for step, negative, positive in ((tx - x, "left", "right"), (ty - y, "up", "down")):
        direction = positive if step > 0 else negative
        for _ in range(abs(step)):
            press(game, direction)
    assert (game.u("city") if city else game.r("focus")) == target, read_state(game)


def flip_lens(game):
    before = game.u("overlay")
    game.p.button("a", delay=8)
    game.p.button("b", delay=8)
    settle(game)
    assert game.u("overlay") != before, read_state(game)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--scripted", action="store_true",
                        help="Replay the city lot, save receipt, chapel and terminal rite")
    parser.add_argument("--rail-reversal", action="store_true",
                        help="Reopen the same unsigned rail petition from the reverse endpoint")
    parser.add_argument("--tab-timing", action="store_true",
                        help="Sample native Right presses during the Core tab animation")
    args = parser.parse_args()
    captures = {}
    setups = {}

    def fresh(checkpoint, tips=False):
        ram = ROOT / "acceptance" / CHECKPOINTS[checkpoint]
        run = Run(args.output, ram.read_bytes(), trace=False, rom=args.rom)
        try:
            setup = boot(run, tips=tips)
        except BaseException:
            run.p.stop(save=False)
            raise
        setups[f"{checkpoint}/{tips}"] = dict(route=setup, automatic_tips=bool(run.r("tutor")),
                                              journal=CHECKPOINTS[checkpoint], journal_sha256=digest(ram))
        return run

    def scene(run, label, art_rows=None):
        state = read_state(run)
        captures[label] = dict(turn=run.r("turn"), seed=f"{run.r('seed'):04X}", **state)
        image = args.output / (label + ".png")
        render(run, image)
        faults = verify(run, state)
        assert not faults, (label, faults, state)
        if art_rows is not None:
            assert state["first_row"] == art_rows, (label, art_rows, state)
        return image

    game = fresh("early", tips=None)
    linked_tips = "_menu_lesson_heading" in game.s
    try:
        press(game, "start")
        assert name(game) == "GUIDE"
        scene(game, "journal", FULL)
        press(game, "right")
        scene(game, "journal-options", FULL)
        option = game.find("PG_TUTOR", 0)
        if option is not None:
            assert hover(game, option)
            scene(game, "tutorial-options")
            press(game, "a")
            scene(game, "tutorial-hub")
        else:
            option = game.find("OP_TUTOR", 0)
            if option is not None:
                assert hover(game, option)
            scene(game, "tutorial-options")
    finally:
        game.p.stop(save=False)

    game = fresh("early")
    try:
        press(game, "select")
        choice(game, "PG_CABINET", 0)
        press(game, "right")
        choice(game, "PG_TREASURY", 0)
        scene(game, "treasury-first")
        press(game, "right")
        scene(game, "treasury-second")
    finally:
        game.p.stop(save=False)

    game = fresh("civic")
    try:
        press(game, "select")
        scene(game, "core", FULL)
        press(game, "right")
        choice(game, "PG_OFFICERS", 0)
        choice(game, "PG_OFFICER", 0)
        scene(game, "personnel-record", QUARTER)
        assert hover(game, game.u("choices") - 1)
        scene(game, "personnel-record-last-action", QUARTER)
        read = game.find("OP_READ")
        assert read is not None and hover(game, read), read_state(game)
        record = signature(game), game.u("cursor"), tuple(game.options())
        press(game, "a")
        assert name(game) == "OFFICER" and mn(game, "paint") == READING, read_state(game)
        scene(game, "personnel-record-reading", FULL)
        press(game, "b")
        assert (signature(game), game.u("cursor"), tuple(game.options())) == record, read_state(game)
        press(game, "b")
        choice(game, "PG_CANDIDATES", 0)
        starting_campaign = campaign_position(game)
        scene(game, "hiring-hall", FULL)
        for tab in (1, 2, 3):
            press(game, "right")
            assert name(game) == "CANDIDATES" and game.u("tab") == tab, read_state(game)
        portraits = set()
        for leaf in range(7):
            assert (game.u("tab"), game.u("leaf"), game.u("leaves")) == (3, leaf, 7), read_state(game)
            label = f"portrait-gallery-{leaf}"
            with Image.open(scene(game, label, HALF)) as lcd:
                face = sha256(lcd.crop((0, 24, 160, 80)).tobytes()).hexdigest()
            captures[label]["art_sha256"] = face
            assert face not in portraits, (label, face)
            portraits.add(face)
            gallery = signature(game), game.u("cursor"), tuple(game.options())
            choice(game, "PG_CANDIDATE", leaf)
            assert name(game) == "CANDIDATE" and game.u("ref") == leaf, read_state(game)
            scene(game, f"portrait-interview-{leaf}", HALF)
            press(game, "b")
            assert (signature(game), game.u("cursor"), tuple(game.options())) == gallery, read_state(game)
            if leaf < 6:
                press(game, "down")
        assert campaign_position(game) == starting_campaign
    finally:
        game.p.stop(save=False)

    game = fresh("civic")
    try:
        press(game, "select")
        for _ in range(3):
            press(game, "right")
        choice(game, "PG_TENDERS", 0)
        press(game, "right")
        assert name(game) == "TENDERS" and game.u("tab") == 1
        scene(game, "tenders-next")
        choice(game, "OP_READ")
        scene(game, "tenders-next-reading", FULL)
    finally:
        game.p.stop(save=False)

    game = fresh("staff")
    try:
        press(game, "select")
        choice(game, "PG_CABINET", 0)
        choice(game, "PG_GOAL", 0)
        choice(game, "PG_PATHS", 0)
        for _ in range(16):
            if game.u("leaf") == 2:
                break
            press(game, "down")
        assert name(game) == "PATHS" and game.u("leaf") == 2
        scene(game, "paths-warden-three")
        press(game, "select")
        for _ in range(3):
            press(game, "right")
        choice(game, "PG_FINANCE", 0)
        choice(game, "PG_PATRON", 0)
        scene(game, "finance-marquis")
    finally:
        game.p.stop(save=False)

    game = fresh("court")
    try:
        press(game, "select")
        choice(game, "PG_CABINET", 0)
        press(game, "right")
        press(game, "right")
        choice(game, "PG_FACTIONS", 0)
        press(game, "right")
        choice(game, "PG_FACTION", 4)
        scene(game, "faction-pit-union")
    finally:
        game.p.stop(save=False)

    if linked_tips:
        game = fresh("early", tips=True)
        try:
            press(game, "select")
            press(game, "right")
            press(game, "right")
            choice(game, "PG_SCIENCE", 0)
            assert name(game) == "LESSON", read_state(game)
            scene(game, "study-guided-tip")
            tip = (game.u("ref"), game.u("leaf"), game.u("cursor"))
            assert game.u("choices")
            press(game, "a")
            assert name(game) == "MANUAL", read_state(game)
            scene(game, "study-guided-definition")
            press(game, "b")
            assert name(game) == "LESSON" and (game.u("ref"), game.u("leaf"), game.u("cursor")) == tip
            close_linked_tip(game)
            assert name(game) == "SCIENCE", read_state(game)
            scene(game, "study-guided-return")
        finally:
            game.p.stop(save=False)

    if args.rail_reversal:
        game = fresh("staff")
        try:
            before = campaign_position(game)
            press(game, "select")
            press(game, "right")
            press(game, "right")
            choice(game, "PG_LINES", 255)
            press(game, "right")
            pair = next(arg for op, _, arg, label in read_state(game)["options"]
                        if op == "LINK" and label.endswith("Ash Chapel"))
            choice(game, "PG_LINK", pair)
            choice(game, "OP_STATION", E["CHAPEL"])
            press(game, "a")
            assert name(game) == "REGION", read_state(game)
            choice(game, "PG_LINES", E["CHAPEL"])
            press(game, "right")
            row = game.find("PG_LINK", pair)
            assert row is not None and hover(game, row), read_state(game)
            assert read_state(game)["options"][row][-1].endswith("Saint Orra"), read_state(game)
            reverse_endpoint = signature(game), game.u("cursor"), tuple(game.options())
            scene(game, "rail-reverse-endpoint")
            press(game, "a")
            assert name(game) == "LINK" and game.u("ref") == pair, read_state(game)
            scene(game, "rail-reverse-petition", FULL)
            press(game, "b")
            scene(game, "rail-reverse-cancel")
            assert (signature(game), game.u("cursor"), tuple(game.options())) == reverse_endpoint, read_state(game)
            assert campaign_position(game) == before
        finally:
            game.p.stop(save=False)

    if args.scripted:
        game = fresh("early")
        try:
            press(game, "start")
            choice(game, "OP_SAVE", 0)
            assert name(game) == "FILE"
            scene(game, "save-receipt")
        finally:
            game.p.stop(save=False)

        game = fresh("civic")
        try:
            assert name(game) == "TOWN"
            press(game, "left")
            town = signature(game)
            before = campaign_position(game)
            press(game, "a")
            assert name(game) == "OVERVIEW" and game.u("ref") == game.u("city"), read_state(game)
            scene(game, "city-context", QUARTER)
            choice(game, "PG_BLOCK")
            assert name(game) == "BLOCK"
            scene(game, "city-block")
            choice(game, "PG_APPROACH")
            assert name(game) == "APPROACH"
            scene(game, "city-approach")
            for _ in range(3):
                press(game, "b")
            assert signature(game) == town, read_state(game)
            for cell, landmark, height in ((WELL_CELL, "WELL", HALF), (STATION_CELL, "STATION", QUARTER)):
                focus_map(game, cell)
                flip_lens(game)
                town = signature(game)
                press(game, "a")
                assert name(game) == landmark and game.u("ref") == 0, read_state(game)
                scene(game, "city-" + landmark.lower(), height)
                if landmark == "WELL":
                    choice(game, "PG_HOURS_RECEIPT", 1)
                    scene(game, "city-well-bell", HALF)
                    audience = signature(game), game.u("cursor")
                    press(game, "start")
                    assert name(game) == "GUIDE", read_state(game)
                    scene(game, "journal-from-well", FULL)
                    press(game, "b")
                    assert (signature(game), game.u("cursor")) == audience, read_state(game)
                    press(game, "b")
                    assert name(game) == landmark and game.u("ref") == 0, read_state(game)
                else:
                    press(game, "right")
                    assert name(game) == landmark and game.u("tab") == 1, read_state(game)
                    scene(game, "city-station-research", QUARTER)
                press(game, "b")
                assert signature(game) == town, read_state(game)
            assert campaign_position(game) == before
            press(game, "select")
            scene(game, "core-at-orra", FULL)
            choice(game, "PG_HELP", E["PG_MINE"])
            assert name(game) == "PICK_PIT"
            scene(game, "city-mine-selection", FULL)
            press(game, "hold-b")
            assert signature(game) == town, read_state(game)
            scene(game, "city-live-return")
        finally:
            game.p.stop(save=False)

        game = fresh("early")
        try:
            before = campaign_position(game)
            press(game, "select")
            scene(game, "core-at-pit", FULL)
            for _ in range(2):
                press(game, "right")
            assert game.u("tab") == 2, read_state(game)
            scene(game, "core-work-at-pit", FULL)
            assert hover(game, 8), read_state(game)
            scene(game, "core-work-last-row", FULL)
            press(game, "select")
            choice(game, "PG_TOWN", 0)
            focus_map(game, WELL_CELL)
            town = signature(game)
            press(game, "a")
            assert name(game) == "OVERVIEW" and game.u("ref") == WELL_CELL, read_state(game)
            scene(game, "distant-city-well-context", QUARTER)
            assert game.find("PG_HOURS_RECEIPT") is None and game.find("PG_CASES") is not None
            choice(game, "OP_TOWN")
            assert name(game) == "RIDE", read_state(game)
            scene(game, "distant-city-journey", QUARTER)
            press(game, "b")
            assert name(game) == "OVERVIEW" and game.u("ref") == WELL_CELL, read_state(game)
            press(game, "b")
            assert signature(game) == town, read_state(game)

            press(game, "select")
            choice(game, "PG_WORLD", 0)
            home = game.r("home")
            focus_map(game, home)
            atlas = signature(game)
            press(game, "a")
            assert name(game) == "REGION" and game.u("ref") == home, read_state(game)
            scene(game, "present-region-context", FULL)
            assert game.find("PG_MINE", game.r("where")) is not None
            press(game, "b")
            assert signature(game) == atlas, read_state(game)
            chapel = game.r("posts", E["CHAPEL"])
            focus_map(game, chapel)
            flip_lens(game)
            atlas = signature(game)
            press(game, "a")
            assert name(game) == "REGION" and game.u("ref") == chapel, read_state(game)
            scene(game, "distant-region-context", QUARTER)
            assert game.find("PG_CHAPEL") is None and game.find("PG_RIDE", chapel) is not None
            press(game, "hold-b")
            assert signature(game) == atlas, read_state(game)
            assert campaign_position(game) == before
            scene(game, "region-live-return")
        finally:
            game.p.stop(save=False)

        game = fresh("chapel")
        try:
            assert name(game) == "CHAPEL"
            scene(game, "ash-chapel")
            choice(game, "PG_OATH")
            assert name(game) == "OATH"
            scene(game, "chapel-oath")
        finally:
            game.p.stop(save=False)

        game = fresh("summit")
        try:
            assert name(game) == "MOUNT"
            scene(game, "mount-orra")
            choice(game, E["OP_ACTION"] + E["ACT_RITE"], 1)
            for stage in range(1, 4):
                assert name(game) == "CLASH" and game.r("round") == stage - 1
                scene(game, f"warden-rite-{stage}")
                choice(game, E["OP_ACTION"] + E["ACT_ADVANCE"], 0)
            assert name(game) == "END" and game.r("ending") == E["SEALED"]
            scene(game, "warden-ending")
            choice(game, "PG_SCORE", 0)
            assert name(game) == "SCORE"
            scene(game, "warden-ledger")
        finally:
            game.p.stop(save=False)

    timing = {}
    if args.tab_timing:
        game = fresh("early")
        try:
            press(game, "select")
            game.p.button("right", delay=8)
            tick(game, 18)
            for _ in range(120):
                if game.settled() and game.u("tab") == 1:
                    break
                tick(game)
            assert game.settled() and game.u("tab") == 1
            start = snapshot(game)
            timing["initial_wave"] = mn(game, "tab_wave")
            timing["right_presses"] = []
            for duration in (5, 8, 12):
                for offset in range(25):
                    restore(game, start)
                    if offset:
                        tick(game, offset)
                    wave = mn(game, "tab_wave")
                    game.p.button("right", delay=duration)
                    tick(game, duration + 7)
                    settle(game)
                    timing["right_presses"].append(dict(
                        duration=duration, offset=offset, wave=wave, reached_work=game.u("tab") == 2))
        finally:
            game.p.stop(save=False)

    (args.output / "witnesses.json").write_text(json.dumps(
        dict(rom_sha256=digest(args.rom), symbols_sha256=digest(args.rom.with_suffix(".noi")),
             captures=captures, timing=timing, setups=setups), indent=2) + "\n")


if __name__ == "__main__":
    main()
