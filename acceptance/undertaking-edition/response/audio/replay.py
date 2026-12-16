#!/usr/bin/env python3
"""Measure the active mine's contact accents on a linked Hours ROM."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
from runpy import run_path
import sys
from unittest.mock import patch
import wave

import numpy as np
from pyboy import PyBoy

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
MINE = HERE.parents[3] / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)
COMBINED = run_path(str(HERE.parents[1] / "combined/replay.py"))
Replay = COMBINED["Replay"]
CLOCK = COMBINED["intro"].CLOCK
RATE = 48000
HAND = (0x41, 0x2d)
PLANT = (0x42, 0x63)


def audible(*args, **options):
    options.update(sound_emulated=True, sound_sample_rate=RATE)
    return PyBoy(*args, **options)


class ListeningRun(Replay):
    def __init__(self, out, rom):
        self.noise = []
        self.pcm = {}
        self.bell = []
        self.recording = False
        with patch("playtest.PyBoy", audible):
            super().__init__(out, rom)
        bank = self.s["_score_field"] >> 16
        bank_data = rom.read_bytes()[bank * 0x4000:(bank + 1) * 0x4000]
        trigger = bytes.fromhex("3e c0 e0 23")
        assert bank_data.count(trigger) == 1
        self.p.hook_register(bank, 0x4000 + bank_data.index(trigger) + 2,
                             self.noise_trigger, None)

    def noise_trigger(self, _):
        # Observe the APU trigger write even if two accent writes share a frame.
        self.noise.append((self.p.frame_count, self.state(CLOCK),
                           self.m[0xff21], self.m[0xff22], self.m[0xff26] & 0x80))

    def advance(self, frames):
        for _ in range(frames):
            frame = self.p.frame_count
            self.p.tick(1, True, self.recording)
            if self.recording:
                status = self.m[0xff26]
                self.pcm[frame] = (self.p.sound.ndarray.copy(), status)
                if status & 2 and self.m[0xff17] == 0x51:
                    self.bell.append(frame)

    def accents(self, start):
        return [event for event in self.noise[start:] if event[2:4] in (HAND, PLANT)]

    def prepare(self, scale, muted=False, field_tick=16):
        self.cold_opening()
        if muted:
            self.key("start", "GUIDE")
            self.pick("OP_SOUND", target="GUIDE")
            assert self.r("muted")
            self.back("MINE")
        self.take_command()
        if scale == 3:
            COMBINED["switch"](self, scale)
        self.goto(*COMBINED["ATTACKER"])
        COMBINED["wait_tick"](self, field_tick)
        self.recording = True
        assert not any(enemy["kind"] for enemy in self.lens.snapshot().enemies)

    def fixture_attacks(self, count, timer, hp):
        fields = COMBINED["ENEMY_FIELDS"]
        enemy = self.sim + COMBINED["LAYOUT_SIZE"] - COMBINED["ENEMY_COUNT"] * len(fields)
        for i in range(count):
            address = enemy + i * len(fields)
            self.m[address:address + len(fields)] = [
                *COMBINED["ATTACKER"], COMBINED["FUNGUS"], hp, timer,
                COMBINED["ATTACKING"], COMBINED["DRILL_SLOT"],
            ]

    def samples(self, first, length):
        return np.concatenate([self.pcm[frame][0] for frame in range(first, first + length)])

    def witness(self, label, event):
        frame, tick, envelope, noise, power = event
        assert power == 0x80
        length = 7
        assert any(self.pcm[i][1] & 8 for i in range(frame, frame + length))
        sample = self.samples(frame, length)
        assert np.array_equal(sample[:, 0], sample[:, 1])
        peak = int(np.ptp(sample))
        assert 3 <= peak <= 24
        wav = self.out / f"{label}.wav"
        with wave.open(str(wav), "wb") as audio:
            audio.setparams((2, 1, RATE, 0, "NONE", "not compressed"))
            audio.writeframes((sample.astype(np.int16) + 128).astype(np.uint8).tobytes())
        return dict(frame=frame, tick=tick, envelope=envelope, noise=noise,
                    pcm_peak_to_peak=peak, wav=wav.name,
                    wav_sha256=sha256(wav.read_bytes()).hexdigest())


def combat(game, scale):
    game.prepare(scale)
    game.fixture_attacks(count=1, timer=12, hp=3)
    baseline = game.state(CLOCK)
    hp = game.drill()["hp"]
    beats = {3: HAND, 12: PLANT, 15: HAND, 24: PLANT, 27: HAND}
    intervals, events = [], []
    for relative in range(1, 34):
        previous = len(game.noise)
        intervals.append(game.tick_next())
        assert game.attacker()["hp"] == 3 - sum(t <= relative for t in (3, 15, 27))
        assert game.drill()["hp"] == hp - 2 * sum(t <= relative for t in (12, 24))
        heard = game.accents(previous)
        expected = beats.get(relative)
        if expected:
            assert len(heard) == 1 and heard[0][1:4] == (baseline + relative, *expected), heard
            assert len(game.noise[previous:]) == 1, game.noise[previous:]
            events.extend(heard)
        else:
            assert not heard, heard
    assert max(intervals) <= 24, intervals
    hand = game.witness("hand-contact", events[0])
    plant = game.witness("plant-contact", events[1])
    assert hand["wav_sha256"] != plant["wav_sha256"]
    return dict(ready_to_ready_lcd_frames=intervals, hand=hand, plant=plant,
                all_contact_ticks=[event[1] for event in events])


def shared_contact(game):
    # Place three plant strikes and one hand strike on the live shift bell.
    game.prepare(3, field_tick=61)
    game.fixture_attacks(count=3, timer=3, hp=6)
    start = len(game.noise)
    base = game.state(CLOCK)
    hp = game.drill()["hp"]
    game.tick_next()
    game.tick_next()
    assert not game.accents(start)
    game.tick_next()
    assert game.attacker()["hp"] == 5 and game.drill()["hp"] == hp - 6
    heard = game.accents(start)
    assert len(heard) == 1 and heard[0][1:4] == (base + 3, *PLANT), heard
    assert sum(event[1] == base + 3 for event in game.noise[start:]) == 1
    assert game.pad("a") == COMBINED["CONTEXT"]
    frozen = game.frozen()
    game.focus("INFO")
    assert game.pad("a") == COMBINED["INFO"]
    game.focus("FUNGUS #1")
    game.press("a")
    game.wait(lambda: game.page == "MANUAL" and (game.settled() or game.tip()), 180)
    if game.tip():
        game.key("a", "MANUAL")
    assert game.u("ref") == COMBINED["FUNGUS_REFERENCE"]
    game.advance(90)
    assert game.frozen() == frozen
    assert game.accents(start) == heard
    game.close_creature_card(frozen)
    for _ in range(4):
        game.tick_next()
    assert game.accents(start) == heard
    assert 4 <= len(game.bell) <= 7, game.bell
    return dict(**game.witness("shared-contact", heard[0]), simultaneous_plant_hits=3,
                simultaneous_hand_hits=1, inspection_hold_frames=90, bell_frames=game.bell)


def muted(game):
    game.prepare(1, muted=True)
    game.fixture_attacks(count=1, timer=5, hp=6)
    start = len(game.noise)
    hp = game.drill()["hp"]
    for _ in range(6):
        game.tick_next()
    assert game.attacker()["hp"] == 5 and game.drill()["hp"] == hp - 2
    assert not game.noise[start:]
    assert game.pcm
    assert all(status & 0x8f == 0 and not sample.any() for sample, status in game.pcm.values())
    return dict(silent_lcd_frames=len(game.pcm), plant_hits=1, hand_hits=1)


def pause(game):
    game.prepare(1)
    before = len(game.noise)
    clock = game.frozen()
    identity = game.identity()
    game.key("start", "GUIDE")
    assert game.u("tab") == 0 and game.find("OP_SAVE", 0) is not None, game.dump()
    assert game.frozen() == clock
    game.advance(48)
    frame = game.p.frame_count
    game.advance(90)
    assert game.frozen() == clock
    assert all(event[0] < frame for event in game.noise[before:])
    assert not game.samples(frame, 90).any()
    game.press("b")
    game.wait(game.settled_mine, 180)
    assert game.m[game.ui + 4:game.ui + 6] == [COMBINED["ACTIVE"], COMBINED["FIELD"]]
    assert game.frozen() == clock and game.identity() == identity
    game.tick_next()
    return dict(silent_lcd_frames=90, frozen_tick=clock["tick"])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rom, out = args.rom.resolve(), args.out.resolve()
    cases = {"overview": lambda game: combat(game, 1), "detail": lambda game: combat(game, 3),
             "shared-contact": shared_contact, "muted": muted, "pause": pause}
    observations = {}
    for name, case in cases.items():
        game = ListeningRun(out / name, rom)
        try:
            observations[name] = case(game)
        finally:
            game.p.stop(save=False)
    report = dict(verdict="pass", rom_sha256=sha256(rom.read_bytes()).hexdigest(),
                  sample_rate=RATE, pyboy=version("pyboy"), observations=observations)
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
