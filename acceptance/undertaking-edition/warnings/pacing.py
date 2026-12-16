#!/usr/bin/env python3
"""Run the field stress replay with consent and clean accounts during setup."""

from argparse import ArgumentParser
from importlib.util import module_from_spec, spec_from_file_location
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PROBE = HERE.parents[1] / "undertaking-hours/qualification/pacing/replay.py"


def stopped_plant_pattern(mine):
    with TemporaryDirectory(prefix="undertaking-pacing-") as generated:
        subprocess.run(["node", "campaign/mine/export.mjs", generated, "--hours"],
                       cwd=mine, check=True, capture_output=True, text=True)
        header = (Path(generated) / "hours_machinery.h").read_text()
    table = header.split("hours_plant_patterns[4][6] = {", 1)[1].split("};", 1)[0]
    rows = re.findall(r"\{ (.*?) \}", table)
    stop = [int(word, 16) & 2047 for word in re.findall(r"0x[0-9a-f]+", rows[3])]
    assert len(stop) == 6 and any(stop)
    return stop + [0, 0, 0]


def main():
    parser = ArgumentParser(add_help=False)
    parser.add_argument("--mine-source", type=Path, default=HERE.parents[2] / "mine")
    args, remaining = parser.parse_known_args()
    sys.argv[1:] = remaining
    spec = spec_from_file_location("hours_field_pacing", PROBE)
    probe = module_from_spec(spec)
    spec.loader.exec_module(probe)
    os.environ["UNDERTAKING_HOURS"] = "1"
    import deep_test
    from native import DISPATCH, FIELD
    from playtest import E
    from speech_check import SpeechCheck

    Deep = deep_test.Deep

    class FieldTrace(probe.Trace):
        def __init__(self, game, rom):
            super().__init__(game, rom)
            if "_speech_draw" in game.s:
                self.speech_slots = SpeechCheck(game.s, self.rom, args.mine_source).check

    class Pilot(Deep):
        def integrated(self):
            return "_menu_state" in self.s

        def key(self, button, expected=None, allow_error=False):
            super().key(button, expected, allow_error)
            if self.integrated() and self.settled():
                # Canvas tab and list movement are presented before a second
                # press. Leave time to release and settle the current frame.
                self.advance(36)

        def nav(self, page, arg=None):
            if self.integrated() and self.page == "MINE" and page == "CREWS":
                super().nav("WORKS", E["HOME_PIT"])
            super().nav(page, arg)

        def back(self, page=None):
            if self.integrated() and self.page == "CREWS" and page == "MINE":
                super().back("WORKS")
            super().back(page)

        def earn_at_house(self, amount):
            assert self.page == "MINE", self.dump()
            self.nav("SHIFT", 0)
            for _ in range(150):
                if self.r("cash") >= amount:
                    break
                self.act("WORK")
            assert self.r("cash") >= amount, self.dump()
            self.back("MINE")

        def capitalize(self, amount):
            if not self.integrated():
                return super().capitalize(amount)
            self.earn_at_house(amount)
            self.nav("WORKS", E["HOME_PIT"])
            while self.r("cash") >= 24:
                self.act("DEPOSIT")
            self.enter()

        def zoom(self):
            if not self.integrated():
                return super().zoom()
            scale = 4 - self.lens.view()["scale"]
            self.buttons.append((self.p.frame_count, "a+b", 8))
            for button in ("a", "b"):
                self.p.button(button, delay=8)
            self.advance(9)
            self.wait(lambda: self.settled_mine() and self.lens.view()["scale"] == scale, 180)

        def enter(self):
            if self.integrated() and self.page == "WORKS":
                self.back("MINE")
            super().enter()

        def act(self, action, arg=0, error=None):
            if self.integrated() and action == "WITHDRAW" and error is None:
                if self.lens.snapshot().mine["debt"]:
                    # The spent starter face cannot supply another freight
                    # receipt. Fund the crew and coal with actual House work.
                    self.back("MINE")
                    self.earn_at_house(96)
                    self.nav("WORKS", E["HOME_PIT"])
                    self.events.append([self.p.frame_count, "HOUSE WORK IN PLACE OF WITHDRAWAL",
                                        arg, self.r("turn"), self.r("cash")])
                    return
            return super().act(action, arg, error)

        def buy(self, name, x=None, y=None):
            if not self.integrated() and x is not None and self.lens.snapshot().mine["debt"]:
                self.wait(lambda: not self.lens.snapshot().mine["debt"], 2400)
            return super().buy(name, x, y)

        def pad(self, button):
            address = self.s.get("_ui_cash_warning")
            if button == "a" and address is not None and self.m[address] == 1:
                super().pad("down")
            return super().pad(button)

        def post_hand(self, station, other, hire):
            self.key("select", "DESK")
            site_palette = "_menu_region" in self.s
            if site_palette:
                self.tab(2)  # Work
                self.nav("CREWS", E["HOME_PIT"])
            else:
                self.pick("OP_SIGN_RULES", 0, target="field")  # OP_COMMAND in the integrated Core.
                assert self.m[self.ui + 5] == DISPATCH
                self.focus("CREW REGISTER")
                self.key("a", "CREWS")
            prefix = E["HOME_PIT"] << 6
            if hire:
                self.act("CREW", prefix | 48)
            if other is not None:
                self.act("CREW", prefix | (24 + other))
            self.act("CREW", prefix | station)
            if site_palette:
                self.back("DESK")
            self.back("field")
            if self.m[self.ui + 5] != FIELD:
                assert self.pad("b") == FIELD

    load_module = probe.load_module
    inspect_registry = probe.inspect_registry

    def load_with_controller(name, path):
        module = load_module(name, path)
        if name == "density_replay":
            previous = module.move_hand

            def move_hand(game, station, other=None, hire=False):
                if game.integrated():
                    game.post_hand(station, other, hire)
                else:
                    previous(game, station, other, hire)

            module.move_hand = move_hand
        return module

    def inspect_stopped_registry(game):
        result = inspect_registry(game)
        if "_hours_plant_reset" not in game.s:
            return result
        expected = [signal or body for signal, body in zip(
            stopped_plant_pattern(args.mine_source), result["turret_reference"])]
        matched = []
        missing = []
        for point in result["missing_expected_body"]:
            variants = result["mismatched_tile_keys"].get(f"{point[0]},{point[1]}", [])
            (matched if any(row["actual"] == expected for row in variants) else missing).append(point)
        result.update(
            machine_cells=sorted(result["machine_cells"]+matched), missing_expected_body=missing,
            turret_stopped_reference=expected, stopped_turret_cells=sorted(matched))
        return result

    deep_test.Deep = Pilot
    probe.Trace = FieldTrace
    probe.load_module = load_with_controller
    probe.inspect_registry = inspect_stopped_registry
    probe.main()


if __name__ == "__main__":
    main()
