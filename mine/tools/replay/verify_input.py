#!/usr/bin/env python3
"""Validate an archived input timeline with a second pad-only boot."""

import argparse
from collections import defaultdict
from dataclasses import asdict
import json
from pathlib import Path
import sys

from PIL import Image

sys.dont_write_bytecode = True
from native import MINE, Replay, digest, require


def verify(rom, record_path, replay_factory=Replay):
    record = json.loads(record_path.read_text())
    noi = rom.with_suffix(".noi")
    require(digest(rom) == record["rom"]["sha256"], "archived input belongs to a different ROM")
    require(digest(noi) == record["rom"]["noi_sha256"], "archived input belongs to different symbols")
    manifest_sha = record["model"].get("manifest_sha256")
    if manifest_sha:
        require(digest(record_path.parent / "transition-manifest.json") == manifest_sha,
                "archived input belongs to a different transition manifest")
    replay = replay_factory(rom, noi, record_path.parent)
    actions, checkpoints, pictures = defaultdict(list), defaultdict(list), defaultdict(list)
    for action in record["input_trace"]:
        actions[action["frame"]].append(action)
    for checkpoint in record["checkpoints"]:
        checkpoints[checkpoint["frame"]].append(checkpoint)
    for picture in record["captures"]:
        pictures[picture["frame"]].append(picture)
    render_frames = {frame - offset for frame in pictures for offset in (0, 1)}
    checked_frames, checked_states = [], []
    held = set()
    try:
        for frame in range(record["frames"] + 1):
            for action in actions[frame]:
                target = set(action["held"])
                for button in sorted(held - target):
                    replay.boy.button_release(button)
                for button in sorted(target - held):
                    replay.boy.button_press(button)
                held = target
            if checkpoints[frame]:
                require(replay.ready(), f"archived frame {frame} is not a settled checkpoint")
                observed = asdict(replay.snapshot())
                for checkpoint in checkpoints[frame]:
                    expected = {key: checkpoint[key] for key in observed}
                    require(observed == expected, f'checkpoint differs at frame {frame}, {checkpoint["name"]}')
                    if "topology_sha256" in checkpoint:
                        require(replay.topology_identity() == checkpoint["topology_sha256"],
                                f'world differs at frame {frame}, {checkpoint["name"]}')
                    if "view" in checkpoint:
                        require(asdict(replay.view()) == checkpoint["view"],
                                f'zoom readback differs at frame {frame}, {checkpoint["name"]}')
                    checked_states.append({"frame": frame, "name": checkpoint["name"]})
            for picture in pictures[frame]:
                image_path = record_path.parent / picture["file"]
                require(digest(image_path) == picture["sha256"], f"{image_path} hash differs from archive")
                actual = replay.boy.screen.image.convert("RGB").tobytes()
                with Image.open(image_path) as archived:
                    expected = archived.convert("RGB").tobytes()
                require(expected == actual, f"native pixels differ in {image_path} at frame {frame}")
                if manifest_sha and "sprites" in picture:
                    require(replay.oam()[0] == picture["sprites"],
                            f"hardware OAM differs in {image_path} at frame {frame}")
                if "view" in picture:
                    view = replay.view()
                    require(asdict(view) == picture["view"],
                            f"zoom readback differs in {image_path} at frame {frame}")
                    require(replay.registers() == picture["registers"] and replay.object_usage() == picture["object_usage"],
                            f"zoom registers or scanline OAM differ in {image_path} at frame {frame}")
                    if "field_map_patterns_sha256" in picture:
                        require(replay.field_pattern_identity(view) == picture["field_map_patterns_sha256"],
                                f"zoom tile-ring patterns differ in {image_path} at frame {frame}")
                checked_frames.append({"frame": frame, "file": picture["file"]})
            if frame < record["frames"]:
                require(replay.boy.tick(1, frame + 1 in render_frames, False), "PyBoy stopped early")
    finally:
        replay.boy.stop(save=False)
    return {
        "result": "pass",
        "rom_sha256": record["rom"]["sha256"],
        "input_record_sha256": digest(record_path),
        "emulator_frames": record["frames"],
        "native_images": checked_frames,
        "state_checkpoints": checked_states,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("--rom", type=Path, default=MINE / "build/ono-sendai-mine.gbc")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = json.dumps(verify(args.rom, args.record), indent=2) + "\n"
    if args.report:
        args.report.write_text(report)
    else:
        print(report, end="")


if __name__ == "__main__":
    main()
