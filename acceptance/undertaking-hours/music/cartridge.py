#!/usr/bin/env python3
"""Follow the audio path on a linked Hours ROM using the pad and real PCM."""

import argparse
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

from pyboy import PyBoy

from record import RATE, assert_silent, pcm_stats

MINE = Path(__file__).resolve().parents[3] / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"


class Audio:
    def __init__(self, *args, **kw):
        kw.update(sound_emulated=True, sound_sample_rate=RATE)
        self.emulator = PyBoy(*args, **kw)

    def __getattr__(self, name):
        return getattr(self.emulator, name)

    def tick(self, frames, render, sound):
        return self.emulator.tick(frames, render, True)


def replay(rom, out):
    import qualify_rom

    symbols = qualify_rom.read_symbols
    with patch.object(qualify_rom, "read_symbols", lambda path: symbols(rom.with_suffix(".noi"))):
        import playtest as game

    class ListeningRun(game.Run):
        def __init__(self):
            with patch.object(game, "PyBoy", Audio):
                super().__init__(out, rom=rom)

        def capture(self, name):
            self.captures[name] = self.p.frame_count

        def listen(self, frames):
            samples = []
            for _ in range(frames):
                self.advance(1)
                samples.append((self.p.sound.ndarray.copy(), self.m[0xff26]))
            return samples

        def lens(self, scale):
            self.buttons.append((self.p.frame_count, "a+b"))
            self.p.button_press("a")
            self.advance(1)
            self.p.button_press("b")
            self.advance(10)
            self.p.button_release("a")
            self.p.button_release("b")
            self.wait(lambda: self.m[self.s["_mine_frame_settled"]] and
                      self.m[self.s["_mine_zoom_request"]] == scale, 100)
            assert self.house(game.intro.PAGE) == game.intro.FIELD and self.m[self.ui+5] == 0

        def field(self):
            if self.page == "DESK":
                self.back("MINE")
            self.pick("OP_ENTER", target="field")
            self.wait(lambda: self.m[self.s["_mine_frame_settled"]], 100)
            assert self.m[self.ui+1] == 4

        def pause_tail(self):
            self.tap("start", duration=24)
            assert self.m[self.ui+4] == 2
            tick = self.state(game.intro.CLOCK)
            self.advance(55)
            tail = self.listen(90)
            assert_silent(tail)
            assert self.state(game.intro.CLOCK) == tick
            self.tap("start", duration=24)
            return dict(silent_tail_frames=len(tail), simulation_tick=tick)

    run = ListeningRun()
    levels = {}
    try:
        run.launch()
        run.desk()
        _, levels["house"] = pcm_stats(run.listen(325))
        run.nav("CASES")
        _, levels["casebook"] = pcm_stats(run.listen(325))
        assert levels["house"]["pcm_sha256"] != levels["casebook"]["pcm_sha256"]
        run.back("DESK")
        run.field()
        assert run.m[run.s["_mine_zoom_request"]] == 1
        _, levels["surface_1x"] = pcm_stats(run.listen(180))
        pauses = {"surface_1x": run.pause_tail()}
        run.tap("down", duration=18)
        run.tap("down", duration=18)
        assert run.m[run.ui+1] > 4
        run.lens(3)
        _, levels["gallery_3x"] = pcm_stats(run.listen(180))
        pauses["gallery_3x"] = run.pause_tail()
        assert levels["surface_1x"]["pcm_sha256"] != levels["gallery_3x"]["pcm_sha256"]
        run.key("b", "MINE")
        run.key("start", "GUIDE")
        run.pick("OP_SOUND", target="GUIDE")
        assert run.r("muted")
        for name in ("muted_guide", "muted_surface_1x", "muted_gallery_3x"):
            if name == "muted_surface_1x":
                run.back("MINE")
                run.field()
                if run.m[run.s["_mine_zoom_request"]] == 3:
                    run.lens(1)
            if name == "muted_gallery_3x":
                run.tap("down", duration=18)
                run.tap("down", duration=18)
                assert run.m[run.ui+1] > 4
                run.lens(3)
            recording = run.listen(120)
            assert_silent(recording, powered_off=True)
            _, levels[name] = pcm_stats(recording)
        run.key("b", "MINE")
        run.key("start", "GUIDE")
        run.pick("OP_SOUND", target="GUIDE")
        assert not run.r("muted")
        _, levels["restored"] = pcm_stats(run.listen(150))
        assert levels["restored"]["peak"] >= 4 and 2 in levels["restored"]["channels"]
        assert all(levels[name]["peak"] >= 4 for name in ("house", "casebook", "surface_1x", "gallery_3x"))
        return dict(
            edition="House of Hours linked cartridge", rom_sha256=game.digest(rom),
            sample_rate=RATE, levels=levels, pauses=pauses, frames=run.p.frame_count, pad=run.buttons,
        )
    finally:
        run.p.stop(save=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    print(json.dumps(replay(args.rom, args.out), indent=2))
