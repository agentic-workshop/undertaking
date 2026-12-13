#!/usr/bin/env python3
"""ONO-094/096. Tap Back before the pause shutter gives way to Contents.

    python -B rapid.py /tmp/codex-rapid [--build mine/build/campaign]
    python -B rapid.py /tmp/codex-rapid --rom path/to/undertaking.gbc

Start from cold boot. Fork each button sequence from the identical paused
frame. Only controller input changes the running cartridge. Timing is relative
to the initiating A press, with an offset of 0 just before the next scanout.
"""
import argparse
import io
import json
import sys
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mine import Pit, PAUSED, FIELD, BUILD, ROM, digest, intro
import deep_test
from playtest import Run
from crawl import Reader, BRASS


class Rapid(Pit):
    def __init__(self, out, rom):
        # Use the selected image and its own symbols and packed panel font.
        Run.__init__(self, out, rom=rom)
        with patch.object(deep_test, 'ROM', rom):
            self.lens = deep_test.Lens(self)
        self.request = self.s['_mine_zoom_request']
        self.reader = Reader(self, manifest=rom.parent / 'codex.json')

    def prepare(self, scale):
        self.wait(self.settled_mine)
        if self.ready_view()['scale'] != scale:
            for key in ('a', 'b'):
                self.buttons.append((self.p.frame_count, key))
                self.p.button(key, delay=4)
            self.advance(6)
            self.wait(self.settled_mine)
        self.action('start', FIELD, PAUSED)
        self.action('up', FIELD, PAUSED)
        self.advance(3)
        assert self.ready_view()['scale'] == scale
        assert 'CODEX' in ' '.join(self.menu()[0])

    def lcd(self):
        image = self.p.screen.image
        assert image.size == (160, 144) and self.m[0xff40] & 128
        assert len(image.getcolors()) > 1, ('uniform field', self.p.frame_count)
        return sha256(image.tobytes()).hexdigest()

    def gauges(self):
        return self.p.screen.image.crop((0, 128, 160, 144)).convert('RGB').tobytes()

    def paused(self):
        view = self.ready_view()
        return dict(state=self.sealed(), ui=self.lens.snapshot().ui, menu=self.menu(),
                    scale=view['scale'], origin=[view['x'], view['y']],
                    site=view['reticle'], tick=view['tick'], lcd=self.lcd())

    def audit(self, scale):
        self.prepare(scale)
        before = self.paused()
        hud = self.gauges()
        dark = BRASS[0] * (160 * 16)
        assert self.state(intro.CASH) and hud != dark
        source = io.BytesIO()
        self.p.save_state(source)
        base = self.p.frame_count
        out = self.out / f'{scale}x'
        out.mkdir(parents=True, exist_ok=True)
        self.p.screen.image.save(out / 'pause.png')
        # Establish the complete Contents LCD separately with no second input.
        self.reader.press('a', opening=True)
        contents = self.lcd()
        self.p.screen.image.save(out / 'contents.png')
        checks = []

        def trial(label, a_hold, b_at, b_hold, overlap=False):
            self.p.load_state(io.BytesIO(source.getvalue()))
            assert self.paused() == before
            sequence = [(0, 'a', a_hold), (b_at, 'b', b_hold)]
            if overlap:
                # After both releases the reader must still be on Contents.
                # Only a new, deliberate press may then take us back.
                sequence.append((65, 'b', 4))
            opening = returned = changed = None
            first_hud = None
            shutter_frames = 0
            frames = []
            prior = before['lcd']
            for n in range(1, 151):
                for offset, key, duration in sequence:
                    if n == offset + 1:
                        self.p.button(key, delay=duration)
                self.advance(1)
                lcd = self.lcd()
                observed = self.reader.observed()
                if observed is not None:
                    assert observed == (0, 0, 0, 0), (label, n, observed)
                if lcd != prior:
                    frames.append([n, lcd])
                    prior = lcd
                    if changed is None:
                        changed = n
                if lcd == contents and opening is None:
                    opening = n
                if overlap and n == 64:
                    assert lcd == contents and observed == (0, 0, 0, 0), (label, n, observed)
                    assert not self.m[self.s["_reading"] + 5], (label, 'release latch remained set')
                if opening and lcd != contents:
                    # On leaving the book the bottom strip is either entirely
                    # hidden by the dark shutter or the exact paused HUD. The
                    # Window register alone cannot detect a half-painted row.
                    strip = self.gauges()
                    if strip == hud:
                        if first_hud is None:
                            first_hud = n
                    elif strip == dark and first_hud is None:
                        shutter_frames += 1
                    else:
                        self.p.screen.image.save(out / f'{label}-bad-hud-{n}.png')
                        raise AssertionError((scale, label, n, 'partial or stale gauges'))
                if opening and lcd == before['lcd'] and returned is None:
                    returned = n
                if returned is not None:
                    assert lcd == before['lcd'], (label, 'unexpected second exit', n)
                    if n >= max(returned + 6, b_at + b_hold + 6) and self.settled_mine():
                        break
            assert opening and returned and self.settled_mine(), (
                scale, label, 'Back lost', opening, returned, self.reader.observed())
            assert self.paused() == before, (scale, label, 'caller changed')
            assert first_hud and first_hud <= returned
            if overlap:
                assert returned > 65
            checks.append(dict(case=label, pad=sequence, first_change=changed,
                               contents=opening, hidden_hud_frames=shutter_frames,
                               original_hud=first_hud, original_lcd=returned, checked_through=n,
                               changes=frames))
            print(f'{scale}x {label}: contents +{opening}, HUD +{first_hud}, '
                  f'original LCD +{returned}', flush=True)

        trial('back-5', 4, 5, 4)
        trial('back-7', 4, 7, 4)
        trial('held-back-7', 4, 7, 90)
        trial('release-a-first', 15, 7, 41, overlap=True)
        trial('release-b-first', 48, 7, 8, overlap=True)
        self.p.screen.image.save(out / 'restored.png')
        # PyBoy keeps its own frame counter across restored branches.
        return dict(fork_counter=base, original=before, hud_sha256=sha256(hud).hexdigest(),
                    contents_sha256=contents, checks=checks)


def qualify(folder, rom=ROM):
    if not __debug__:
        raise ValueError('Python assertions are required')
    rom = Path(rom).resolve()
    symbols = rom.with_suffix('.noi')
    initial = (digest(rom), digest(symbols))
    t = Rapid(Path(folder), rom)
    try:
        t.key('a', 'ORIGIN')
        t.pick_seed(0x51a7)
        t.tap('down', intro.DEED)
        t.tap('a', duration=60)
        overview = t.audit(1)
        t.action('b', FIELD)
        detail = t.audit(3)
        assert (digest(rom), digest(symbols)) == initial
        return dict(rom_sha256=initial[0], symbols_sha256=initial[1], pyboy=version('pyboy'),
                    seed='51A7', routes=[overview, detail], passed=True)
    finally:
        t.p.stop(save=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path, nargs='?', default=BUILD / 'playtest/codex/rapid')
    options = parser.add_mutually_exclusive_group()
    options.add_argument('--rom', type=Path)
    options.add_argument('--build', type=Path, default=BUILD)
    args = parser.parse_args()
    result = qualify(args.out, args.rom or args.build / 'undertaking.gbc')
    (args.out / 'rapid.json').write_text(json.dumps(result, indent=2) + '\n')
