#!/usr/bin/env python3
"""Capture the native routes that expose the first RC1 menu defects."""
from argparse import ArgumentParser
import json
from pathlib import Path

from sweep import (
    CHECKPOINTS, E, ROOT, Run, SETTING, boot, choice, digest, hover, name,
    close_linked_tip, mn, press, read_state, render, restore, settle, snapshot, tick,
)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--scripted", action="store_true",
                        help="Replay the city lot, save receipt, chapel and terminal rite")
    parser.add_argument("--tab-timing", action="store_true",
                        help="Sample native Right presses during the Core tab animation")
    args = parser.parse_args()
    captures = {}
    setups = {}

    def fresh(checkpoint, profile, tips=False):
        ram = ROOT / "acceptance" / CHECKPOINTS[checkpoint]
        run = Run(args.output, ram.read_bytes(), rom=args.rom)
        setup = boot(run, profile, tips=tips)
        setups[f"{checkpoint}/{profile}/{tips}"] = dict(route=setup, automatic_tips=bool(run.r("tutor")))
        return run

    def scene(run, label):
        captures[label] = dict(turn=run.r("turn"), seed=f"{run.r('seed'):04X}", **read_state(run))
        render(run, args.output / (label + ".png"))

    game = fresh("early", "quarter", tips=None)
    linked_tips = "_menu_lesson_heading" in game.s
    try:
        press(game, "start")
        choice(game, "PG_TERMS")
        scene(game, "menu-layout")
        press(game, "b")
        press(game, "right")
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

    game = fresh("early", "quarter")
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

    for profile in SETTING:
        game = fresh("civic", profile)
        try:
            press(game, "select")
            for _ in range(3):
                press(game, "right")
            choice(game, "PG_TENDERS", 0)
            press(game, "right")
            assert name(game) == "TENDERS" and game.u("tab") == 1
            scene(game, f"tenders-next-{profile}")
            if game.find("OP_READ") is not None:
                choice(game, "OP_READ")
                scene(game, f"tenders-next-reading-{profile}")
        finally:
            game.p.stop(save=False)

    game = fresh("staff", "full")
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

    game = fresh("court", "full")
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
        game = fresh("early", "quarter", tips=True)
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

    if args.scripted:
        game = fresh("early", "quarter")
        try:
            press(game, "start")
            choice(game, "OP_SAVE", 0)
            assert name(game) == "FILE"
            scene(game, "save-receipt")
        finally:
            game.p.stop(save=False)

        game = fresh("civic", "half")
        try:
            assert name(game) == "TOWN"
            press(game, "left")
            press(game, "a")
            assert name(game) == "BLOCK"
            scene(game, "city-block")
            choice(game, "PG_APPROACH")
            assert name(game) == "APPROACH"
            scene(game, "city-approach")
        finally:
            game.p.stop(save=False)

        game = fresh("chapel", "half")
        try:
            assert name(game) == "CHAPEL"
            scene(game, "ash-chapel")
            choice(game, "PG_OATH")
            assert name(game) == "OATH"
            scene(game, "chapel-oath")
        finally:
            game.p.stop(save=False)

        game = fresh("summit", "full")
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
        game = fresh("early", "quarter")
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
