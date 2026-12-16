#!/usr/bin/env python3
"""Capture native speech, its anchors and the contemporary field instrumentation."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True


VOICE_ANSWER = 0xdc70
OAM = 0xfe00
SPEECH_ATTR = 0x0c
TAIL = 80


def objects(memory):
    raw = memory[OAM:OAM + 160]
    stage = [raw[i:i + 4] for i in range(0, len(raw), 4) if raw[i]]
    speech = [item for item in stage if (item[3] & 15) == SPEECH_ATTR and 64 <= item[2] <= TAIL]
    return stage, speech


def check_frame(memory, scale):
    stage, speech = objects(memory)
    assert speech and speech[-1][2] == TAIL
    assert len(speech) <= 9
    for line in range(128):
        assert sum(y - 16 <= line < y - 8 for y, _, _, _ in stage) <= 10
    for y, x, tile, _ in speech:
        top, left = y - 16, x - 8
        assert 0 <= top <= 120 and -2 <= left <= 152
        # The visible tail only uses five rows and columns of its hardware tile.
        bottom, right = top + (8 if tile < TAIL else 5), left + (8 if tile < TAIL else 6)
        if right > 136:
            assert bottom <= 4 or top >= 28
            if scale == 1:
                assert bottom <= 104
            else:
                assert bottom <= 72 or (right <= 152 and top >= 96)
                if right > 152:
                    assert bottom <= 48 or top >= 80
    return speech


def check_pixels(game, speech):
    colors = game.lens.rom_span('_mine_obj_palettes', 7 * 8)
    colors = [int.from_bytes(colors[i:i + 2], 'little') for i in range(32, 40, 2)]
    rgb = [tuple(((color >> shift) & 31) * 8 for shift in (0, 5, 10)) for color in colors]
    image = game.p.screen.image.convert('RGB')
    seen = 0
    for y, x, tile, attr in speech:
        address = 0x8000 + tile * 16
        pattern = game.m[1, address:address + 16]
        if tile == TAIL:
            assert any(pattern)
        for row in range(8):
            source = 7 - row if attr & 0x40 else row
            for col in range(8):
                bit = 7 - col
                shade = ((pattern[2 * source] >> bit) & 1) | (((pattern[2 * source + 1] >> bit) & 1) << 1)
                if shade:
                    assert image.getpixel((x - 8 + col, y - 16 + row)) == rgb[shade], (x, y, tile, attr, row, col)
                    seen += 1
    return seen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mine', type=Path, required=True)
    parser.add_argument('--rom', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    mine = args.mine.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    sys.path[:0] = [str(mine / 'campaign'), str(mine / 'tools/replay')]
    os.environ['UNDERTAKING_HOURS'] = '1'
    os.environ.pop('UNDERTAKING_TRIAL', None)
    import deep_test
    from native import ACTIVE, ENEMY_COUNT, ENEMY_FIELDS, FIELD, LAYOUT_SIZE
    from playtest import ROM, Run

    rom = args.rom.resolve() if args.rom else ROM
    deep_test.ROM = rom

    class VoiceRun(deep_test.Deep):
        def __init__(self, out):
            Run.__init__(self, out, rom=rom)
            self.lens = deep_test.Lens(self)

    lines_module = (mine / 'campaign/menu/voices-lines.mjs').as_uri()
    lines = json.loads(subprocess.check_output([
        'node', '--input-type=module', '-e',
        f'import groups from {json.dumps(lines_module)}; console.log(JSON.stringify(Object.entries(groups).flatMap(([event, group]) => group.short.map(text => [event, text]))))',
    ]))
    scenes = {}

    for scale in (1, 3):
        out = args.out / f'{scale}x'
        out.mkdir(exist_ok=True)
        game = VoiceRun(out)
        observations = {}

        def observe(label, wanted, wait_frames=800):
            initial = game.p.frame_count
            previous_tick = game.lens.snapshot().mine['tick']
            intervals = []
            last = initial
            for _ in range(wait_frames):
                game.advance(1)
                tick = game.lens.snapshot().mine['tick']
                if tick != previous_tick:
                    intervals.append(game.p.frame_count - last)
                    previous_tick = tick
                    last = game.p.frame_count
                if wanted(game.m) and game.settled_mine():
                    break
            else:
                raise AssertionError((scale, label, previous_tick, bytes(game.m[VOICE_ANSWER:VOICE_ANSWER + 4])))
            view = game.lens.view()
            assert scale == view['scale']
            observations[label] = dict(frame=game.p.frame_count, tick=previous_tick,
                                       view=view, tick_intervals=intervals[1:])
            return observations[label]

        try:
            game.launch()
            game.enter()
            game.m[game.sim:game.sim + 2] = [132, 0]
            game.goto(9, 8)
            if scale == 3:
                game.p.button('a', delay=4)
                game.p.button('b', delay=4)
                game.advance(6)
                game.wait(lambda: game.settled_mine() and game.lens.view()['scale'] == 3, 220)

            def speaking(memory, events):
                line = memory[VOICE_ANSWER]
                return line and lines[line - 1][0] in events and bool(objects(memory)[1])

            def silent(memory):
                return not memory[VOICE_ANSWER] and not objects(memory)[1]

            def log_speech(label, events):
                data = observe(label, lambda memory: speaking(memory, events))
                line, x, y, station = game.m[VOICE_ANSWER:VOICE_ANSWER + 4]
                speech = check_frame(game.m, scale)
                game.advance(1)
                assert objects(game.m)[1] == speech
                event, spoken = lines[line - 1]
                data.update(event=event, text=spoken, station=station, anchor=[x, y], oam=speech,
                            lcd_pixels_matched=check_pixels(game, speech))
                assert [x, y] == [7, 8]
                game.capture(label)
                return data

            routine = log_speech('01-quiet-work', {'routine_cut'})
            # The Journal maps different WRAM, so sample the live mine's bank explicitly.
            held_answer = game.m[1, VOICE_ANSWER:VOICE_ANSWER + 4]
            identity = game.lens.view()

            def field_state():
                return (game.r('turn'), game.r('field_timer'),
                        bytes(game.m[game.sim:game.sim + LAYOUT_SIZE]))

            frozen = field_state()
            game.key('start', 'GUIDE')
            assert game.u('tab') == 0 and game.find('OP_SAVE', 0) is not None, game.dump()
            game.advance(70)
            assert field_state() == frozen
            assert not objects(game.m)[1]
            assert game.m[1, VOICE_ANSWER:VOICE_ANSWER + 4] == held_answer
            game.capture('02-paused')
            game.p.button('b', delay=4)
            game.advance(7)
            game.wait(game.settled_mine, 180)
            assert game.m[game.ui + 4:game.ui + 6] == [ACTIVE, FIELD]
            assert field_state() == frozen
            restored = game.lens.view()
            assert all(identity[k] == restored[k] for k in ('x', 'y', 'reticle', 'scale'))
            resumed = log_speech('03-resumed-work', {'routine_cut'})
            assert resumed['text'] == routine['text'] and resumed['tick'] == routine['tick']

            terrain = game.s['_world_terrain_cells']
            game.m[terrain + 20 * 7 + 6] = 0xc0
            game.m[terrain + 20 * 8 + 6] = 0x8b
            enemy = game.sim + LAYOUT_SIZE - ENEMY_COUNT * len(ENEMY_FIELDS)
            game.m[enemy:enemy + len(ENEMY_FIELDS)] = [8, 8, 1, 6, 20, 3, 2]
            attack = log_speech('04-live-attack', {'fungus', 'threat_near', 'brace', 'strike', 'panic'})
            # Change the field-side assignment bit without advancing an unrelated book order.
            station = attack['station']
            posted = game.s['_hours_field_posts'] + station // 8
            game.m[posted] &= ~(1 << (station % 8))
            observe('05-unassigned', silent)
            game.capture('05-unassigned')
            scenes[f'{scale}x'] = observations
        finally:
            game.p.stop(save=False)

    (args.out / 'results.json').write_text(json.dumps({
        'rom_sha256': sha256(rom.read_bytes()).hexdigest(), 'lenses': scenes,
    }, indent=2) + '\n')


if __name__ == '__main__':
    main()
