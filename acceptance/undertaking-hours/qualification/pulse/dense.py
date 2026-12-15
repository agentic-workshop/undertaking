#!/usr/bin/env python3
"""Run the 24-machine directional release sweep in PyBoy."""
import argparse
from collections import Counter
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import sys

SURFACE_ORDER = (5, 14, 1, 2, 3, 4, 6, 7, 9, 12, 13, 15, 17, 18, 19, 0)
SECOND_DRILL = (5, 8)
DRILL = (7, 8)
GUARD = (4, 8)
EXPECTED = [7, 14]


def post_guard(game, order):
    from playtest import E
    assert game.pad("select") == 9
    game.focus("CREW REGISTER")
    game.key("a", "CREWS")
    prefix = E["HOME_PIT"] << 6
    game.act("CREW", prefix | 48)
    game.tab(1)
    game.act("CREW", prefix | order)
    game.back("field")
    assert game.pad("b") == 0


def prepare(game):
    game.launch()
    game.enter()
    game.m[game.sim:game.sim + 2] = list((800).to_bytes(2, "little"))
    for x in SURFACE_ORDER:
        game.buy("TURRET", x, 4)
    for x in range(6,1,-1):
        game.buy("TUNNEL", x, 8)
        if x in (3,5):
            game.buy("LAMP", x, 8)
    for x in (7,6):
        game.buy("RAIL", x, 8)
    game.buy("DRILL", *SECOND_DRILL)
    for x in (6,4,3,2):
        game.buy("TURRET", x, 8)
    machines = game.lens.snapshot().machines
    assert len(machines) == 24
    slots = {(m["x"], m["y"]): n for n,m in enumerate(machines)}
    game.key("b", "MINE")
    game.nav("WORKS")
    game.act("WITHDRAW")
    game.enter()
    post_guard(game, slots[GUARD])
    return slots


def restage(game, cart_address, enemy_address, slots):
    """Start in walking phase and use actual native ticks to render the setup."""
    rivals = [(5, 8, 6, 13, 32, 2, slots[DRILL]),
              (7, 8, 1, 6, 32, 2, slots[DRILL]),
              (8, 8, 7, 19, 32, 2, slots[DRILL])]
    flat = [byte for rival in rivals for byte in rival]
    game.m[enemy_address:enemy_address+len(flat)] = flat
    game.m[cart_address:cart_address+7] = [7,8,2,0,3,0x3f,slots[SECOND_DRILL]]
    tick = game.lens.snapshot().mine["tick"]
    game.tick(tick+1)
    return rivals

def run(rom, folder, phases):
    import deep_test
    from deep_test import Deep, Lens, Run
    from native import (
        BYTE_FIELDS, ENEMY_COUNT, ENEMY_FIELDS, LAYOUT_SIZE,
        MACHINE_FIELDS, MAX_MACHINES, WORD_FIELDS,
    )

    class Probe(Deep):
        def __init__(self):
            Run.__init__(self, folder, rom=rom)
            deep_test.ROM = rom
            self.lens = Lens(self)
            self.orders = []
            self.mine_views = {}

        def capture(self, name):
            pass

    game = Probe()
    try:
        slots = prepare(game)
        game.goto(*DRILL)
        # Keep the same camera and two lens changes as the 24-machine LCD fixture.
        game.wait(game.settled_mine, 180)
        game.zoom()
        game.wait(game.settled_mine, 180)
        game.zoom()
        machine_address = game.sim + 2 * len(WORD_FIELDS) + len(BYTE_FIELDS)
        cart_address = machine_address + len(MACHINE_FIELDS) * MAX_MACHINES
        enemy_address = game.sim + LAYOUT_SIZE - ENEMY_COUNT * len(ENEMY_FIELDS)
        restage(game, cart_address, enemy_address, slots)
        game.wait(game.settled_mine, 180)
        view = game.lens.view()
        model = game.lens.snapshot()
        enemies = [enemy for enemy in model.enemies if enemy["kind"]]
        assert len(model.machines) == 24
        assert {enemy["kind"] for enemy in enemies} == {1, 6, 7}
        assert any(cart["phase"] for cart in model.carts)
        assert view["reticle"] == list(DRILL)
        assert view["scale"] == 1 and not view["fallback_reason"] and not view["panel"]
        fixture = io.BytesIO()
        game.p.save_state(fixture)
        trials = []
        for gap in (1, 4):
            for phase in range(phases):
                fixture.seek(0)
                game.p.load_state(fixture)
                if phase:
                    game.p.tick(phase, render=False, sound=False)
                moves = []
                for press in range(6):
                    for frame in range(4 + gap):
                        if frame == 0:
                            game.p.button_press("down")
                        if frame == 4:
                            game.p.button_release("down")
                        before = list(game.m[game.ui:game.ui + 2])
                        game.p.tick(1, render=False, sound=False)
                        after = list(game.m[game.ui:game.ui + 2])
                        if after != before:
                            moves.append([press * (4 + gap) + frame + 1, after])
                game.p.tick(15, render=False, sound=False)
                final = game.lens.view()
                presses_seen = [(frame - 1) // (4 + gap) for frame, _ in moves]
                pass_ = final["reticle"] == EXPECTED and presses_seen == list(range(6))
                trials.append(dict(phase=phase, gap=gap, moves=moves,
                                   reticle=final["reticle"], tick=final["tick"], pass_=pass_))
        counts = Counter(t["gap"] for t in trials if t["pass_"])
        return dict(
            rom_sha256=sha256(rom.read_bytes()).hexdigest(),
            symbols_sha256=sha256(rom.with_suffix(".noi").read_bytes()).hexdigest(),
            initial=view, machines=len(model.machines), enemies=enemies,
            phases=phases, successes={gap: counts[gap] for gap in (1, 4)}, trials=trials,
        )
    finally:
        game.p.stop(save=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mine", type=Path, required=True, help="Built project's mine directory")
    parser.add_argument("--rom", type=Path, required=True, help="Candidate ROM with adjacent .noi")
    parser.add_argument("--baseline", type=Path, help="Optional baseline ROM with adjacent .noi")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--phases", type=int, default=24)
    args = parser.parse_args()
    if args.phases < 1:
        parser.error("--phases must be positive")
    os.environ["UNDERTAKING_HOURS"] = "1"
    os.environ.pop("UNDERTAKING_TRIAL", None)
    mine = args.mine.resolve()
    sys.path[:0] = [str(mine / "campaign"), str(mine / "tools/replay")]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    reports = {}
    if args.baseline:
        reports["baseline"] = run(args.baseline.resolve(), args.out.parent, args.phases)
    reports["candidate"] = run(args.rom.resolve(), args.out.parent, args.phases)
    args.out.write_text(json.dumps(reports, indent=2) + "\n")
    for name, report in reports.items():
        for gap, passed in report["successes"].items():
            print(f"{name} {gap} released LCD frames {passed}/{args.phases}")
    return not all(t["pass_"] for t in reports["candidate"]["trials"])


if __name__ == "__main__":
    sys.exit(main())
