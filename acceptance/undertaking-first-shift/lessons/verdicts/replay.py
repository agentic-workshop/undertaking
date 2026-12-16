#!/usr/bin/env python3
"""Replay the widow's verdicts with frame-stamped controller presses."""
import argparse
import hashlib
import io
import json
from importlib.metadata import version
from pathlib import Path

from pyboy import PyBoy

HERE = Path(__file__).resolve().parent
LESSONS = HERE.parent
ROM = LESSONS.parent / 'release/undertaking.gbc'
STARTER = LESSONS / 'checkpoints/the-widows-claim.sav'
MANIFEST = json.loads((HERE / 'controller.json').read_text())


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


def replay(name, route, rom, battery):
    if sha256(battery) != route['source']:
        raise ValueError(f'{name}: source journal differs')
    game = PyBoy(io.BytesIO(rom), window='null', sound_emulated=False, ram_file=io.BytesIO(battery))
    game.set_emulation_speed(0)
    saved = io.BytesIO()
    try:
        taps = [(frame, 1, button) for frame, button in route['pad']]
        screens = [(frame, 0, (label, digest)) for frame, label, digest in route['screens']]
        for frame, is_tap, item in sorted(taps + screens):
            advance(game, frame)
            if is_tap:
                game.button(item, delay=route['hold'])
                continue
            label, digest = item
            screen = game.screen.image
            if screen.size != (160, 144) or sha256(screen.convert('RGB').tobytes()) != digest:
                raise ValueError(f'{name}: LCD differs at frame {frame} ({label})')
        advance(game, route['frames'])
    finally:
        game.stop(save=True, ram_file=saved)
    result = saved.getvalue()
    if len(result) != 8192 or sha256(result) != route['result']:
        raise ValueError(f'{name}: final journal differs')
    print(f'{name}: {len(taps)} pad presses, {len(screens)} native LCDs, verified journal', flush=True)
    return result


def main():
    routes = MANIFEST['routes']
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom', type=Path, default=ROM)
    parser.add_argument('--starter', type=Path, default=STARTER)
    parser.add_argument('--route', choices=routes, help='Run one schedule. The default runs all four.')
    args = parser.parse_args()
    if version('pyboy') != MANIFEST['pyboy']:
        parser.error(f'Install PyBoy {MANIFEST["pyboy"]} for this trace')
    rom = checked_bytes(args.rom, MANIFEST['rom_sha256'])
    symbols = args.rom.with_suffix('.noi')
    if symbols.exists():
        checked_bytes(symbols, MANIFEST['symbols_sha256'])
    bundled_summit = checked_bytes(HERE / MANIFEST['earned_checkpoint'], MANIFEST['earned_sha256'])
    for path, (_, _, digest) in MANIFEST['included_lcds'].items():
        checked_bytes(HERE / path, digest)
    starter = None
    if args.route != 'coin-cold-summit':
        starter = checked_bytes(args.starter, MANIFEST['starter_sha256'])
    summit = bundled_summit
    for name in [args.route] if args.route else routes:
        battery = summit if name == 'coin-cold-summit' else starter
        result = replay(name, routes[name], rom, battery)
        if name == 'coin-short':
            if result != bundled_summit:
                raise ValueError('Earned summit differs from bundled checkpoint')
            summit = result


if __name__ == '__main__':
    main()
