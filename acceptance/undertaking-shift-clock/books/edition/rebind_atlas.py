"""Verify and bind the Atlas to one complete native controller replay."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil


HERE = Path(__file__).resolve().parent
BUTTONS = {'a', 'b', 'up', 'down', 'left', 'right', 'select', 'start'}
MAPS = ('atlas-data.json', 'city-grid.json', 'inquiry-map.json')


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def check_capture(source, name, detail):
    path = source / f'{name}.png'
    if digest(path) != detail['sha256']:
        raise ValueError(f'Capture hash does not match its trace: {path}')
    return path


def bind(book, recordings, rom):
    rom_hash = digest(rom)
    if load(recordings / 'manifest.json')['rom_sha256'] != rom_hash:
        raise ValueError(f'The manifest describes a different cartridge: {recordings}')

    catalogue = load(book / 'album-final.json')
    stages = set()
    files = []
    tap_count = view_count = 0
    for entry in catalogue:
        ident = entry['id']
        src = recordings / ident
        dest = book / 'scenes' / ident
        trace = load(src / 'trace.json')
        if ident in stages or trace['parent'] != entry['parent'] or trace['rom_sha256'] != rom_hash:
            raise ValueError(f'Journey identity, parent or ROM differs: {ident}')
        stages.add(ident)
        pad = trace['pad']
        if (trace['hold_frames'] != 4 or sorted(pad) != pad
                or any(not 0 <= frame < trace['frames'] or key not in BUTTONS for frame, key in pad)):
            raise ValueError(f'Invalid timing or input on {ident}')
        curated = [frame['ref'].split('/') for frame in entry['frames']]
        if any(stage != ident for stage, name in curated):
            raise ValueError(f'Foreign capture on {ident}')
        names = [name for stage, name in curated]
        captures = trace['captures']
        frames = [captures[name]['frame'] for name in names]
        if set(names) != captures.keys() or len(names) != len(captures):
            raise ValueError(f'Album and trace list different captures on {ident}')
        if sorted(frames) != frames or not all(0 <= f <= trace['frames'] for f in frames):
            raise ValueError(f'Unordered or out-of-range capture on {ident}')
        tap_count += len(pad)
        view_count += len(names)
        for name in names:
            path = check_capture(src, name, captures[name])
            files.append((path, dest / path.name))
        files.append((src / 'trace.json', dest / 'trace.json'))

    if len(stages) != 100 or view_count != 1017:
        raise ValueError(f'Unexpected archive coverage: {len(stages)} journeys and {view_count} views')
    for source, dest in files:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)

    # The compositor validates these geographic datasets together. Their tiles,
    # coordinates, station and booking names are unchanged in this edition.
    for name in MAPS:
        path = book / name
        geography = load(path)
        geography['atlasROM_SHA256'] = rom_hash
        write(path, geography)

    print(f'{rom_hash}: {len(stages)} journeys, {view_count:,} views and {tap_count:,} taps')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('recordings', type=Path, help='Unpacked replay directory with manifest.json')
    parser.add_argument('rom', type=Path, help='Exact linked ROM used by the replay')
    parser.add_argument('--book', type=Path, default=HERE)
    options = parser.parse_args()
    bind(options.book, options.recordings, options.rom)
