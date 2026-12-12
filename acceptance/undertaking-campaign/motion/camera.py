#!/usr/bin/env python3
"""Compare the same physical camera moves using a fresh ONO-062 pad log per ROM.

    python -B camera.py /tmp/camera-frames
    python -B camera.py /tmp/comparison old/build/campaign new/build/campaign
Pass multiple campaign build directories to stack rows, earliest first.
"""
from argparse import ArgumentParser
from collections import defaultdict
from csv import DictReader
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from PIL import Image
from pyboy import PyBoy


def sha(data):
    return sha256(data).hexdigest()


def row(build):
    if build is None:
        root = Path(__file__).resolve().parent
        build = root.parent / 'editions' / 'd000a433'
        report = build / 'checks/camera/qualification.json'
    else:
        root = build / 'camera'
        report = root / 'qualification.json'
    data = report.read_bytes()
    q = json.loads(data)
    zoom = q['routes']['3x']
    binary = (build / 'undertaking.gbc').read_bytes()
    if not q['passed'] or sha(binary) != q['rom_sha256']:
        raise ValueError('Expected a passing ONO-062 recording for the matching cartridge')
    for filename in ('pad.csv', 'taps.csv'):
        if sha((root / '3x' / filename).read_bytes()) != zoom['logs'][filename]:
            raise ValueError(f'Unexpected controller log {filename}')
    with (root / '3x' / 'taps.csv').open() as stream:
        pan, = [r for r in DictReader(stream) if r['button'] == 'left'
                and r['column'] == '10' and r['row'] == '0' and r['pan'] == '1']
    keys = defaultdict(list)
    with (root / '3x' / 'pad.csv').open() as stream:
        for r in DictReader(stream):
            keys[int(r['frame'])].append((r['button'], int(r['held_frames'])))
    switch = zoom['switches'][0]
    a = switch['frame']
    left = int(pan['frame'])
    if keys[a] != [('a', 4)] or keys[left] != [('left', 4)] or switch['site'] != [10, 4]:
        raise ValueError('Unexpected route')
    checks = {cap['frame']: (name, cap['sha256']) for name, cap in zoom['captures'].items()}
    # Same absolute offsets in every middle column. The rightmost image shows
    # the first settled field or its verification frame after the scale change.
    groups = {'lens': [a, a + 8, a + 20, zoom['captures']['headframe']['frame']],
              'pan': [left, left + 3, left + 7, left + int(pan['destination'])]}
    last = max(groups['pan'])
    images, rows, matching = {}, {}, []
    p = PyBoy(BytesIO(binary), window='null', sound_emulated=False)
    p.set_emulation_speed(0)
    try:
        for n in range(1, last + 1):
            for button, held in keys.get(n - 1, []):
                p.button(button, delay=held)
            p.tick(1, True, False)
            if n in checks:
                name, wanted = checks[n]
                buf = BytesIO()
                p.screen.image.save(buf, format='PNG')
                if sha(buf.getvalue()) != wanted:
                    raise ValueError(f'Unmatched {name} at frame {n}')
                matching.append(name)
            if n in groups['lens'] or n in groups['pan']:
                images[n] = p.screen.image.copy()
                rows[n] = dict(frame=n, scxy=p.screen.tilemap_position_list[0][:2],
                               rgba_sha256=sha(images[n].tobytes()))
    finally:
        p.stop(save=False)
    if ('west' not in matching or 'headframe' not in matching or
            rows[left]['scxy'] != [8, 0] or rows[last]['scxy'] != [240, 0]):
        raise ValueError('Camera did not cross the expected scroll boundary')
    selected = ('rom_sha256', 'symbols_sha256', 'probe_sha256', 'pyboy', 'seed', 'loan', 'comparison')
    stats = ('idle_tick_frames', 'directional_response_frames', 'pan_completion_frames',
             'peak', 'sampled_stack_margin', 'ordinary_min_field_colors', 'observations', 'logs')
    report = {key: q[key] for key in selected}
    report.update(qualification_sha256=sha(data),
                  three_x={k: zoom[k] for k in stats},
                  first_entry=switch, loaded_cart_entry=q['routes']['mixed']['switches'][0],
                  pan_tap=pan, matched_png=matching, columns={k: [rows[n] for n in ns]
                    for k, ns in groups.items()})
    return report, {k: [images[n] for n in ns] for k, ns in groups.items()}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('build', nargs='*', type=Path)
    opts = parser.parse_args()
    if not opts.build:
        opts.build = [None]
    opts.out.mkdir(parents=True, exist_ok=True)
    reports = []
    sheets = {k: Image.new('RGB', (640, 144 * len(opts.build))) for k in ('pan', 'lens')}
    for i, build in enumerate(opts.build):
        report, record = row(build)
        print(report['rom_sha256'][:8], report['pan_tap'], report['matched_png'])
        reports.append(report)
        for key, frames in record.items():
            for j, image in enumerate(frames):
                sheets[key].paste(image, (160 * j, 144 * i))
    for key, sheet in sheets.items():
        sheet.save(opts.out / (key + '.png'))
    (opts.out / 'review.json').write_text(json.dumps(reports, indent=2) + '\n')
