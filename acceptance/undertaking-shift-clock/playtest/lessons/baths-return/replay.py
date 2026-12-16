#!/usr/bin/env python3
"""Verify the return to Nine Bells after either paid Vesna Baths visit."""

import argparse
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
LESSONS = HERE.parent
RELEASE_ROM = HERE.parents[2] / "release" / "undertaking.gbc"
sys.path.insert(0, str(LESSONS))
from vesna import ATLAS, BATHS, E, Game, STARTER, TABLE, publish

NINE_BELLS = ATLAS.index((7, 7))
EXPECTED = {
    "public": (51, 7, 0, 1, "Filed"),
    "private": (37, 5, 1, 0, "Private"),
}


def digest(data):
    return sha256(data).hexdigest()


def observe(game, *terms):
    lines = [" ".join(line.split()) for line in game.lines() if line.strip()]
    assert all(any(term in line for line in lines) for term in terms), (terms, game.dump())
    crew = game.hours_base + TABLE["Hours"]["crew"][0]
    return {
        "frame": game.p.frame_count,
        "page": game.page,
        "shift": game.r("turn"),
        "quarter": game.credit("quarter"),
        "house_cash": game.r("cash"),
        "ichor": game.r("inventory", E["ICHOR"]),
        "tonic": game.r("inventory", E["TONIC"]),
        "notes": game.r("insight"),
        "coal_sacks": game.read("HoursCrew", crew, "bunker"),
        "text": lines,
    }


def run(game, branch, route):
    publish(game, branch, route, require_quote=True, held=False)
    cash, ichor, tonic, notes, status = EXPECTED[branch]
    assert game.r("seed") == 0x51A7 and game.r("posts", E["HOME_PIT"]) == NINE_BELLS
    assert game.r("focus") == game.r("home") == BATHS
    baths_map = observe(game, f"Vesna Baths {status}", "Here")
    baths_map["map_cursor"] = "G08"

    game.key("down", "WORLD")
    assert game.r("focus") == NINE_BELLS
    bells_map = observe(game, "Nine Bells", "Road 1 shift")
    bells_map["map_cursor"] = "H08"

    game.key("a", "RIDE")
    quote = observe(game, "Distance 1 hex Road", "Trip 1 shift Arrive 5", "Set out")
    game.choose("Set out", "MINE")
    assert game.r("home") == NINE_BELLS and game.r("where") == E["HOME_PIT"]
    arrival = observe(game, "Nine Bells", f"House ${cash}", f"Ichor held {ichor}", "Pit till $28")
    for row in (baths_map, bells_map, quote):
        assert (row["shift"], row["quarter"], row["house_cash"], row["ichor"],
                row["tonic"], row["notes"], row["coal_sacks"]) == (
                    4, 0, cash - 10, ichor - 2, tonic, notes, 6), row
    assert (arrival["shift"], arrival["quarter"], arrival["house_cash"], arrival["ichor"],
            arrival["tonic"], arrival["notes"], arrival["coal_sacks"]) == (
                5, 0, cash, ichor, tonic, notes, 4), arrival

    receipt_frame = game.checkpoints["receipt"]["frame"]
    steps = [step for step in game.steps if step["frame"] >= receipt_frame]
    pad = [entry for entry in game.buttons if entry[0] >= receipt_frame]
    # Game.key can dismiss Quill automatically. Require the expected inputs only.
    assert pad == [(step["frame"], step["button"]) for step in steps], pad
    assert [step["after"] for step in steps if step["button"] == "a"] == [
        "WILD", "WORLD", "RIDE", "MINE",
    ], steps
    return {"path": steps, "baths_map": baths_map, "bells_map": bells_map,
            "travel_quote": quote, "arrival": arrival, "unexpected_prompts": []}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=RELEASE_ROM)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    controller = json.loads((LESSONS / "controller.json").read_text())
    initial = STARTER.read_bytes()
    identity = {
        "pyboy": version("pyboy"),
        "rom_sha256": digest(args.rom.read_bytes()),
        "symbols_sha256": digest(args.rom.with_suffix(".noi").read_bytes()),
    }
    assert all(value == controller[key] for key, value in identity.items()), identity
    report = {**identity, "starter_sha256": digest(initial), "branches": {}}
    for branch in EXPECTED:
        route = controller["routes"][f"vesna-{branch}"]
        assert report["starter_sha256"] == route["starter_sha256"]
        game = Game(args.out / branch, args.rom, initial)
        try:
            result = run(game, branch, route)
        except BaseException:
            game.p.stop(save=False)
            raise
        trace, battery = game.stop()
        assert battery == initial, "The excursion must preserve the signed Shift 2 journal."
        report["branches"][branch] = {**result, "hold_frames": trace["hold_frames"],
                                      "journal_preserved": True}
        print(f"PASS {branch}: Nine Bells Shift {result['arrival']['shift']}")
    result_path = args.out / "observed.json"
    result_path.write_text(json.dumps(report, indent=2) + "\n")
    assert json.loads(result_path.read_text()) == json.loads((HERE / "observed.json").read_text())


if __name__ == "__main__":
    main()
