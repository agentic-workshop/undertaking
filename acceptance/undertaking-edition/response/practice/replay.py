#!/usr/bin/env python3
"""Create and verify the ONO-289 drill-hand practice journal using the pad."""

import argparse
from binascii import crc_hqx
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
MINE = ROOT / "mine"
sys.dont_write_bytecode = True
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

import deep_test
from native import CONTEXT, INFO
from playtest import Run, TABLE, digest, intro, journal_records

DEED = 0x51A7
DRILL = (7, 8)
DRILL_SLOT = 2
SAVE_TICK = 419
LAST_TICK = 537
SAVE_NAME = "before-the-fungus.sav"
RESPONSE = 0xDC50
RESPONSE_HITS = 0xDC69
SPEECH = 0xDC70
WORK, AIM, STRIKE, RETURN = range(4)
RUNNING, BLOCKED = 1, 2
DESTROYED = 4


def load_lines():
    source = (MINE / "campaign/menu/voices-lines.mjs").read_text()
    catalogue = json.loads(source.split("export default", 1)[1].strip().removesuffix(";"))
    return dict(enumerate(((group, words) for group, block in catalogue.items()
                           for words in block["short"]), 1))


class Practice(deep_test.Deep):
    def __init__(self, out, rom, battery=None):
        Run.__init__(self, out, ram=battery, rom=rom)
        deep_test.ROM = rom
        self.lens = deep_test.Lens(self)
        self.hours_base = self.s["_realm"] + TABLE["Realm"]["hours"][0]
        self.lines_by_id = load_lines()

    def zoom(self):
        self.buttons.append((self.p.frame_count, "a+b"))
        self.p.button("a", delay=4)
        self.p.button("b", delay=4)
        self.wait(lambda: self.settled_mine() and self.lens.view()["scale"] == 3, 240)

    def readiness(self):
        state = self.lens.snapshot()
        crew = self.hours_base + TABLE["Hours"]["crew"][0]
        assert len(state.machines) == 3 and state.machines[DRILL_SLOT] == state.machine(*DRILL)
        assert not any(enemy["hp"] for enemy in state.enemies)
        return dict(
            shift=self.r("turn"), quarter=self.read("Hours", self.hours_base, "quarter"),
            seed=f'{self.r("seed"):04X}', field_tick=state.mine["tick"],
            pit_cash=state.mine["cash"], hands=self.read("HoursCrew", crew, "hands"),
            assigned=self.read("HoursCrew", crew, "assigned"), labour=state.mine["labour_service"],
            drill_hp=state.machines[DRILL_SLOT]["hp"], ore_cut=state.mine["extracted"],
            ore_sold=state.mine["sold"], wages_paid=state.mine["wages_paid"],
        )

    def sample(self):
        state = self.lens.snapshot()
        mine, drill, fungus = state.mine, state.machines[DRILL_SLOT], state.enemies[0]
        phase = (self.m[1, RESPONSE + DRILL_SLOT] >> 4) & 7
        line, x, y, station = self.m[1, SPEECH:SPEECH + 4]
        speech = None
        if line:
            group, words = self.lines_by_id[line]
            assert [x, y, station] == [*DRILL, DRILL_SLOT]
            speech = dict(group=group, words=words)
        return dict(
            tick=mine["tick"], phase=RETURN if phase == 4 else phase,
            response_hits=self.m[1, RESPONSE_HITS], drill_hp=drill["hp"],
            drill_phase=drill["phase"], drill_timer=drill["timer"], extracted=mine["extracted"],
            species=fungus["kind"], fungus_hp=fungus["hp"], fungus_phase=fungus["phase"],
            fungus_position=[fungus["x"], fungus["y"]], fungus_target=fungus["target"],
            labour=mine["labour_service"], speech=speech,
        )

    def speech_drawn(self):
        objects = self.m[0xFE00:0xFEA0]
        for y, x, tile, attr in zip(objects[::4], objects[1::4], objects[2::4], objects[3::4]):
            if 8 < y < 160 and 0 < x < 168 and 64 <= tile < 80 and attr == 12:
                return True
        return False

    def field_capture(self, name, scale, observation):
        assert self.lens.view()["reticle"] == list(DRILL)
        assert self.lens.view()["scale"] == scale
        assert self.lens.view()["hud"] == 128
        self.capture(name)
        assert self.captures[name]["tick"] == observation["tick"]
        self.captures[name]["observation"] = observation


def sign(rom, out, destination):
    game = Practice(out / "creation", rom)
    try:
        game.launch(seed=DEED)
        game.enter()
        game.goto(*DRILL)
        game.tick(SAVE_TICK)
        game.key("b", "MINE")
        opening = game.readiness()
        assert opening["field_tick"] == SAVE_TICK and opening["drill_hp"] == 12
        assert opening["hands"] == 1 and opening["assigned"] == 1 << DRILL_SLOT and opening["labour"]
        game.save("signed")
    finally:
        trace, battery = game.stop()

    assert len(battery) == 8192
    [record] = journal_records(battery)
    assert record["number"] == 0 and record["version"] == 7 and record["turn"] == opening["shift"]
    header = battery[4080:4096]
    assert header[3] ^ header[4] == 255 and header[9] == 0x7C
    crc = crc_hqx(header[7:13], crc_hqx(battery[:record["size"]], 0xFFFF) ^ header[3] ^ header[2])
    assert int.from_bytes(header[5:7], "little") == crc
    destination.write_bytes(battery)
    return opening, record, trace


def play(rom, out, battery, opening, scale):
    game = Practice(out / f"{scale}x", rom, battery)
    try:
        game.resume(opening["shift"])
        assert game.page == "MINE" and game.r("where") == 0 and game.readiness() == opening
        assert "Enter live mine" in game.lines()
        game.enter()
        assert game.lens.view()["reticle"] == [10, 4]
        game.goto(*DRILL)
        if scale == 3:
            game.zoom()

        game.advance(1)
        initial = game.sample()
        game.field_capture("before-contact", scale, initial)
        history = [initial]
        speech = {}
        while history[-1]["tick"] < LAST_TICK:
            previous = history[-1]
            game.tick(previous["tick"] + 1)
            # The settled field flag arrives before PyBoy exposes that LCD frame.
            game.advance(1)
            current = game.sample()
            assert current["tick"] == previous["tick"] + 1
            history.append(current)
            for name, visible in (
                ("fungus-arrives", current["species"] == 1),
                ("hand-aims", current["phase"] == AIM),
                ("hand-strikes", current["phase"] == STRIKE and current["fungus_position"] == [8, 8]),
                ("drill-hit", current["drill_hp"] < previous["drill_hp"]),
                ("fungus-falls", current["fungus_phase"] == DESTROYED),
                ("hand-returns", current["phase"] == RETURN),
                ("drill-resumes", current["drill_phase"] == RUNNING and previous["phase"] == RETURN),
                ("new-ore", current["extracted"] > previous["extracted"]
                 and "drill-resumes" in game.captures),
            ):
                if visible and name not in game.captures:
                    game.field_capture(name, scale, current)
            line = current["speech"]
            if line and line["group"] in ("fungus", "strike", "panic", "after_fight"):
                group = line["group"]
                if group not in speech and game.speech_drawn():
                    speech[group] = dict(tick=current["tick"], words=line["words"])
                    game.field_capture(f"speech-{group}", scale, current)

        assert len([step for step in history if step["response_hits"]]) == 6
        assert all(step["labour"] == 1 for step in history)
        assert all(step["drill_phase"] == BLOCKED for step in history if step["phase"] != WORK)
        assert {"fungus", "panic", "after_fight"} <= speech.keys(), speech
        assert {"hand-aims", "hand-strikes", "drill-hit", "fungus-falls", "hand-returns",
                "drill-resumes", "new-ore"} <= game.captures.keys()
        final = history[-1]
        assert final["drill_hp"] == 4 and final["fungus_hp"] == 0 and final["drill_phase"] == RUNNING
        assert game.pad("a") == CONTEXT
        game.focus("INSPECT")
        assert game.pad("a") == INFO
        game.capture("drill-info")
        return dict(scale=scale, controller=game.buttons, captures=game.captures, speech=speech,
                    hits=[step["tick"] for step in history if step["response_hits"]],
                    initial=initial, final=final)
    finally:
        game.p.stop(save=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True, help="Linked ROM beside its .noi file")
    parser.add_argument("--out", type=Path, required=True, help="Directory for the practice save and evidence")
    args = parser.parse_args()
    rom, out = args.rom.resolve(), args.out.resolve()
    destination = out / SAVE_NAME
    opening, slot, creation = sign(rom, out, destination)
    battery = destination.read_bytes()
    views = [play(rom, out, battery, opening, scale) for scale in (1, 3)]
    assert views[0]["hits"] == views[1]["hits"]
    assert views[0]["final"] == views[1]["final"]
    assert destination.read_bytes() == battery
    report = dict(
        feature="ONO-289", rom_sha256=digest(rom), pyboy=version("pyboy"),
        starter_save=SAVE_NAME, journal_sha256=digest(destination), journal_bytes=len(battery),
        signed_slot=slot, checkpoint=opening, creation=creation, restored=views,
    )
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"Verified {SAVE_NAME} at shift {opening['shift']} tick {opening['field_tick']} in both views.")


if __name__ == "__main__":
    main()
