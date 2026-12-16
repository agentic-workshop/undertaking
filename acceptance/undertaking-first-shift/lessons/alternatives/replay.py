#!/usr/bin/env python3
"""Verify the 51A7 alternative endings from an unchanged signed House."""
import argparse
import hashlib
import io
import json
from importlib.metadata import version
from pathlib import Path

from pyboy import PyBoy

HERE = Path(__file__).resolve().parent
RELEASE = Path('acceptance/undertaking-first-shift')
DEFAULT_ROM = RELEASE / 'release/undertaking.gbc'
DEFAULT_JOURNAL = RELEASE / 'lessons/continuation/checkpoints/51A7-shift-32-three-votes.sav'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check(data, expected, label):
    if digest(data) != expected:
        raise ValueError(f'Checksum differs: {label}')
    return data


def replay(game_rom, start, route):
    game = PyBoy(io.BytesIO(game_rom), window='null', sound_emulated=False,
                 ram_file=io.BytesIO(start))
    game.set_emulation_speed(0)
    buttons = [(frame, 1, button) for frame, button in route['buttons']]
    images = [(frame, 0, (name, sha)) for frame, name, sha in route['pictures']]
    try:
        for frame, action, value in sorted(buttons + images):
            frames = frame - game.frame_count
            if frames:
                game.tick(frames, True, False)
            if action:
                game.button(value, delay=4)
            else:
                name, expected = value
                screen = game.screen.image
                assert screen.size == (160, 144)
                png = io.BytesIO()
                screen.save(png, format='PNG')
                check(png.getvalue(), expected, name)
        game.tick(route['frames'] - game.frame_count, True, False)
    except BaseException:
        game.stop(save=False)
        raise
    signed = io.BytesIO()
    game.stop(save=True, ram_file=signed)
    assert len(signed.getvalue()) == 8192
    check(signed.getvalue(), route['summit_sha256'], 'signed summit')
    print(f'{route["ending"]}: {len(buttons)} pad presses and {len(images)} native LCDs verified')


def main():
    plan = json.loads((HERE / 'controller.json').read_text())
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom', type=Path, default=DEFAULT_ROM)
    parser.add_argument('--journal', type=Path, default=DEFAULT_JOURNAL)
    parser.add_argument('--route', choices=plan['routes'])
    args = parser.parse_args()
    if version('pyboy') != plan['pyboy']:
        parser.error(f'Install PyBoy {plan["pyboy"]} for this schedule')
    rom = check(args.rom.read_bytes(), plan['rom_sha256'], args.rom)
    symbols = args.rom.with_suffix('.noi')
    if symbols.exists():
        check(symbols.read_bytes(), plan['symbols_sha256'], symbols)
    journal = check(args.journal.read_bytes(), plan['starter_sha256'], args.journal)
    routes = [plan['routes'][args.route]] if args.route else plan['routes'].values()
    for route in routes:
        replay(rom, journal, route)


if __name__ == '__main__':
    main()
