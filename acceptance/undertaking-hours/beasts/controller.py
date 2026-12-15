#!/usr/bin/env python3
"""Save and reload a telegraphed shove in a linked House of Hours cartridge."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    mine = Path(__file__).resolve().parents[3] / "mine"
    os.environ["UNDERTAKING_HOURS"] = "1"
    os.environ["UNDERTAKING_TRIAL"] = "0"
    sys.path.insert(0, str(mine / "campaign"))
    from deep_test import Deep, Lens, ROM
    from native import ENEMY_COUNT, ENEMY_FIELDS, LAYOUT_SIZE
    from playtest import Run

    assert args.rom.read_bytes() == ROM.read_bytes()
    symbols = args.rom.with_suffix(".noi")
    assert symbols.read_bytes() == ROM.with_suffix(".noi").read_bytes()

    class Probe(Deep):
        def __init__(self, folder, ram=None):
            Run.__init__(self, folder, ram=ram)
            self.lens = Lens(self)

        def capture(self, name):
            pass

    # Park a vine on the starter west rail and aim the fungus toward the
    # drill. The simulation retains its own terrain, machines and freight.
    fixture = ((10, 8, 6, 13, 1, 2, 2), (9, 8, 2, 5, 64, 1, 2))
    game = Probe(args.out)
    try:
        game.launch()
        game.enter()
        offset = game.sim + LAYOUT_SIZE - ENEMY_COUNT * len(ENEMY_FIELDS)
        for index, value in enumerate(sum(fixture, ())):
            game.m[offset + index] = value
        windup = game.until(lambda field: field.enemies[0]["phase"] == 3, 3)
        assert windup.enemies[0]["target"] == 247 and windup.enemies[0]["timer"] == 8
        game.key("b", "MINE")
        archived = game.lens.snapshot()
        assert archived.enemies[0]["phase"] == 3 and archived.enemies[0]["target"] == 247
        assert archived.enemies[1]["x"] == 9
        turn = game.r("turn")
        game.save("mid-windup")
        saved, battery = game.stop()
    except BaseException:
        game.p.stop(save=False)
        raise
    assert any(record["version"] == 7 for record in saved["journal_records"]), saved

    restored_game = Probe(args.out, battery)
    try:
        restored_game.resume(turn)
        restored_game.enter()
        restored = restored_game.lens.snapshot()
        elapsed = restored.mine["tick"] - archived.mine["tick"]
        assert 0 <= elapsed < archived.enemies[0]["timer"], (archived, restored)
        for index in (0, 1):
            expected = dict(archived.enemies[index])
            expected["timer"] -= elapsed
            assert restored.enemies[index] == expected, (index, expected, restored.enemies[index])
        impact = restored_game.until(lambda field: field.enemies[1]["x"] == 8, 9)
        assert impact.mine["tick"] == restored.mine["tick"] + restored.enemies[0]["timer"]
        assert impact.enemies[0]["x"] == 10 and impact.enemies[0]["phase"] == 2
        assert impact.enemies[1]["y"] == 8 and impact.enemies[1]["hp"] == 5
        freight = (sum(m["ore"] for m in impact.machines) + sum(c["load"] for c in impact.carts)
                   + impact.lift["load"] + impact.mine["crane_load"] + impact.mine["truck_load"])
        assert freight + impact.mine["sold"] == impact.mine["extracted"]
        evidence = dict(
            rom_sha256=sha256(args.rom.read_bytes()).hexdigest(),
            symbols_sha256=sha256(symbols.read_bytes()).hexdigest(),
            seed=hex(impact.mine["seed"]), fixture=fixture,
            save_pad=saved["pad"], restore_pad=restored_game.buttons,
            journal_records=saved["journal_records"],
            samples={name: dict(tick=sample.mine["tick"], enemies=sample.enemies)
                     for name, sample in (("windup", windup), ("archived", archived),
                                          ("restored", restored), ("impact", impact))},
            freight=dict(held=freight, sold=impact.mine["sold"], extracted=impact.mine["extracted"]),
        )
        (args.out / "controller.json").write_text(json.dumps(evidence, indent=2) + "\n")
        print(f"V7 journal saved and restored wind-up at tick {restored.mine['tick']}; "
              f"vine moved (9,8) to (8,8) at tick {impact.mine['tick']}.")
    finally:
        restored_game.p.stop(save=False)


if __name__ == "__main__":
    main()
