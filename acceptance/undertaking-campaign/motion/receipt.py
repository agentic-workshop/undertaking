#!/usr/bin/env python3
"""ONO-077. Extend the four native deep-test shots through the actual sale.

Run from anywhere with Python, PyBoy 2.9.0, Pillow and ImageMagick 7.
    python -B receipt.py /tmp/undertaking-reel
"""
import argparse
import io
import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image
from pyboy import PyBoy

HERE = Path(__file__).resolve().parent
MINE = HERE.parents[2] / 'mine'
EDITION = HERE.parent / 'editions' / 'd000a433'
ROM = EDITION / 'undertaking.gbc'
PAD = EDITION / 'checks/deep/pad.json'
SCALE = 5
sys.path[:0] = [str(MINE / 'campaign'), str(MINE / 'tools/replay')]
import reel
from native import Replay, UI_FIELDS


class Ledger(Replay):
    """Only the read-only packed record decoder from the mine's field probe."""
    def __init__(self, emulator, labels):
        self.boy, self.labels = emulator, labels
        self.drill_salvage, self.ui_fields = True, UI_FIELDS

    def read(self, name, size):
        address = self.labels[name]
        return self.boy.memory[address:address + size]


def follow(log, tmp):
    symbols = ROM.with_suffix('.noi').read_bytes()
    if reel.sha(symbols) != log['symbols_sha256']:
        raise ValueError('Symbols do not match this recording')
    labels = {k: int(v, 16) for k, v in re.findall(r'DEF (\w+) 0x([0-9A-Fa-f]+)', symbols.decode())}
    wanted = ('gem-hoist', 'dawn', 'gem-crane', 'gem-truck', 'payday')
    anchors = {log['captures'][key]['frame']: key for key in wanted}
    start, end = min(anchors), max(anchors)
    shots, receipts, events = [], {}, []
    prev_pixels = prev_cargo = None
    p = PyBoy(io.BytesIO(ROM.read_bytes()), window='null', sound_emulated=False)
    ledger = Ledger(p, labels)
    p.set_emulation_speed(0)
    try:
        # Preserve every button at its original time, even during a scale change.
        inputs = iter(log['pad'])
        when, key = next(inputs)
        while when < start - 1:
            if when != p.frame_count:
                p.tick(when - p.frame_count, False, False)
            p.button(key, delay=log['hold_frames'])
            when, key = next(inputs)
        if p.frame_count < start - 1:
            p.tick(start - 1 - p.frame_count, False, False)
        for n in range(start, end + 1):
            while when == p.frame_count:
                p.button(key, delay=log['hold_frames'])
                when, key = next(inputs, (None, None))
            p.tick(1, True, False)
            image = p.screen.image
            if p.frame_count != n or image.size != (160, 144) or image.mode != 'RGBA':
                raise ValueError(f'Unexpected LCD frame {n}')
            state = ledger.snapshot()
            m = state.mine
            cargo = dict(lift=[state.lift['load'], state.lift['tier']],
                         crane=[m['crane_load'], m['crane_tier']],
                         truck=[m['truck_load'], m['truck_tier']],
                         away=m['truck_away'], sold=m['sold'], revenue=m['revenue'])
            if cargo != prev_cargo:
                events.append(dict(frame=n, tick=m['tick'], cash=m['cash'], **cargo))
                prev_cargo = cargo
            if n in anchors:
                name = anchors[n]
                view = log['mine_views'][name]
                buf = io.BytesIO()
                image.save(buf, format='PNG')
                if (reel.sha(buf.getvalue()) != log['captures'][name]['sha256'] or
                        state.lift != view['lift'] or m != view['mine']):
                    raise ValueError(f'Deep test anchor mismatch on {name} at {n}')
                receipts[name] = dict(frame=n, png_sha256=reel.sha(buf.getvalue()),
                                      depth=view['depth'], scale=view['view']['scale'],
                                      tick=m['tick'], cash=m['cash'], **cargo)
            pixels = image.tobytes()
            if pixels != prev_pixels:
                image.save(tmp / f'{n}.png')
                shots.append(dict(frame=n, rgba_sha256=reel.sha(pixels)))
                prev_pixels = pixels
        if when is not None:
            raise ValueError('Unplayed buttons remain at the end of the film')
    finally:
        p.stop(save=False)
    truck, payday = receipts['gem-truck'], receipts['payday']
    if (truck['truck'] != [6, 3] or payday['sold'] - truck['sold'] != 6 or
            payday['revenue'] - truck['revenue'] != 72 or payday['cash'] - truck['cash'] != 72):
        raise ValueError('The six grade-three units did not settle for $72')
    elapsed = 0
    for i, shot in enumerate(shots):
        until = shots[i + 1]['frame'] if i + 1 < len(shots) else end + 1
        shot['hold_cs'] = max(2, round((until-start) * 70224 * 100 / 4194304) - elapsed)
        elapsed += shot['hold_cs']
    return dict(start=start, end=end, duration_cs=elapsed, anchors=receipts,
                cargo_changes=events, frames=shots)


def check_pixels(path, frames):
    """Verify both the original sample and all 25 copies of each LCD pixel."""
    reel.verify(path, frames, SCALE)
    with Image.open(path) as gif:
        for i in range(gif.n_frames):
            gif.seek(i)
            image = gif.convert('RGBA')
            native = image.resize((160, 144), Image.Resampling.NEAREST)
            if native.resize(image.size, Image.Resampling.NEAREST).tobytes() != image.tobytes():
                raise ValueError(f'Bad enlargement in {path} image {i}')


def main(out, jobs):
    out.mkdir(exist_ok=True, parents=True)
    reel.export(PAD, out, rom=ROM, scale=SCALE, jobs=jobs)
    info = json.loads((out / 'contact.json').read_text())
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        sale = follow(json.loads(PAD.read_text()), tmp)
        strip = Image.new('RGB', (160 * len(sale['anchors']), 144))
        for i, anchor in enumerate(sale['anchors'].values()):
            n = max(f['frame'] for f in sale['frames'] if f['frame'] <= anchor['frame'])
            with Image.open(tmp / f'{n}.png') as image:
                strip.paste(image, (160 * i, 0))
        strip.save(out / 'payout.png')
        cmd = reel.MAGICK.copy()
        for item in sale['frames']:
            cmd.extend(['-delay', str(item['hold_cs']), tmp / f"{item['frame']}.png"])
        movie = out / 'sale.gif'
        subprocess.run(cmd + ['-layers', 'OptimizeFrame', '-layers', 'OptimizeTransparency',
                              '-sample', f'{SCALE*100}%', '-loop', '0', movie], check=True)
        sale.update(file=movie.name, bytes=movie.stat().st_size, sha256=reel.sha(movie.read_bytes()))
        info['clips']['sale'] = sale
    previews = out / 'native'
    previews.mkdir(exist_ok=True)
    for key, clip in info['clips'].items():
        path = out / clip['file']
        check_pixels(path, clip['frames'])
        if key != 'sale':
            preview = previews / path.name
            subprocess.run(reel.MAGICK + [path, '-coalesce', '-sample', '20%',
                           '-layers', 'OptimizeFrame', '-layers', 'OptimizeTransparency',
                           '-loop', '0', preview], check=True)
            reel.verify(preview, clip['frames'], 1)
        print(key, clip['start'], clip['end'], len(clip['frames']), clip['duration_cs'])
    info['replay'] += ' Exception: sale uses the entire input log, including all five anchors.'
    (out / 'frames.json').write_text(json.dumps(info, separators=(',', ':')) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('--jobs', type=int, default=1)
    options = parser.parse_args()
    main(options.out, options.jobs)
