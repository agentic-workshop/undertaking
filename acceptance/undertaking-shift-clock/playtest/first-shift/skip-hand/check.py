#!/usr/bin/env python3
"""Cancel the first hire, cold-resume the signed House, then hire at the same bell."""

import argparse
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from driver import E, journal_records
from route import Opening


class HireQuoteReady(Exception):
    """Stop the shared founding route at the hire decision."""


class SkipHand(Opening):
    def mark(self, name):
        super().mark(name)
        if name == "hand-quote":
            raise HireQuoteReady

    def opening_quote(self):
        self.boot()
        try:
            self.first_session()
        except HireQuoteReady:
            return
        raise AssertionError("Founding route missed the hire quote")


STATE_FIELDS = ("seed", "where", "shift", "quarter", "house_cash", "pit_cash", "hands",
                "steward", "coal", "sold", "field_tick", "opening_note_paid", "inventory")
BEFORE = ("51A7", E["HOME_PIT"], 1, 3, 29, 24, 1, 1, 12, 6, 149, 7, [0, 0, 1, 0, 0, 0, 0])
AFTER = ("51A7", E["HOME_PIT"], 2, 0, 27, 28, 2, 1, 10, 8, 149, 9, [0, 0, 2, 0, 0, 0, 0])


def check_reading(game, name, expected, *cues):
    row = game.checkpoints[name]
    assert tuple(row[key] for key in STATE_FIELDS) == expected, row
    text = " ".join(" ".join(row["text"]).split())
    for cue in cues:
        assert cue in text, (name, cue, row["text"])


def save_and_cold_resume(args):
    game = SkipHand(args.out / "first", args.rom)
    try:
        game.opening_quote()
        check_reading(game, "hand-quote", BEFORE, "Fee to the House $3", "Time 1/4 Used 3/4",
                      "Closes this shift.", "A Sign B Cancel")
        game.key("b", "CREWS")
        game.mark("hire-cancelled")
        check_reading(game, "hire-cancelled", BEFORE, "Hands 1 Idle 0", "Posts 1 Vacant 0")
        game.journal()
        check_reading(game, "save-menu", BEFORE, "Seed 51A7", "Save to cartridge")
        check_reading(game, "signed-and-sealed", BEFORE, "SIGNED AND SEALED", "House saved at shift 1")
        trace, battery = game.stop()
    except BaseException:
        game.p.stop(save=False)
        raise
    records = journal_records(battery)
    assert len(battery) == 8192 and [row["turn"] for row in records] == [1], records
    (args.out / "51A7-shift-1-before-hire.sav").write_bytes(battery)
    trace["readings"] = game.checkpoints
    (game.out / "trace.json").write_text(json.dumps(trace, indent=2) + "\n")
    return game.checkpoints, battery


def hire_later(args, battery):
    game = Opening(args.out / "resumed", args.rom, battery)
    try:
        game.resume()
        ticket = game.checkpoints["resume-menu"]["text"]
        assert "A RETURN TICKET" in ticket and "Last entry   Shift 1" in ticket, ticket
        check_reading(game, "nine-bells-resumed", BEFORE, "Nine Bells")
        game.choose("Hands, rigs and coal", "CREWS")
        game.mark("crew-resumed")
        check_reading(game, "crew-resumed", BEFORE, "Hands 1 Idle 0", "Hire a hand $3")
        game.choose("Hire a hand", "CONFIRM")
        game.mark("hire-reopened")
        check_reading(game, "hire-reopened", BEFORE, "Fee to the House $3", "Closes this shift.")
        game.choose("Sign", "NEWS")
        game.mark("hire-signed")
        check_reading(game, "hire-signed", AFTER, "Hands retained 2", "Hiring fee $3",
                      "Bell sold 2 ore for $10", "Filed pit till $28")
        game.key("b", "CREWS")
        game.mark("crew-with-spare")
        check_reading(game, "crew-with-spare", AFTER, "Hands 2 Idle 1", "Posts 1 Vacant 0")
        game.journal()
        check_reading(game, "signed-and-sealed", AFTER, "SIGNED AND SEALED", "House saved at shift 2")
        trace, fresh = game.stop()
    except BaseException:
        game.p.stop(save=False)
        raise
    records = journal_records(fresh)
    assert len(fresh) == 8192 and sorted(row["turn"] for row in records) == [1, 2], records
    (args.out / "51A7-shift-2-after-hire.sav").write_bytes(fresh)
    trace["readings"] = game.checkpoints
    (game.out / "trace.json").write_text(json.dumps(trace, indent=2) + "\n")
    return game.checkpoints


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True)
    first, battery = save_and_cold_resume(args)
    resumed = hire_later(args, battery)
    selections = {
        "first": (first, ("hand-quote", "hire-cancelled", "save-menu", "signed-and-sealed")),
        "resumed": (resumed, ("resume-menu", "nine-bells-resumed", "crew-resumed",
                              "hire-reopened", "hire-signed", "crew-with-spare", "signed-and-sealed")),
    }
    fields = ("page", "frame", *STATE_FIELDS, "text", "sha256")
    report = {
        "rom_sha256": sha256(args.rom.read_bytes()).hexdigest(),
        "symbols_sha256": sha256(args.rom.with_suffix(".noi").read_bytes()).hexdigest(),
        "pyboy": version("pyboy"),
        "result": "pass",
        "observed": {
            stage: {name: {key: records[name][key] for key in fields} for name in names}
            for stage, (records, names) in selections.items()
        },
    }
    (args.out / "observed.json").write_text(json.dumps(report, indent=2) + "\n")
    print("PASS cancelled, signed, cold-resumed and hired at the original bell")


if __name__ == "__main__":
    main()
