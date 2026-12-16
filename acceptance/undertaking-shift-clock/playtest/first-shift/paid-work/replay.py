#!/usr/bin/env python3
"""Check the paid-work detour from the first sale through second-drill funding."""

import argparse
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from driver import Game

FIELDS = ("shift", "quarter", "house_cash", "pit_cash", "coal", "hands", "steward")
TRANSFER_WARNING = (
    "Check the till after the bell.",
    "If ore sells, cash above $28",
    "goes to the House by post.",
)


def check(game, name, expected, *cues):
    game.mark(name)
    row = game.checkpoints[name]
    assert tuple(row[key] for key in FIELDS) == expected, row
    text = " ".join(" ".join(row["text"]).split())
    assert all(cue in text for cue in cues), (cues, text)


def replay(rom, out, jobs):
    game = Game(out, rom)
    try:
        game.boot()
        game.choose("Open the pit books", "MINE")
        check(game, "first-sale-books", (1, 0, 0, 61, 12, 1, 0), "Mine works Pit till $61")
        game.choose("Mine works", "WORKS")
        game.choose("Run the works", "SHIFT")
        check(game, "paid-work", (1, 0, 0, 61, 12, 1, 0), "A paid job takes one shift.", "Work a gang +$6")
        game.choose("Work a gang", "SHIFT")
        check(game, "first-job", (2, 0, 45, 28, 10, 1, 0), "House cash change +$45")
        if jobs == 2:
            assert game.selected().startswith("Work a gang"), game.dump()
            game.key("a", "SHIFT")
            check(game, "second-job", (3, 0, 57, 28, 8, 1, 0), "House cash change +$12")

        shift, cash, fuel = (2, 45, 10) if jobs == 1 else (3, 57, 8)
        game.key("select", "DESK")
        assert game.u("tab") == 0, game.dump()
        game.key("right", "DESK")
        assert game.u("tab") == 1, game.dump()
        game.choose("Search the hiring hall", "CANDIDATES")
        game.choose("Inez Shaw", "CANDIDATE")
        game.choose("Review retainer", "CONFIRM")
        check(game, "retainer-quote", (shift, 0, cash, 28, fuel, 1, 0), "Fee $8", "Time 1/4 Used 0/4")
        game.choose("Sign", "NEWS")
        game.choose("Choose an appointment", "OFFICER")
        game.choose("Choose a working post", "WATCH")
        game.choose("Nine Bells", "CONFIRM")
        check(game, "posting-quote", (shift, 1, cash - 8, 28, fuel, 1, 0), "Free", "Time 1/4 Used 1/4")
        game.choose("Sign", "NEWS")
        check(game, "steward-appointed", (shift, 2, cash - 8, 28, fuel, 1, 1), "Steward Inez Shaw")
        game.pit_books()
        game.choose("Hands, rigs and coal", "CREWS")
        game.choose("Hire a hand", "CONFIRM")
        check(game, "hire-quote", (shift, 2, cash - 8, 28, fuel, 1, 1), "Fee to the House $3", "Time 1/4 Used 2/4")
        game.choose("Sign", "NEWS")
        check(game, "hire-signed", (shift, 3, cash - 11, 28, fuel, 2, 1), "Hands retained 2", "Assigned 1")
        game.key("b", "CREWS")
        game.choose("Fuel locker", "SUPPLY")
        check(game, "coal-after-hire", (shift, 3, cash - 11, 28, fuel, 2, 1), f"Coal reserve {fuel}/48")

        game.key("b", "CREWS")
        game.key("b", "MINE")
        game.choose("Mine works", "WORKS")
        before_transfer = (shift, 3, cash - 11, 28, fuel, 2, 1)
        check(game, "works-before-transfer", before_transfer, "Pit $28")
        game.choose("Send to pit", "CONFIRM")
        check(game, "transfer-at-last-quarter", before_transfer, *TRANSFER_WARNING, "Closes this shift.")
        game.key("b", "WORKS")
        check(game, "transfer-cancelled", before_transfer, "Pit $28")
        before, after = (game.checkpoints[name] for name in ("works-before-transfer", "transfer-cancelled"))
        ui_fields = ("frame", "text", "sha256", "selected")
        assert all(before[key] == after[key] for key in before if key not in ui_fields), (before, after)
        assert game.selected().startswith("Send to pit"), game.dump()
        if jobs == 2:
            game.choose("Run the works", "SHIFT")
            game.choose("Work a gang", "SHIFT")
            check(game, "job-preserves-quarters", (4, 3, 57, 28, 6, 2, 1), "House cash change +$11")
            game.pit_books()
            game.choose("Mine works", "WORKS")
            game.choose("Send to pit", "CONFIRM")
            check(game, "transfer-after-extra-job", (4, 3, 57, 28, 6, 2, 1), *TRANSFER_WARNING, "Closes this shift.")
        else:
            game.key("a", "CONFIRM")
            check(game, "transfer-reopened", before_transfer, *TRANSFER_WARNING, "Closes this shift.")
        game.choose("Sign", "WORKS")
        swept = (3, 0, 39, 28, 8, 2, 1) if jobs == 1 else (5, 0, 62, 28, 4, 2, 1)
        check(game, "transfer-swept", swept, "Pit $28")
        assert game.selected().startswith("Send to pit"), game.dump()
        game.key("a", "CONFIRM")
        check(game, "transfer-at-new-shift", swept, "From House to pit $24", "Time 1/4 Used 0/4")
        text = " ".join(game.lines())
        assert not any(line in text for line in (*TRANSFER_WARNING, "Closes this shift.")), game.dump()
        assert game.selected() == "Sign", game.dump()
        game.key("a", "WORKS")
        funded = swept[0], 1, swept[2] - 24, 52, swept[4], 2, 1
        check(game, "drill-funding", funded, "Pit $52")
        game.choose("Take command", "field")
        game.press("start")
        game.advance(32)
        game.mark("paused-at-command")
        assert "SHIFT PAUSED" in game.lens.menu_text(), game.dump()
        return {
            "pad": game.buttons,
            "readings": {
                name: {key: row[key] for key in ("frame", *FIELDS, "text", "sha256")}
                for name, row in game.checkpoints.items()
                if row["frame"] >= game.checkpoints["first-sale-books"]["frame"] and not name.startswith("quill-")
            },
        }
    finally:
        game.p.stop(save=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True)
    report = {
        "rom_sha256": sha256(args.rom.read_bytes()).hexdigest(),
        "symbols_sha256": sha256(args.rom.with_suffix(".noi").read_bytes()).hexdigest(),
        "pyboy": version("pyboy"),
        "hold_frames": 4,
        "one_job": replay(args.rom, args.out / "one-job", 1),
        "two_jobs": replay(args.rom, args.out / "two-jobs", 2),
    }
    (args.out / "observed.json").write_text(json.dumps(report, indent=2) + "\n")
    print("PASS paid work, appointments, spare hand and funded drill")


if __name__ == "__main__":
    main()
