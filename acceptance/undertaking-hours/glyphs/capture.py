#!/usr/bin/env python3
"""Check the production letterpress on an isolated native CGB fixture."""
import argparse
from pathlib import Path

from pyboy import PyBoy


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    emu = PyBoy(str(args.rom), window="null", sound_emulated=False)
    emu.set_emulation_speed(0)

    def frame():
        image = emu.screen.image.convert("RGB")
        assert image.size == (160, 144)
        return image

    def wait_for(status):
        for _ in range(400):
            emu.tick(1, True)
            code = emu.memory[0xC7C0]
            assert code < 0x80, f"native compositor assertion {code:#x}"
            if code == status:
                emu.tick(2, True)
                return
        raise AssertionError(f"fixture did not reach state {status}")

    def press(button, status=None):
        emu.button_press(button)
        emu.tick(6, True)
        emu.button_release(button)
        emu.tick(6, True)
        if status is not None:
            wait_for(status)

    def silhouette(image, y):
        return tuple(image.getpixel((x, row)) != background for row in range(y, y + 7) for x in range(14, 22))

    try:
        wait_for(1)
        exchange = frame()
        background = exchange.getpixel((0, 0))
        exchange.save(args.out / "exchange.png")
        marks = [silhouette(exchange, 32 + 8 * n) for n in range(7)]
        assert all(any(mark) for mark in marks)
        assert len(set(marks)) == 7
        assert silhouette(exchange, 96) not in marks and any(silhouette(exchange, 96))
        assert exchange.getpixel((157, 8)) != background
        assert exchange.getpixel((156, 52)) == background
        assert exchange.getpixel((156, 53)) != background
        assert exchange.getpixel((156, 93)) != background
        assert exchange.getpixel((156, 94)) == background
        assert exchange.getpixel((157, 135)) != background
        assert exchange.getpixel((157, 136)) == background

        press("down")
        moved = frame()
        assert silhouette(moved, 32) == marks[0] and silhouette(moved, 40) == marks[1]
        assert moved.crop((14, 32, 80, 40)).tobytes() != exchange.crop((14, 32, 80, 40)).tobytes()
        assert moved.crop((14, 40, 80, 48)).tobytes() != exchange.crop((14, 40, 80, 48)).tobytes()

        press("right", 2)
        inventory = frame()
        inventory.save(args.out / "inventory.png")
        assert inventory.getpixel((157, 135)) == background
        assert inventory.crop((0, 0, 160, 8)).tobytes() != exchange.crop((0, 0, 160, 8)).tobytes()
        assert [silhouette(inventory, 32 + 8 * n) for n in range(7)] == marks

        press("up", 3)
        press("left", 4)
        assert frame().tobytes() == exchange.tobytes()
    finally:
        emu.stop(save=False)
    print("Native CGB fixture passed glyphs, cursor ink, tabs, track and map cache checks.")


if __name__ == "__main__":
    main()
