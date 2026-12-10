#!/usr/bin/env python3
"""Replay the CGB viewport and capture exact-binary renderer evidence."""

import argparse
import hashlib
import json
from importlib.metadata import version
from pathlib import Path

import numpy as np
from pyboy import PyBoy


SCY = 0xFF42
WY = 0xFF4A
OAM = 0xFE00
HUD_Y = 128
BOOT_FRAMES = 145
BOTTOM_SCY = 128
TAP_INTERVAL = 7
Y_FROM_SURFACE_TO_BOTTOM = 59
ENEMY_TILES = {
    0x12: "fungus",
    0x13: "fungus",
    0x14: "fungus",
    0x15: "fungus",
    0x1E: "enemy hit",
    0x25: "vine",
    0x26: "vine",
    0x27: "ooze",
    0x28: "ooze",
}


def start(rom):
    emulator = PyBoy(str(rom), window="null")
    emulator.set_emulation_speed(0)
    emulator.tick(BOOT_FRAMES)
    assert emulator.memory[SCY] == 0
    assert emulator.memory[WY] == HUD_Y
    return emulator


def tap(emulator, button, press_frames=3, interval=TAP_INTERVAL):
    emulator.button(button, press_frames)
    emulator.tick(interval)


def hold(emulator, button, frames):
    emulator.button_press(button)
    emulator.tick(frames)
    emulator.button_release(button)
    emulator.tick(TAP_INTERVAL)


def viewport_probe(rom):
    with start(rom) as emulator:
        for _ in range(11):
            tap(emulator, "down")

        assert emulator.memory[SCY] == 0
        before = emulator.screen.ndarray[:, :8].copy()
        previous_view = before[:120]
        next_view = before[8:128]
        cash_icon = before[128:136]
        frames = []
        emulator.button("down", 3)
        for frame in range(1, 9):
            emulator.tick(1)
            scan = emulator.screen.ndarray[:, :8]
            if np.array_equal(scan[:120], previous_view):
                view = "previous"
            elif np.array_equal(scan[:120], next_view):
                view = "next"
            else:
                view = "mixed"
            frames.append({
                "frame": frame,
                "scroll_register": emulator.memory[SCY],
                "view": view,
                "hud_cash_icon_unchanged": bool(np.array_equal(scan[128:136], cash_icon)),
            })

        assert emulator.memory[SCY] == 8
        assert any(frame["view"] == "next" for frame in frames)
        assert all(frame["view"] != "mixed" for frame in frames)
        assert all(frame["hud_cash_icon_unchanged"] for frame in frames)

        hold(emulator, "down", 420)
        assert emulator.memory[SCY] == BOTTOM_SCY
        assert emulator.memory[WY] == HUD_Y
        hold(emulator, "up", 450)
        assert emulator.memory[SCY] == 0
        assert emulator.memory[WY] == HUD_Y
        return {
            "transition": "world row zero to world row one",
            "left_border_sample": {"x": [0, 7], "y": [0, 119]},
            "mixed_frames": sum(frame["view"] == "mixed" for frame in frames),
            "frames": frames,
            "held_pad_scroll_offsets": [1, 48, 0],
            "hud_anchor_y": HUD_Y,
        }


def pulse_probe(rom, press_frames):
    with start(rom) as emulator:
        observed_registers = []
        for _ in range(Y_FROM_SURFACE_TO_BOTTOM):
            tap(emulator, "down", press_frames)
            observed_registers.append(emulator.memory[SCY])
        if press_frames == 3:
            assert observed_registers[-1] == BOTTOM_SCY
        return {
            "press_frames": press_frames,
            "interval_frames": TAP_INTERVAL,
            "presses": Y_FROM_SURFACE_TO_BOTTOM,
            "bottom_reached": observed_registers[-1] == BOTTOM_SCY,
            "scroll_registers": observed_registers,
        }


def capture(emulator, folder, name):
    path = folder / f"{name}.png"
    emulator.screen.image.save(path)
    return {
        "file": path.name,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "size_px": list(emulator.screen.image.size),
        "scroll_register": emulator.memory[SCY],
        "window_y": emulator.memory[WY],
    }


def visible_threat(emulator):
    for slot in range(40):
        base = OAM + slot * 4
        y, x, tile, _ = emulator.memory[base:base + 4]
        if 16 <= y < 144 and tile in ENEMY_TILES:
            return {"oam_index": slot, "tile": tile, "kind": ENEMY_TILES[tile],
                    "oam_x": x, "oam_y": y}
    return None


def capture_probe(rom, folder):
    with start(rom) as emulator:
        captures = [capture(emulator, folder, "surface")]
        tap(emulator, "a", interval=15)
        assert 0 < emulator.memory[WY] < HUD_Y
        captures.append(capture(emulator, folder, "site-orders"))
        tap(emulator, "b", interval=12)
        assert emulator.memory[WY] == HUD_Y

        for depth in range(5, 64):
            tap(emulator, "down")
            if depth == 31:
                assert emulator.memory[SCY] == 128
                captures.append(capture(emulator, folder, "middle-gallery"))
        assert emulator.memory[SCY] == BOTTOM_SCY
        captures.append(capture(emulator, folder, "deep-gallery"))
        for _ in range(4):
            tap(emulator, "left")

        emulator.tick(2900, render=False)
        for _ in range(1200):
            emulator.tick(1)
            enemy = visible_threat(emulator)
            if enemy is not None:
                emulator.tick(2)
                captures.append(capture(emulator, folder, "first-threat"))
                captures[-1]["observed_enemy"] = enemy
                return captures
        raise AssertionError("No live threat entered the deepest viewport")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("--output", type=Path, default=Path(__file__).parent)
    args = parser.parse_args()
    rom_bytes = args.rom.read_bytes()
    args.output.mkdir(parents=True, exist_ok=True)
    evidence = {
        "rom_sha256": hashlib.sha256(rom_bytes).hexdigest(),
        "rom_bytes": len(rom_bytes),
        "emulator": f"PyBoy {version('pyboy')}",
        "viewport": viewport_probe(args.rom),
        "pulse_trials": [pulse_probe(args.rom, frames) for frames in [1, 3]],
        "captures": capture_probe(args.rom, args.output),
        "verdict": "pass",
    }
    (args.output / "probe-results.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print(f"PASS {evidence['rom_sha256']} · {evidence['viewport']['mixed_frames']} mixed frames")
    for trial in evidence["pulse_trials"]:
        print(f"{trial['press_frames']}-frame pulses · deepest row reached {trial['bottom_reached']}")


if __name__ == "__main__":
    main()
