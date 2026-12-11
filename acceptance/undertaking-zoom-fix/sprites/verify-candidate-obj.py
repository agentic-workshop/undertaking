"""Examine complete OBJ stamps through the normal ONO-049 pad routes."""
import argparse
from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
import sys
from struct import unpack



class Custody:
    def __init__(self, replay, evidence):
        self.replay = replay
        self.atlas = qa.Atlas(replay, SOURCE / 'mine/src')
        self.memory = replay.boy.memory
        self.evidence = evidence
        self.samples = []
        self.stamp_anchors = ()
        self.publications = {}
        self.captures = {}
        self.count = replay.labels['_mine_zoom_cache'] + 2100
        self.stage = self.count + 129
        code = replay.rom_span('_zoom_sprites_detail', 220)
        role_code = re.findall(rb'\x11(..)\xf8.\x6e\x26\x00\x19\xe5', code, flags=re.S)
        qa.require(len(role_code) == 1, 'cannot identify staged OBJ role table in linked function')
        self.roles, = unpack('<H', role_code[0])
        for name, callback in (('zoom_sprites_detail', self.base), ('zoom_sprites_present', self.present)):
            replay.boy.hook_register(*qa.rom_location(replay.labels['_' + name]), callback, None)

    def base(self, _):
        anchors = []
        for slot in range(self.memory[self.count]):
            role = self.memory[self.roles + slot]
            _, _, compact = self.atlas.stamps[role]
            if compact == 255:
                continue
            y, x, tile, flags = self.memory[self.stage + slot * 4:self.stage + (slot + 1) * 4]
            _, _, local_flags, _ = next(self.atlas.stamp(compact))
            flip = (flags ^ local_flags) & 0x60
            local_x, local_y, _, pattern = next(self.atlas.stamp(compact, flip=flip))
            address = 0x8000 + tile * 16
            qa.require(pattern == bytes(self.memory[1, address:address + 16]), 'staged cue lost its pattern lease')
            anchors.append((role, (x - 8 - local_x, y - 16 - local_y), flip))
        self.stamp_anchors = tuple(anchors)

    def present(self, _):
        count = self.memory[self.count]
        oam = bytes(self.memory[self.stage:self.stage + 4 * count]).ljust(160, b'\x00')
        self.publications[oam] = (self.stamp_anchors, bytes(self.memory[self.roles:self.roles + count]))

    def capture(self, scene, frames):
        replay, memory, atlas = self.replay, self.memory, self.atlas
        for _ in range(frames):
            view = replay.view()
            oam = bytes(memory[0xFE00:0xFEA0])
            active = self.publications.get(oam)
            hardware = []
            if active:
                for slot, (y, x, tile, flags) in enumerate(qa.records(oam[:4 * len(active[1])], 4)):
                    address = 0x8000 + tile * 16
                    pattern = bytes(memory[(flags >> 3) & 1, address:address + 16])
                    hardware.append((active[1][slot], (x - 8, y - 16, flags & 0x6f, pattern)))
            replay.frame_advance(render=True)
            if (not active or view.scale != 3 or view.panel_phase or view.camera != replay.view().camera or
                    list(map(tuple, replay.boy.screen.tilemap_position_list[:128])) !=
                    [(view.scx, view.scy, 0, 128)] * 128):
                continue
            image = replay.boy.screen.image.convert('RGB')
            composition = []
            for role, anchor, flip in active[0]:
                _, _, compact = atlas.stamps[role]
                full = tuple(piece for piece in atlas.stamp(role, anchor, flip)
                             if -8 < piece[0] < 160 and -8 < piece[1] <= 120)
                small = tuple(atlas.stamp(compact, anchor, flip))
                actual = Counter(piece for candidate, piece in hardware
                                 if candidate == role and (piece in full or piece in small))
                if actual == Counter(full):
                    representation, stamp = 'full', full
                elif actual == Counter(small):
                    representation, stamp = 'compact', small
                else:
                    representation, stamp = 'invalid', ()
                pixels = qa.field_ink(atlas.ink(stamp))
                local = [atlas.names[role], anchor, representation,
                         sum(image.getpixel(pos) == color for pos, color in pixels.items()), len(pixels)]
                composition.append(local)
                if scene not in self.captures and representation == 'full' and len(stamp) > 2:
                    path = self.evidence / f'{scene}-complete.png'
                    image.save(path)
                    self.captures[scene] = {'path': path.name, 'lcd_frame': replay.frame, 'tick': view.tick,
                                            'sprite': local, 'sha256': qa.digest(path)}
            self.samples.append({'scene': scene, 'lcd_frame': replay.frame, 'tick': view.tick,
                                 'camera': view.camera, 'stamps': composition,
                                 'lcd_sha256': sha256(image.tobytes()).hexdigest()})

    def capture_motion(self, scene, button, frames):
        replay = self.replay
        first = len(self.samples)
        pressed = replay.frame
        replay.boy.button_press(button)
        try:
            self.capture(scene, frames)
        finally:
            replay.boy.button_release(button)
        released = replay.frame
        self.capture(scene, 8)
        samples = self.samples[first:]
        cameras = {sample['camera'] for sample in samples if sample['stamps']}
        qa.require(len(cameras) >= 2, f'{scene} did not capture gameplay stamps at multiple cameras')
        return {'button': button, 'pressed_lcd_frame': pressed, 'released_lcd_frame': released,
                'samples': len(samples), 'cameras_with_stamps': sorted(cameras)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--rom', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--project', required=True, type=Path)
    parser.add_argument('--expected-sha256')
    parser.add_argument('--expected-noi-sha256')
    parser.add_argument('--motion', action='store_true', help='sample complete stamps during held pan and reversal')
    args = parser.parse_args()
    if bool(args.expected_sha256) != bool(args.expected_noi_sha256):
        parser.error('provide both expected hashes together')
    global SOURCE, qa
    SOURCE = args.project.resolve()
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(SOURCE / 'mine/tools/replay'))
    from zoom_stress import ZoomStress, paid_setup, scene_anchors
    from native import rom_location
    spec = spec_from_file_location('sprite_qa', SOURCE / 'acceptance/undertaking-zoom-qa/sprites/replay-sprites.py')
    qa = module_from_spec(spec)
    spec.loader.exec_module(qa)
    qa.rom_location = rom_location
    identity = (qa.digest(args.rom), qa.digest(args.rom.with_suffix('.noi')))
    if args.expected_sha256:
        qa.require(identity == (args.expected_sha256, args.expected_noi_sha256),
                   'ROM or symbol digest differs from the candidate')
    args.out.mkdir(parents=True, exist_ok=True)
    pad, motion = {}, {}
    samples, captures = [], {}
    for route in ('opening', 'paid'):
        replay = ZoomStress(args.rom, args.out)
        probe = Custody(replay, args.out)
        try:
            replay.enter_field()
            if route == 'opening':
                replay.switch_zoom(3)
                probe.capture('surface', 45)
                replay.render_settled()
                replay.move_detail('y', 8)
                probe.capture('shaft', 56)
                if args.motion:
                    motion['shaft-down'] = probe.capture_motion('shaft-down', 'down', 32)
                    motion['shaft-up'] = probe.capture_motion('shaft-up', 'up', 32)
            else:
                replay.until_tick(54)
                paid_setup(replay)
                replay.maintain_paid_workload()
                replay.switch_zoom(3)
                replay.render_settled()
                probe.capture('deep', 90)
                if not replay.ready():
                    replay.render_settled(minimum_frames=1)
                outside = [anchor for anchor in scene_anchors(replay.previous, replay.view())
                           if anchor['kind'] == 'threat' and not anchor['overlaps_field']]
                x, y = min(outside, key=lambda anchor: anchor['site'][1])['site']
                replay.move_detail('x', x)
                replay.move_detail('y', max(0, y - 1))
                replay.render_settled()
                probe.capture('upper', 75)
            samples.extend(probe.samples)
            captures |= probe.captures
            pad[route] = replay.steps
        finally:
            replay.boy.stop(save=False)
    counts = Counter((sample['scene'], stamp[2]) for sample in samples for stamp in sample['stamps'])
    rows = [{'scene': scene, 'representation': representation, 'stamp_observations': count}
            for (scene, representation), count in sorted(counts.items())]
    held_flips, refresh_flips = [], []
    refresh_pairs = Counter()
    for old, new in zip(samples, samples[1:]):
        if old['scene'] != new['scene']:
            continue
        elapsed = new['lcd_frame'] - old['lcd_frame']
        camera_changed = old['camera'] != new['camera']
        tick_changed = old['tick'] != new['tick']
        camera_step = camera_changed and not tick_changed and (
            sum(abs(a - b) for a, b in zip(old['camera'], new['camera'])) <= 24)
        if not camera_changed and not tick_changed and elapsed == 1:
            before = {(role, tuple(anchor)): kind for role, anchor, kind, *_ in old['stamps']}
            for role, anchor, kind, *_ in new['stamps']:
                prior = before.get((role, tuple(anchor)))
                if prior and kind != prior:
                    held_flips.append([new['scene'], new['tick'], new['lcd_frame'], role, anchor, prior, kind])
        elif args.motion and (camera_step or (tick_changed and 1 <= elapsed <= 3)):
            # The reticle can lean on the old camera during a pan. Compare
            # successive camera positions in the same tick to span the latch.
            ox, oy = old['camera']
            nx, ny = new['camera']
            before = {(role, (x + ox, y + oy)): kind for role, (x, y), kind, *_ in old['stamps']}
            for role, (x, y), kind, *_ in new['stamps']:
                anchor = (x + nx, y + ny)
                prior = before.get((role, anchor))
                if prior is None:
                    continue
                if camera_changed:
                    refresh_pairs['camera'] += 1
                if tick_changed:
                    refresh_pairs['tick'] += 1
                if kind != prior:
                    refresh_flips.append([new['scene'], new['tick'], new['lcd_frame'], role, anchor, prior, kind])
    result = {'rom_sha256': identity[0], 'noi_sha256': identity[1],
              'memory_writes': 0, 'counts': rows, 'same_tick_consecutive_changes': held_flips,
              'captures': captures, 'samples': samples, 'pad': pad}
    if args.motion:
        result['motion'] = motion
        result['refresh_comparisons'] = dict(refresh_pairs)
        result['refresh_representation_changes'] = refresh_flips
    (args.out / 'candidate-obj.json').write_text(json.dumps(result, indent=2) + '\n')
    print(len(samples), 'LCD frames', rows, 'same-tick changes:', len(held_flips))
    if args.motion:
        qa.require(refresh_pairs['camera'] and refresh_pairs['tick'], 'no same-anchor sprite across a refresh')
        print('Refresh comparisons:', dict(refresh_pairs), 'representation changes:', len(refresh_flips))
    return int(any(row['representation'] == 'invalid' for row in rows) or bool(held_flips or refresh_flips))


if __name__ == '__main__':
    raise SystemExit(main())
