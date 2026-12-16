#!/usr/bin/env python3
"""Replay the shipped 51A7 controller schedule on the original cartridge ROM."""
import argparse
import hashlib
import io
import json
from pathlib import Path
from importlib.metadata import version

from pyboy import PyBoy

HERE = Path(__file__).resolve().parent
RELEASE = Path('acceptance/undertaking-first-shift')
ROM_DEFAULT = RELEASE / 'release/undertaking.gbc'
STARTER_DEFAULT = RELEASE / 'lessons/checkpoints/the-widows-claim.sav'


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def checked_bytes(path, expected):
    data = path.read_bytes()
    if sha256(data) != expected:
        raise ValueError(f'Checksum differs for {path}')
    return data


def advance(game, frame):
    if frame < game.frame_count:
        raise ValueError(f'Frame {frame} already passed')
    if frame > game.frame_count:
        game.tick(frame - game.frame_count, True, False)


def replay(stage, rom, battery, output):
    if sha256(battery) != stage['source']:
        raise ValueError(f'{stage["name"]} source journal differs')
    game = PyBoy(io.BytesIO(rom), window='null', sound_emulated=False,
                 ram_file=io.BytesIO(battery))
    game.set_emulation_speed(0)
    try:
        buttons = [(frame, 1, button) for frame, button in stage['buttons']]
        captures = [(frame, 0, (name, expected)) for frame, name, expected in stage['pictures']]
        for frame, action, value in sorted(buttons + captures):
            advance(game, frame)
            if action:
                game.button(value, delay=4)
                continue
            name, expected = value
            image = game.screen.image
            assert image.size == (160, 144)
            png = io.BytesIO()
            image.save(png, format='PNG')
            if sha256(png.getvalue()) != expected:
                raise ValueError(f'{stage["name"]} LCD differs at frame {frame} ({name})')
            if output is not None:
                (output / f'{name}.png').write_bytes(png.getvalue())
        advance(game, stage['frames'])
    except BaseException:
        game.stop(save=False)
        raise
    signed = io.BytesIO()
    game.stop(save=True, ram_file=signed)
    result = signed.getvalue()
    if len(result) != 8192 or sha256(result) != stage['result']:
        raise ValueError(f'{stage["name"]} final journal differs')
    if output is not None:
        (output / 'book.sav').write_bytes(result)
    print(f'{stage["name"]}: {len(buttons)} pad presses, {len(captures)} native LCDs, verified journal')
    return result


def main():
    manifest = json.loads((HERE / 'controller.json').read_text())
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom', type=Path, default=ROM_DEFAULT)
    parser.add_argument('--journal', type=Path, default=STARTER_DEFAULT)
    parser.add_argument('--continuous', action='store_true',
                        help='Run the single uninterrupted playthrough')
    parser.add_argument('--out', type=Path, help='Fresh output directory for replay captures and copies')
    args = parser.parse_args()
    if version('pyboy') != manifest['pyboy']:
        parser.error(f'Install PyBoy {manifest["pyboy"]} for this trace')
    rom = checked_bytes(args.rom, manifest['rom'])
    symbols = args.rom.with_suffix('.noi')
    if symbols.exists():
        checked_bytes(symbols, manifest['symbols'])
    battery = checked_bytes(args.journal, manifest['starter'])
    if args.out is not None:
        args.out.mkdir(parents=True, exist_ok=False)
    names = ['continuous'] if args.continuous else [
        name for name in manifest['routes'] if name != 'continuous'
    ]
    for name in names:
        stage = manifest['routes'][name]
        output = args.out / name if args.out is not None else None
        if output is not None:
            output.mkdir()
        battery = replay(stage, rom, battery, output)


if __name__ == '__main__':
    main()
