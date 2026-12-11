#!/usr/bin/env python3
"""Uninstrumented, pad-only relief witness from authored sky pixels and native LCD output."""

import argparse
from hashlib import sha256
from importlib.metadata import version
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def module_from(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def sky_projection(source, exporter):
    document, art = exporter.read_source(source)
    layouts = document['settlement']['layouts']
    ridge = exporter.layout_tiles(layouts['ridge'], art)
    stars = exporter.overlay_tiles({}, art, exporter.NIGHT_STARS)
    states = np.zeros((3, 2, 3, 120, 480), dtype=np.uint8)
    for stage, name in enumerate(('camp', 'workshop', 'town')):
        foreground = dict(enumerate(exporter.layout_tiles(layouts[name], art)))
        exporter.overlay_tiles(foreground, art, exporter.YARD_ANCHORS)
        project_stage(states[stage], ridge, foreground, stars, exporter)
    return states


def project_stage(states, ridge, foreground, stars, exporter):
    for night in (False, True):
        for relief in range(3):
            for y in range(15):
                for x in range(60):
                    index = y * 60 + x
                    relief_y = y - min(y // 2, relief)
                    backdrop = stars.get(index, exporter.TRANSPARENT) if night else exporter.TRANSPARENT
                    land = exporter.over(backdrop, ridge[relief_y * 60 + x])
                    words = exporter.over(land, foreground[index])
                    states[int(night), relief, y * 8:(y + 1) * 8, x * 8:(x + 1) * 8] = [
                        [0 if value == '.' else int(value) for value in row] for row in words]


def packed_rgb(words):
    values = np.zeros_like(words, dtype=np.uint32)
    for channel in range(3):
        values |= ((words >> (channel * 5)) & 31).astype(np.uint32) << (19 - channel * 8)
    return values


def record(seq):
    result = []
    for row in seq:
        if not row['sky']:
            continue
        phase = row['sky']['phase']
        event = row['camera'], phase
        if not result or result[-1]['camera'] != event[0] or result[-1]['phase'] != phase:
            result.append({'f': row['f'], 'camera': event[0], 'phase': phase,
                           'score': row['sky']['score'], 'tick': row['tick'],
                           'site': row['reticle_site'], 'panel': row['panel_phase'], 'pad': row['pad']})
    return result


def save_capture(path, rows, images, offsets):
    sheet = Image.new('RGB', (160 * len(offsets), 163), '#171821')
    draw = ImageDraw.Draw(sheet)
    for column, offset in enumerate(sorted(offsets)):
        row = rows[offset]
        left = 160 * column
        sheet.paste(images[offset], (left, 0))
        caption = f"F{offset:02d}   Y {row['camera'][1]} px   Lag {8 * row['sky']['phase']} px"
        draw.text((left + 3, 147), caption, fill='#ffffff')
    sheet.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom', type=Path, required=True)
    parser.add_argument('--expected-sha256', required=True)
    parser.add_argument('--expected-noi-sha256', required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--lane', choices=('camp', 'paid-town'), required=True)
    args = parser.parse_args()
    rom = args.rom.resolve()
    identity = {'rom_sha256': digest(rom), 'noi_sha256': digest(rom.with_suffix('.noi'))}
    check(identity == {'rom_sha256': args.expected_sha256, 'noi_sha256': args.expected_noi_sha256},
          'The ROM and linked symbols must match the recorded candidate.')
    args.out.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(ROOT / 'mine/tools/replay'))
    source = ROOT / 'acceptance/undertaking-zoom-qa/refresh/probe.py'
    refresh = module_from('relief_refresh', source)
    exporter = module_from('relief_art', ROOT / 'mine/tools/art/zoom_export.py')
    from stress import BOILER, paid_setup
    from native import DISPATCH
    states = sky_projection(ROOT / 'mine/assets/zoom', exporter)

    class Playback(refresh.Playback):
        def __init__(self, rom, out):
            super().__init__(rom, out)
            words = np.frombuffer(bytes(self.rom_span('_settlement_sky_colors', 4 * 48 * 13 * 2)), dtype='<u2')
            words = words.reshape(-1, 13)
            palette = np.zeros((len(words), 10, 4), dtype=np.uint16)
            palette[:, :, 1:] = words[:, None, :3]
            palette[:, :, 0] = words[:, 3:]
            self.palettes = packed_rgb(palette)
            self.prior_objects = []

        def collect(self, *call, **named):
            row, image, objects = super().collect(*call, **named)
            camera = row['camera']
            row['sky'] = None
            if camera is not None and len(row['raster']) == 1 and not row['panel_phase'] and not row['alternate_bg']:
                if row['observed_scale'] == 3 or camera[0] != 0:
                    row['sky'] = self.witness(image, camera, row['tick'], objects)
            self.prior_objects = objects
            return row, image, objects

        def witness(self, image, camera, tick, objects):
            x, y = camera
            end = min(96, y + 128)
            if end - y < 9:
                return None
            night = int(((tick & 0xff) >> 6) == 2)
            snapshot = self.previous
            stage = 0
            if snapshot and snapshot.mine['tech'] and snapshot.mine['revenue'] >= 30:
                stage = 1
                tech = snapshot.mine['tech']
                if (snapshot.mine['revenue'] >= 120 and tech & (tech - 1) and
                        sum(machine['kind'] == BOILER for machine in snapshot.machines) >= 2):
                    stage = 2
            expected = states[stage, night, :, y:end, x:x + 160]
            visible = np.ones(expected.shape[1:], dtype=bool)
            for _, left, top, _, _ in [*self.prior_objects, *objects]:
                xs = max(0, left), min(160, left + 8)
                ys = max(0, top), min(end - y, top + 8)
                if xs[0] < xs[1] and ys[0] < ys[1]:
                    visible[ys[0]:ys[1], xs[0]:xs[1]] = False
            shared = (expected[0] == expected[1]) & (expected[1] == expected[2])
            sy, sx = np.where(visible & shared)
            dy, dx = np.where(visible & ~shared)
            if len(dy) < 128 or len(sy) < 128:
                return None
            data = np.array(image, dtype=np.uint32)
            lcd = data[:, :, 0] << 16 | data[:, :, 1] << 8 | data[:, :, 2]
            calibrate = slice(0, None, max(1, len(sy) // 384))
            yy, xx = sy[calibrate], sx[calibrate]
            fixed = self.palettes[:, (yy + y) // 12, expected[0, yy, xx]]
            palette_scores = np.sum(fixed == lcd[yy, xx], axis=1)
            contenders = self.palettes[np.where(palette_scores == palette_scores.max())]
            fits = np.stack([
                np.sum(contenders[:, (dy + y) // 12, expected[phase, dy, dx]] == lcd[dy, dx], axis=1)
                for phase in range(3)
            ])
            scores = fits.max(axis=1)
            ranked = np.argsort(scores)
            return {'phase': int(ranked[-1]) if scores[ranked[-1]] > scores[ranked[-2]] else None,
                    'matches': [int(n) for n in scores], 'pixels': len(dy),
                    'score': round(float(scores.max() / len(dy)), 4),
                    'palette_score': round(float(palette_scores.max() / len(yy)), 4),
                    'stage': stage, 'exact': bool(scores.max() == len(dy) and scores[ranked[-1]] > scores[ranked[-2]])}

    report = {}
    replay = Playback(rom, args.out)
    try:
        replay.enter_field()
        if args.lane == 'paid-town':
            replay.until_tick(54)
            paid_setup(replay)
            replay.open_panel('select', DISPATCH, 'return from paid mine to surface')
            replay.choose('SURFACE')
            replay.tap('a')
        replay.focus_zoom(3)
        replay.press('cold-3x', 'a', verify_menu=True)
        replay.field_position(4, 0)
        replay.trial('rest-y0', [((), 48)])
        replay.field_position(4, 4)
        replay.press('down-to-y16', 'down', frames=55)
        replay.press('down-to-y40', 'down', frames=55)
        replay.field_position(4, 2)
        replay.press('up-to-y24', 'up', frames=55)
        replay.press('up-to-y0', 'up', frames=55)
        replay.field_position(4, 4)
        replay.trial('held-down-and-reverse', [(('down',), 26), ((), 2), (('up',), 104), ((), 28)])
        replay.field_position(4, 4)
        replay.trial('held-diagonal-and-reverse', [(('right', 'down'), 25), ((), 2),
                                                    (('left', 'up'), 118), ((), 28)])
        replay.field_position(4, 4)
        replay.press('down-before-panel', 'down', frames=7)
        panel = replay.press('surface-panel', 'a', frames=52, verify_menu=True,
                             expected=lambda row: row['panel_phase'] == 4 and 'verified_menu' in row)
        full_panel = [row for row in panel['frames'] if row['panel_phase'] == 4]
        check(len({row['tick'] for row in full_panel}) == 1, 'An open panel advanced the mine tick.')
        replay.press('surface-panel-close', 'b', frames=55,
                     expected=lambda row: row['panel_phase'] == 0 and bool(row['reticle_site']))
        capture_case = 'held-diagonal-and-reverse' if args.lane == 'camp' else 'surface-panel-close'
        for name, result in replay.results.items():
            rows = result['frames']
            witnesses = [row for row in rows if row['sky']]
            if not witnesses:
                continue
            events = record(rows)
            last = witnesses[-1]
            baseline = witnesses[0]
            report[name] = {'events': events, 'samples': len(witnesses),
                            'exact_samples': sum(row['sky']['exact'] for row in witnesses),
                            'target_phase_at_rest': min(2, last['camera'][1] // 16),
                            'final': {key: last[key] for key in ('f', 'sky', 'camera', 'reticle_site', 'tick', 'pad')},
                            'ticks': [baseline['tick'], last['tick']]}
            offsets = {events[0]['f'], events[-1]['f']}
            offsets.update(e['f'] for a, e in zip(events, events[1:]) if a['phase'] != e['phase'])
            if name == capture_case:
                capture = args.out / f'{args.lane}.png'
                save_capture(capture, rows, replay.sample_frames[name], offsets)
    finally:
        replay.boy.stop(save=False)
    pending = {'down-before-panel', 'surface-panel'}
    check(len(report) == 11, 'A planned skyline case had no usable image.')
    for name, case in report.items():
        check(case['exact_samples'] == case['samples'], f'{name} contains a partial or unrecognized skyline.')
        check(case['final']['sky']['stage'] == (2 if args.lane == 'paid-town' else 0),
              f'{name} did not reach the intended settlement stage.')
        if name not in pending:
            check(case['final']['sky']['phase'] == case['target_phase_at_rest'], f'{name} did not converge.')
            check(all(abs(a['phase'] - b['phase']) <= 1 for a, b in zip(case['events'], case['events'][1:])),
                  f'{name} skipped an 8 px ridge step.')
    for name in ('held-down-and-reverse', 'held-diagonal-and-reverse'):
        events = report[name]['events']
        check(any(a['phase'] != b['phase'] and b['pad'] for a, b in zip(events, events[1:])),
              f'{name} made no progress while a direction was held.')
    close = report['surface-panel-close']['events']
    check(close[0]['site'] == close[-1]['site'] and close[0]['phase'] == 0 and close[-1]['phase'] == 1,
          'Closing Site Orders must restore the site before the pending ridge change.')

    result = {'lane': args.lane, **identity, 'pyboy': version('pyboy'), 'verdict': 'passed',
              'exact_samples': sum(case['exact_samples'] for case in report.values()),
              'art_sha256': digest(ROOT / 'mine/assets/zoom/settlement.json'),
              'replay_sha256': digest(Path(__file__)),
              'capture': {'file': capture.name, 'sha256': digest(capture)},
              'cases': report}
    args.out.joinpath(f'{args.lane}.json').write_text(json.dumps(result, indent=2) + '\n')
    print(f"{args.lane}: {result['exact_samples']} exact LCD samples across {len(report)} cases")


if __name__ == '__main__':
    main()
