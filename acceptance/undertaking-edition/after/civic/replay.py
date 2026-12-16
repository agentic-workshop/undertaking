#!/usr/bin/env python3
"""Replay the Council journey through native LCDs and Game Boy pad input."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path

from pyboy import PyBoy


JOURNALS = (Path(__file__).resolve().parents[3]
            / "undertaking-first-shift/lessons/checkpoints")
B5_BLINK = ((43, 15), (44, 15), (39, 19), (48, 19),
            (39, 20), (48, 20), (43, 24), (44, 24))


class Pad:
    def __init__(self, rom, journal, out):
        self.game = PyBoy(io.BytesIO(rom), ram_file=io.BytesIO(journal),
                          window="null", sound_emulated=False)
        self.game.set_emulation_speed(0)
        out.mkdir()
        self.out = out
        self.events = []
        self.lcd = {}
        self.checks = {}

    def wait(self, frames):
        self.game.tick(frames, True, False)

    def play(self, keys):
        for event in keys.split():
            key, _, duration = event.partition(":")
            frames = int(duration) if duration else 4
            if key == "wait":
                self.wait(frames)
                continue
            self.events.append({"frame": self.game.frame_count, "pad": key, "held": frames})
            buttons = key.split("+")
            for button in buttons:
                self.game.button_press(button)
            self.wait(frames)
            for button in buttons:
                self.game.button_release(button)
            self.wait(60)

    def capture(self, name, keys="", *, b5_map=False):
        self.play(keys)
        image = self.game.screen.image.convert("RGB")
        if image.size != (160, 144):
            raise AssertionError(f"{name} is not a native LCD")
        image.save(self.out / f"{name}.png")
        self.lcd[name] = {"frame": self.game.frame_count,
                          "pixels_sha256": sha256(image.tobytes()).hexdigest()}

        if b5_map:
            for position in B5_BLINK:
                image.putpixel(position, (0, 0, 0))
            self.lcd[name]["b5_masked_sha256"] = sha256(image.tobytes()).hexdigest()

    def same(self, original, returned, *, b5_map=False):
        field = "b5_masked_sha256" if b5_map else "pixels_sha256"
        matches = self.lcd[original][field] == self.lcd[returned][field]
        self.checks[returned] = {"matches": original, "equal": matches, "compared": field}
        if not matches:
            raise AssertionError(f"LCD changed after returning: {original} → {returned}")


def resume(pad):
    pad.play("wait:260 a wait:120 a wait:150")


def locate_council(pad):
    pad.capture("directory", "select down down down down down a")
    pad.capture("council-streets", "down down down down down down a")
    pad.capture("council-plan", "a+b wait:100")
    pad.capture("council-streets-return", "a+b wait:100")


def canvass(pad):
    pad.capture("manage-support", "down down a down")
    pad.capture("canvass-offer", "a")


def live(pad):
    resume(pad)
    pad.capture("exchange-streets")
    pad.capture("menu-controls", "start down down a")
    pad.play("b:65")
    locate_council(pad)
    pad.capture("city-council", "a a")
    pad.capture("live-votes", "a")
    pad.capture("standings", "a down down")
    pad.capture("support-definition", "a")
    pad.capture("same-support-link", "b")
    pad.same("standings", "same-support-link")
    pad.capture("held-exit-council", "a b:65")
    pad.capture("live-votes-return", "a a a")
    canvass(pad)
    pad.capture("canvass-terms", "right")
    pad.capture("canvass-election-link", "down")
    pad.capture("canvass-election-definition", "a")
    pad.capture("canvass-term-return", "b")
    pad.same("canvass-election-link", "canvass-term-return")
    pad.capture("core-from-terms", "select")
    pad.capture("terms-after-core", "b")
    pad.same("canvass-election-link", "terms-after-core")
    pad.capture("review-after-terms", "left")
    pad.same("canvass-offer", "review-after-terms")
    pad.capture("core-from-offer", "select")
    pad.capture("offer-after-core", "b")
    pad.same("canvass-offer", "offer-after-core")
    pad.capture("journal-from-offer", "start")
    pad.capture("controls-from-offer", "down down a")
    pad.capture("offer-after-journal", "b b")
    pad.same("canvass-offer", "offer-after-journal")
    pad.capture("warehouse-products", "select right right right down down a right down down down a")
    pad.capture("tonic-definition", "down a")
    pad.capture("offer-after-warehouse", "b b b b")
    pad.same("canvass-offer", "offer-after-warehouse")
    pad.capture("accounts-before-bell", "select a right a a")
    pad.capture("offer-after-accounts", "b b b b")
    pad.same("canvass-offer", "offer-after-accounts")
    pad.capture("canvass-unsigned", "b")
    pad.same("manage-support", "canvass-unsigned")
    pad.capture("canvass-reopened", "a")
    pad.same("canvass-offer", "canvass-reopened")
    pad.capture("wake", "a wait:100")
    pad.capture("glassworks-after-bell", "b")
    pad.capture("accounts-after-bell", "select a right a a")
    pad.capture("three-live-votes", "b b b b b")
    pad.capture("glassworks-after-standings", "up a a")
    pad.capture("provost-offer", "b b b down a")


def objective(pad):
    resume(pad)
    pad.capture("campaign-objective", "start down a")
    pad.capture("objective-vote-link", "down")
    pad.capture("objective-ward-votes", "a")
    pad.capture("glassworks-sheet", "down a a")
    pad.capture("objective-return", "b b b")
    pad.same("objective-vote-link", "objective-return")


def nested(pad):
    resume(pad)
    pad.play("start down down a b:65")
    locate_council(pad)
    pad.play("a a a")
    canvass(pad)
    pad.capture("core", "select")
    pad.capture("house-politics", "a right right down down down")
    pad.capture("politics-ward-votes", "a")
    pad.capture("politics-ward-standings", "a down")
    pad.capture("politics-council-votes-definition", "a")
    pad.capture("politics-term-return", "b")
    pad.same("politics-ward-standings", "politics-term-return")
    pad.capture("politics-votes-return", "b")
    pad.same("politics-ward-votes", "politics-votes-return")
    pad.capture("house-politics-return", "b")
    pad.same("house-politics", "house-politics-return")
    pad.capture("core-return", "b")
    pad.same("core", "core-return")
    pad.capture("offer-after-politics", "b")
    pad.same("canvass-offer", "offer-after-politics")
    pad.capture("politics-cancelled", "b")
    pad.same("manage-support", "politics-cancelled")


def remote(pad):
    resume(pad)
    pad.capture("nine-bells")
    pad.capture("remote-city-tip", "select down down a")
    pad.capture("remote-exchange-streets", "b")
    pad.capture("remote-plan", "a+b wait:100")
    pad.capture("remote-council-lot", "left left up up up up", b5_map=True)
    pad.capture("remote-council", "a")
    pad.capture("filed-votes", "down a")
    pad.capture("filed-standings", "a")
    pad.capture("remote-council-votes-definition", "a")
    pad.capture("remote-term-return", "b")
    pad.same("filed-standings", "remote-term-return")
    pad.capture("remote-held-exit", "a b:65", b5_map=True)
    pad.same("remote-council-lot", "remote-held-exit", b5_map=True)
    pad.capture("journey-tip", "a a")
    pad.capture("travel-offer", "b")
    pad.capture("travel-cancelled", "b")
    pad.same("remote-council", "travel-cancelled")
    pad.capture("remote-return-city", "b", b5_map=True)
    pad.same("remote-council-lot", "remote-return-city", b5_map=True)
    pad.capture("region-tip", "b")
    pad.capture("region-still-nine-bells", "b")


def run(rom, out, name, journal_name, route):
    journal = (JOURNALS / f"{journal_name}.sav").read_bytes()
    pad = Pad(rom, journal, out / name)
    try:
        route(pad)
    finally:
        pad.game.stop(save=False)
        (pad.out / "trace.json").write_text(json.dumps({
            "journal": journal_name, "journal_sha256": sha256(journal).hexdigest(),
            "rom_sha256": sha256(rom).hexdigest(),
            "events": pad.events, "lcd": pad.lcd, "checks": pad.checks,
        }, indent=2) + "\n")
    print(f"{name}: {len(pad.events)} pad inputs, {len(pad.lcd)} LCD captures, "
          f"{len(pad.checks)} return comparisons")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True)
    rom = args.rom.read_bytes()
    run(rom, args.out, "live", "one-more-vote", live)
    run(rom, args.out, "objective", "one-more-vote", objective)
    run(rom, args.out, "nested", "one-more-vote", nested)
    run(rom, args.out, "remote", "a-spare-hand", remote)


if __name__ == "__main__":
    main()
