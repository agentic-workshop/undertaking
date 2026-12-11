#!/usr/bin/env python3
"""Deliver real D-pad taps at each of 24 LCD offsets, including unfinished views."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "visual"))
from replay_surface import refresh, run_tap, staged_cart


class PhasePlayback(refresh.Playback):
    deliver_immediately = False

    def render_settled(self, minimum_frames=2):
        if not self.deliver_immediately:
            super().render_settled(minimum_frames)


def measure(rom, directory):
    cases = []
    for x, y, button in ((4, 6, "down"), (4, 7, "up"), (17, 6, "down"),
                         (17, 7, "up"), (10, 7, "down")):
        replay = PhasePlayback(rom, directory)
        try:
            replay.enter_field()
            replay.switch_zoom(3)
            replay.field_position(x, 0)
            for row in range(y):
                run_tap(replay, f"approach-{row}", "down")
            replay.render_settled()
            base = replay.checkpoint()
            for phase in range(24):
                replay.restore(base)
                for _ in range(phase):
                    replay.frame_advance(render=True)
                replay.deliver_immediately = True
                try:
                    trial, _, _ = run_tap(replay, f"{x}-{y}-{button}-{phase}", button)
                finally:
                    replay.deliver_immediately = False
                cases.append({key: trial[key] for key in (
                    "name", "sites", "direction", "first_sampled", "first_useful", "first_useful_kind",
                    "first_complete_destination", "field_or_gauges_lost", "split_scanline_scroll")})
        finally:
            replay.boy.stop(save=False)
    return cases


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("rom", type=Path)
    args.add_argument("expected_rom_sha256")
    args.add_argument("expected_noi_sha256")
    args.add_argument("out", type=Path)
    options = args.parse_args()
    with TemporaryDirectory(prefix="undertaking-phase-") as directory:
        staged, _ = staged_cart(options.rom, (options.expected_rom_sha256, options.expected_noi_sha256),
                                "candidate", Path(directory))
        trials = measure(staged, Path(directory))
    response = max(t["first_useful"] or 999 for t in trials)
    destination = max(t["first_complete_destination"] or 999 for t in trials)
    passed = (len(trials) == 120 and response <= 6 and destination <= 8
              and all(not (t["field_or_gauges_lost"] or t["split_scanline_scroll"]) for t in trials))
    receipt = {"rom_sha256": options.expected_rom_sha256, "noi_sha256": options.expected_noi_sha256,
               "verdict": "pass" if passed else "fail", "trials": len(trials),
               "worst_first_response": response, "worst_destination": destination, "cases": trials}
    with options.out.open("x") as output:
        json.dump(receipt, output, separators=(",", ":"))
        output.write("\n")
    print(receipt["verdict"], len(trials), response, destination)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
