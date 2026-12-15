#!/usr/bin/env python3
"""Check native 3× shaft art when a cage leaves a cached row at tick wrap."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mine", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    mine = args.mine.resolve()
    hours = Path(__file__).resolve().parents[2]
    sys.path[:0] = [str(mine / "campaign"), str(mine / "tools/replay"),
                    str(hours / "crowding")]
    os.environ["UNDERTAKING_HOURS"] = "1"
    os.environ.pop("UNDERTAKING_TRIAL", None)
    from deep_test import Deep, ROM
    from native import BYTE_FIELDS, CART_COUNT, CART_FIELDS, MACHINE_FIELDS, MAX_MACHINES, WORD_FIELDS
    from replay import LCD, depiction

    game = Deep(args.out)
    tick_addr = game.sim + 2 * WORD_FIELDS.index("tick")
    lift_addr = (game.sim + 2 * len(WORD_FIELDS) + len(BYTE_FIELDS) +
                 len(MACHINE_FIELDS) * MAX_MACHINES + len(CART_FIELDS) * CART_COUNT)
    site = (10, 6)

    def stage_lift(y):
        # Keep the native lift idle at a known elevation between real ticks.
        game.m[lift_addr:lift_addr + 6] = [y, y, 0, 0, 0, 0]

    def capture(name, y, tick):
        game.wait(lambda: game.settled_mine() and game.lens.view()["tick"] == tick, 180)
        view = game.lens.view()
        state = game.lens.snapshot()
        assert state.lift["y"] == y and state.mine["tick"] == tick
        assert view["scale"] == 3 and not view["fallback_reason"] and not view["panel"]
        cell = depiction(LCD(game, view).cell(site))
        game.p.screen.image.save(args.out / f"{name}.png")
        fingerprint = sha256(b"".join(bytes([attr]) + pattern for attr, pattern in cell)).hexdigest()
        return dict(elevation=y, tick=tick, shaft_fingerprint=fingerprint,
                    origin=[view["x"], view["y"]], generation=view["generation"])

    try:
        game.launch(seed=0x51A7)
        game.enter()
        game.goto(9, 6)
        stage_lift(5)
        game.zoom()
        before = capture("before", 5, game.lens.view()["tick"])
        stage_lift(6)
        game.m[tick_addr:tick_addr + 2] = [254, 255]
        occupied = capture("occupied", 6, 65535)
        stage_lift(5)
        departed = capture("departed", 5, 0)
        assert before["origin"] == occupied["origin"] == departed["origin"]
        assert before["generation"] == occupied["generation"] == departed["generation"]
        assert before["shaft_fingerprint"] != occupied["shaft_fingerprint"]
        assert before["shaft_fingerprint"] == departed["shaft_fingerprint"]
        result = dict(rom_sha256=sha256(ROM.read_bytes()).hexdigest(), sampled_site=site,
                      before=before, occupied=occupied, departed=departed)
        (args.out / "cage.json").write_text(json.dumps(result, indent=2) + "\n")
    finally:
        game.p.stop(save=False)


if __name__ == "__main__":
    main()
