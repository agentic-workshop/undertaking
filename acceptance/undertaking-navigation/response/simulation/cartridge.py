#!/usr/bin/env python3
"""Compare the same posted-hand encounter in both field lenses."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
COMBINED = run_path(str(HERE.parents[1] / "combined/replay.py"))
Replay = COMBINED["Replay"]
switch = COMBINED["switch"]
wait_tick = COMBINED["wait_tick"]
INITIAL_HP = 3
SHOT_TICKS = (3, 15, 27)
# The packed active-field cache is private to the game. This replay only reads it.
DRILL_RESPONSE = 0xDC50 + COMBINED["DRILL_SLOT"]
RESPONSE_HITS = 0xDC69


def run(rom, out, scale):
    game = Replay(out, rom)
    try:
        game.cold_opening()
        game.take_command()
        if scale == 3:
            switch(game, scale)
        game.goto(*COMBINED["ATTACKER"])
        wait_tick(game, 16)

        word, byte, machine = (COMBINED[k] for k in ("WORD_FIELDS", "BYTE_FIELDS", "MACHINE_FIELDS"))
        drill = (game.sim + 2 * len(word) + len(byte) +
                 COMBINED["DRILL_SLOT"] * len(machine))
        enemy = game.sim + COMBINED["LAYOUT_SIZE"] - COMBINED["ENEMY_COUNT"] * len(COMBINED["ENEMY_FIELDS"])
        # The opening deed may keep the slower trial drill cycle after its
        # first sale. Start one tick short of cutting in either cadence.
        before_cut = 26 if game.m[game.s["_trial_slow_field"]] else 17
        game.m[drill + machine.index("timer")] = before_cut
        game.m[game.s["_payroll_timer"]] = 4
        game.m[enemy:enemy + len(COMBINED["ENEMY_FIELDS"])] = [
            *COMBINED["ATTACKER"], COMBINED["FUNGUS"], INITIAL_HP,
            12, COMBINED["ATTACKING"], COMBINED["DRILL_SLOT"]
        ]
        base = game.lens.snapshot().mine
        pay = game.m[game.s["_hours_field_pay"]]
        trace = []
        for tick in range(1, 34):
            frames = game.tick_next()
            health = INITIAL_HP - sum(shot <= tick for shot in SHOT_TICKS)
            pose = (game.m[1, DRILL_RESPONSE] >> 4) & 7
            expected_pose = (2 if tick in SHOT_TICKS else 1 if tick < 27
                             else 3 if tick == 28 else 4 if tick == 29 else 0)
            current = game.lens.snapshot()
            assert (pose, game.attacker()["hp"]) == (expected_pose, health), (tick, pose, current.enemies)
            assert bool(game.m[1, RESPONSE_HITS] & 1) == (tick in SHOT_TICKS)
            extracted = base["extracted"] + (2 if tick >= 30 else 0)
            assert current.mine["extracted"] == extracted, (tick, extracted, current.mine, game.drill())
            assert current.mine["wages_paid"] == base["wages_paid"] + (pay if tick >= 4 else 0)
            assert game.drill()["hp"] == game.drill()["max_hp"] - 2 * (min(tick, 27) // 12)
            if tick < 27:
                assert game.attacker()["target"] == COMBINED["DRILL_SLOT"]
                assert game.drill()["timer"] == before_cut
            elif tick == 27:
                assert game.attacker()["phase"] == 4 and game.attacker()["timer"] == 6
            elif tick == 33:
                assert game.attacker()["phase"] == 0 and game.attacker()["kind"] == 0
            trace.append(dict(tick=tick, frames=frames, pose=pose, hp=health,
                              drill_hp=game.drill()["hp"], ore=current.mine["extracted"],
                              paid=current.mine["wages_paid"]))
        return trace
    finally:
        game.p.stop(save=False)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    records = {scale: run(args.rom.resolve(), args.out / f"{scale}x", scale) for scale in (1, 3)}
    outcomes = [[{k: v for k, v in row.items() if k != "frames"} for row in records[scale]]
                for scale in (1, 3)]
    assert outcomes[0] == outcomes[1]
    report = {"verdict": "pass", "rom_sha256": sha256(args.rom.read_bytes()).hexdigest(), "lenses": records}
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
