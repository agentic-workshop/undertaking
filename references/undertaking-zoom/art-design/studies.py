#!/usr/bin/env python3
"""Review the editable mine art at the cartridge's native dimensions."""

import argparse
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ACCEPTANCE = ROOT / 'acceptance/undertaking-zoom/art-design'
MINE = ROOT / 'mine'
FIELD_W, FIELD_H = 160, 128
CELL, TILE = 24, 8
ART_GROUPS = ('geology', 'plant', 'settlement', 'objects', 'interface')
PHASES = {
    'day': ((10, 19, 27), (14, 23, 29), (23, 28, 29), (4, 5, 6), (13, 16, 16), (31, 27, 18)),
    'dusk': ((6, 8, 17), (15, 11, 21), (30, 17, 12), (4, 4, 7), (14, 10, 14), (31, 24, 15)),
    'night': ((2, 3, 8), (3, 5, 12), (9, 12, 19), (2, 3, 5), (7, 9, 14), (28, 23, 14)),
    'dawn': ((8, 13, 24), (17, 16, 25), (31, 23, 16), (4, 5, 7), (12, 12, 17), (31, 25, 18)),
}


def rgb(rgb555):
    return tuple((value << 3) | (value >> 2) for value in rgb555)


def load_palettes():
    result = {'BG': [], 'OBJ': []}
    for line in (MINE / 'assets/palettes.txt').read_text().splitlines():
        if not line or line.startswith('#'):
            continue
        layer, _, *colors = line.split()
        result[layer].append(tuple(rgb(tuple(map(int, color.split(',')))) for color in colors))
    result['OBJ'].append(tuple(rgb(color) for color in ((0, 0, 0), (31, 27, 16), (24, 28, 31), (8, 10, 14))))
    return result


PALETTES = load_palettes()


@dataclass(frozen=True)
class Role:
    name: str
    group: str
    layer: str
    palette: int
    planes: tuple
    pixels: tuple
    compact: str | None
    origin: tuple | None

    def colors(self, index):
        return PALETTES['OBJ' if self.layer == 'obj' else 'BG'][index]


def load_roles():
    groups, roles = {}, {}
    for group in ART_GROUPS:
        document = json.loads((HERE / f'{group}.json').read_text())
        groups[group] = document
        for name, value in document['roles'].items():
            assert name not in roles, f'Duplicate native role: {name}'
            layer = value.get('layer', 'obj' if group == 'objects' else 'bg').lower()
            if layer == 'sprite':
                layer = 'obj'
            assert layer in {'bg', 'sky', 'obj'}, (name, layer)
            rows = tuple(value['pixels'])
            assert len(rows) == CELL and all(len(row) == CELL for row in rows), name
            allowed = set('.123' if layer == 'obj' else '.0123')
            assert all(set(row) <= allowed for row in rows), name
            palette = value['palette']
            planes = tuple(value.get('tile_palettes', [palette] * 9))
            assert len(planes) == 9 and all(index in range(8) for index in planes), name
            for coordinate in ('pivot', 'origin'):
                if coordinate in value:
                    assert len(value[coordinate]) == 2 and all(0 <= v < CELL for v in value[coordinate]), name
            roles[name] = Role(name, group, layer, palette, planes, rows, value.get('compact'),
                               tuple(value['origin']) if 'origin' in value else None)
    for role in roles.values():
        if role.compact:
            assert role.compact in roles, (role.name, role.compact)
    return groups, roles


def flipped(pattern, flip_x, flip_y):
    if flip_x:
        pattern = tuple(row[::-1] for row in pattern)
    if flip_y:
        pattern = pattern[::-1]
    return pattern


def encode(pattern):
    return bytes(sum(((int(value) >> bit) & 1) << (7 - x) for x, value in enumerate(row))
                 for row in pattern for bit in range(2))


def decode(data):
    return tuple(''.join(str(((lo >> x) & 1) | (((hi >> x) & 1) << 1))
                         for x in range(7, -1, -1)) for lo, hi in zip(data[::2], data[1::2]))


def canonical(pattern):
    assert decode(encode(pattern)) == pattern
    return min(encode(flipped(pattern, x, y)) for x in (0, 1) for y in (0, 1))


def pieces(role):
    if role.origin:
        boxes = [role.origin]
    else:
        boxes = [(x, y) for y in range(0, CELL, TILE) for x in range(0, CELL, TILE)]
    result = []
    for x, y in boxes:
        pattern = tuple(row[x:x + TILE] for row in role.pixels[y:y + TILE])
        if role.layer == 'obj' and not any(set(row) - {'.'} for row in pattern):
            continue
        result.append((x, y, canonical(tuple(row.replace('.', '0') for row in pattern))))
    return result


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Preview:
    def __init__(self, groups, roles):
        self.groups = groups
        self.roles = roles
        self.font = {}
        for line in (MINE / 'assets/panel-font.txt').read_text().splitlines():
            if line.startswith('"'):
                character, bitmap = re.match(r'("(?:\\.|[^"\\])*")(.*)', line).groups()
                self.font[json.loads(character)] = bitmap.split()
        self.panel_art = self.load_tiles(MINE / 'assets/panel.txt')
        self.hud_art = self.load_tiles(MINE / 'assets/hud.txt')
        self.samples = {}

    @staticmethod
    def load_tiles(path):
        return {label: tuple(pixels.split()) for label, pixels in re.findall(
            r'^\[([A-Z_]+) [A-Z]+\]\n((?:[0-3]{8}\n){8})', path.read_text(), re.MULTILINE)}

    @lru_cache(maxsize=None)
    def stamp(self, role_name, phase=None, relative_y=0, palette=None, mirror=False):
        role = self.roles[role_name]
        image = Image.new('RGBA', (CELL, CELL))
        rows = role.pixels
        for y, row in enumerate(rows):
            for x, value in enumerate(row):
                if value == '.' or (role.layer == 'obj' and value == '0'):
                    continue
                number = role.planes[3 * (y // TILE) + x // TILE] if palette is None else palette
                colors = role.colors(number)
                if role.layer == 'sky' or (role.group == 'settlement' and role.layer == 'bg' and number == 6):
                    colors = self.sky_colors(phase or 'day', relative_y + y)
                image.putpixel((CELL - 1 - x if mirror else x, y), (*colors[int(value)], 255))
        return image

    @staticmethod
    def sky_colors(phase, y):
        zenith, middle, horizon, *ink = PHASES[phase]
        y = min(112, max(0, (y // 4) * 4))
        lower, upper, theta = (zenith, middle, y / 56) if y < 56 else (middle, horizon, (y - 56) / 56)
        sky = tuple(round(a + (b - a) * theta) for a, b in zip(lower, upper))
        return tuple(rgb(value) for value in (sky, *ink))

    def sky(self, phase):
        image = Image.new('RGBA', (FIELD_W, FIELD_H))
        for y in range(FIELD_H):
            image.paste(self.sky_colors(phase, y)[0], (0, y, FIELD_W, y + 1))
        return image

    def from_cell(self, image, name, x, y, camera, **attrs):
        self.place(image, name, x * CELL, y * CELL, camera, **attrs)

    def place(self, image, name, x, y, camera, **attrs):
        if name is None:
            return
        x, y = x - camera[0], y - camera[1]
        if x <= -CELL or y <= -CELL or x >= FIELD_W or y >= FIELD_H:
            return
        stamp = self.stamp(name, relative_y=y, **attrs)
        image.paste(stamp, (x, y), stamp)

    def hud(self, image, values):
        labels = (('CASH', 'ORE', 'CREW', 'THREAT'), ('POWER', 'CLOCK', 'ARROW', 'WORK'))
        widths = ((5, 5, 3, 3), (7, 3, 3, 5))
        for row in range(2):
            y = FIELD_H + row * TILE
            for col in range(4):
                x = col * 40
                for tile in range(5):
                    self.ui_tile(image, self.hud_art['HUD_EDGE' if tile == 4 else 'HUD_FILL'], x + TILE * tile, y, 7)
                icon = [list(pixels) for pixels in self.hud_art[f'ICON_{labels[row][col]}']]
                bezel = self.hud_art['HUD_START']
                for line in range(TILE):
                    for pixel in range(TILE):
                        if line in (0, 7) or pixel < 2:
                            icon[line][pixel] = bezel[line][pixel]
                self.ui_tile(image, icon, x, y, 7)
                width = widths[row][col]
                self.text(image, values[row][col].rjust(width), x + 36 - 4 * width, y + 1, 7)

    @staticmethod
    def ui_tile(image, rows, x, y, palette, flip_x=False, flip_y=False):
        for dy, row in enumerate(flipped(tuple(rows), flip_x, flip_y)):
            for dx, index in enumerate(row):
                image.putpixel((x + dx, y + dy), PALETTES['BG'][palette][int(index)])

    def text(self, image, label, x, y, palette):
        for col, character in enumerate(label):
            for dy, row in enumerate(self.font[character]):
                for dx, ink in enumerate(row):
                    if ink == 'X':
                        image.putpixel((x + 4 * col + dx, y + dy), PALETTES['BG'][palette][3])

    def panel(self, image, labels, top=8):
        # Same 8px frame pieces, text, and focus footprint as the mine panel.
        bottom = top + 8 * (len(labels) + 1)
        for y in range(top, bottom + 1, TILE):
            for x in range(8, 145, TILE):
                if x in (8, 144):
                    name = 'CORNER' if y in (top, bottom) else 'VERTICAL'
                else:
                    name = 'HORIZONTAL' if y in (top, bottom) else 'EMPTY'
                self.ui_tile(image, self.panel_art[name], x, y, 0, x == 144, y == bottom)
        for index, label in enumerate(labels):
            y = top + TILE * (index + 1)
            self.text(image, label, 24, y + 1, 0)
            if index == 1:
                self.ui_tile(image, self.panel_art['FOCUS'], 16, y, 0)
        return (8, top, 152, bottom + TILE)

    def finish(self, name, field, values=None):
        image = Image.new('RGB', (FIELD_W, FIELD_H + 16))
        image.paste(field.convert('RGB'))
        self.hud(image, values or (('400', '28', '6', '0'), ('2/2', '96', '8', '0/24')))
        self.samples[name] = image
        return image

    def machines(self, name, rows):
        image = Image.new('RGBA', (FIELD_W, FIELD_H), PALETTES['BG'][1][0])
        camera = (8, 0)
        for y, places in enumerate(rows):
            world_y = y * 2
            for x, role in enumerate(places):
                self.from_cell(image, 'gallery_lamp' if x in (1, 3, 5) else 'gallery_roof_lit', x, world_y, camera)
                self.from_cell(image, 'gallery_floor_lit', x, world_y + 1, camera)
                self.from_cell(image, role, x, world_y + 1, camera)
        self.from_cell(image, 'reticle_alt', 3, 3, camera)
        return self.finish(name, image)

    def group(self, name):
        return {key: role for key, role in self.roles.items() if role.group == name}

    def surface(self, stage, phase, camera, freight=False, name=None):
        image = self.sky(phase)
        layout = self.groups['settlement']['layouts']
        if phase == 'night':
            for x, y in ((6, 0), (8, 1), (11, 0), (13, 0), (16, 1), (18, 0)):
                self.from_cell(image, 'sky_stars_0', x, y, camera, phase=phase)
        self.place(image, 'sky_moon' if phase in ('dusk', 'night') else 'sky_sun',
                   {'day': 110 if camera[0] < 120 else 220, 'dusk': 170, 'night': 302, 'dawn': 142}[phase],
                   {'day': 12, 'dusk': 27, 'night': 17, 'dawn': 19}[phase], camera)
        for rows, ridge in ((layout.get('ridge', []), True), (layout[stage], False)):
            for y, row in enumerate(rows):
                for x, role in enumerate(row):
                    shift = camera[1] // 16 * 8 if ridge else 0
                    self.place(image, role, CELL*x, CELL*y + shift, camera, phase=phase)
        for x in range(20):
            for y in range(5, 8):
                role = ('shaft_cable_a' if y % 2 else 'shaft_cable_b') if x == 10 else (
                    ('loam_a', 'loam_b') if y == 5 else ('subsoil_a', 'subsoil_b'))[(x + y) % 2]
                self.from_cell(image, role, x, y, camera)
        self.from_cell(image, 'shaft_head_cable', 10, 4, camera)
        self.from_cell(image, 'crane_hook', 15, 4, camera, phase=phase)
        self.from_cell(image, 'truck_anchor', 16, 4, camera, phase=phase)
        self.from_cell(image, 'cage_g1' if freight else 'cage_empty', 10, 6, camera)
        if freight:
            self.from_cell(image, 'crane_g2', 15, 4, camera)
            self.from_cell(image, 'truck_g3', 16, 4, camera)
        else:
            self.from_cell(image, 'truck_empty', 16, 4, camera)
        if stage == 'town':
            self.place(image, 'smog_1', 142, 15, camera, phase=phase)
            self.place(image, 'smog_0', 165, 7, camera, phase=phase)
        cap_y = {'camp': 55, 'workshop': 31, 'town': 23}[stage]
        self.place(image, 'smoke_plume_1', 192, cap_y, camera)
        self.from_cell(image, 'rook_0', 10, 1, camera)
        col = 15 if freight else 10
        self.from_cell(image, 'reticle', col, 4, camera)
        return self.finish(name or f'surface-{stage}-{phase}', image)

    def gallery(self, name, camera, mode, compact=False, panel=False):
        image = Image.new('RGBA', (FIELD_W, FIELD_H), PALETTES['BG'][1][0])
        for y in range(7):
            for x in range(9):
                mode_palette = 2 if mode == 'gallery' else 6
                role = ('shale_a', 'shale_b', 'shale_c', 'shale_d')[(x * 3 + y * 7) % 4]
                color = mode_palette
                if y == 1:
                    role = ('bedding_a', 'bedding_b', 'bedding_c', 'bedding_d')[x % 4]
                elif y == 2 and 1 <= x <= 7:
                    role = 'gallery_lamp' if x in (2, 5, 7) else 'gallery_roof_lit'
                    color = None
                elif y == 3 and 1 <= x <= 7:
                    role = 'rail_switch' if x in (6, 7) else 'rail_lit'
                    color = None
                elif y == 3 and x == 0:
                    role, color = 'dig_face_left', None
                elif y == 4 and x in (1, 2, 3, 5, 6, 7):
                    role = ('ironstone_a', 'copper_b', 'cleavable_copper', 'violet_ore', 'foxfire', 'foxfire_glint')[(x - 1) % 5 + (x == 7)]
                    color = None
                elif y == 5:
                    role = 'rock_cap_a' if x % 2 else 'rock_cap_b'
                elif y == 6:
                    role = 'bedrock'
                if x == 4 and 1 <= y < 6:
                    role, color = ('shaft_cable_a' if y < 3 else 'shaft_base' if y == 5 else 'shaft_b'), None
                self.from_cell(image, role, x, y, camera, palette=color)

        if mode == 'gallery':
            fixed = [('plant_drill_track_basic', 1), ('plant_boiler_track_basic', 3), ('plant_turret_track_fast', 6)]
            moving = [('cart_g2', 2, 3), ('cage_g3', 4, 3), ('worker_1', 5, 3), ('cart_g1', 6, 3), ('bat_0', 5, 2)]
            cursor = (2, 3)
        else:
            fixed = [('plant_turret_track_basic', 1), ('plant_arc_capacitor_track_fast', 7)]
            moving = [('plant_turret_raised', 1, 3), ('fungus_0', 2, 3), ('vine_1', 3, 3),
                      ('cage_armoured_g2', 4, 3), ('ooze_1', 5, 3), ('cart_g3', 6, 3),
                      ('plant_arc_fire', 7, 3), ('arc_spark_0', 5, 3, 4, -6), ('shot_1', 2, 3, -8, -4)]
            cursor = (6, 3)
        for role, x in fixed:
            self.from_cell(image, role, x, 3, camera)
        if compact:
            # Two distinct OBJ stamps share the selected cell with four corner pieces.
            moving[2] = ('vine_1', 6, 3, -5, 0)
            moving.append(('arc_spark_1', 6, 3, 5, -5))
            moving.append(('plume_2', 4, 3))
        if name == 'cropped-edge':
            cursor = (4, 3)
        panel_bounds = (8, 16, 152, 64) if panel else None
        allocation = self.objects(image, moving, cursor, camera, compact, panel_bounds)
        values = (('286', '178', '6', '0' if mode == 'gallery' else '3'), ('2/4', '73', '40', '8/24'))
        result = self.finish(name, image, values)
        if panel:
            assert self.panel(result, ('MINE OFFICE', '1x Overview', 'Return to Surface', 'B Back'), 16) == panel_bounds
        return allocation

    def objects(self, image, moving, cursor, camera, compact, panel):
        lines = Counter()
        chosen, hidden = [], []
        ordered = [('reticle', *cursor)] + moving

        def geometry(role, fx, fy):
            lines = Counter()
            offsets = []
            if role.name.startswith('plant_') and not role.name.endswith('_compact'):
                # Keep the fixed pedestal on the BG for the two defence weapons.
                role = Role(role.name, role.group, 'obj', role.palette, role.planes, role.pixels,
                            role.compact, role.origin)
            for u, v, _ in pieces(role):
                left, top = fx + u, fy + v
                right, bottom = left + TILE, top + TILE
                if min(right, FIELD_W) <= max(left, 0) or min(bottom, FIELD_H) <= max(top, 0):
                    continue
                if panel and left < panel[2] and right > panel[0] and top < panel[3] and bottom > panel[1]:
                    continue
                if bottom > FIELD_H:
                    continue
                offsets.append((u, v))
                lines.update(range(max(0, top), bottom))
            return lines, offsets

        ambient = ('plume', 'bat', 'rook')
        for role_name, x, y, *delta in ordered:
            role = self.roles[role_name]
            compact_role = self.roles.get(role.compact)
            dx, dy = delta or (0, 0)
            fx, fy = x * CELL - camera[0] + dx, y * CELL - camera[1] + dy
            if compact and role_name.startswith(ambient):
                hidden.append(role_name)
                continue
            patch = compact_role or role
            scan, offsets = geometry(patch, fx, fy)
            if not offsets or max((lines + scan).values(), default=0) > 10 or sum(len(g) for _, _, _, g, _ in chosen) + len(offsets) > 40:
                hidden.append(role_name)
                continue
            lines.update(scan)
            chosen.append((patch.name, fx, fy, offsets, role_name))

        # Preserve one slot per meaningful compact stamp before restoring detail.
        if not compact:
            for index, (patch, fx, fy, offsets, role_name) in enumerate(chosen):
                if patch == role_name:
                    continue
                old_scan, _ = geometry(self.roles[patch], fx, fy)
                new_scan, full = geometry(self.roles[role_name], fx, fy)
                candidate = lines - old_scan + new_scan
                count = sum(len(g) for _, _, _, g, _ in chosen) - len(offsets) + len(full)
                if count <= 40 and max(candidate.values(), default=0) <= 10:
                    chosen[index] = (role_name, fx, fy, full, role_name)
                    lines = candidate

        # CGB priority uses the lower OAM index. Paint the least important first.
        for role, x, y, geometry, _ in reversed(chosen):
            stamp = self.stamp(role)
            for u, v in geometry:
                tile = stamp.crop((u, v, u + TILE, v + TILE))
                image.paste(tile, (x + u, y + v), tile)
        return {'admitted': {role: [x, y] for role, x, y, _, _ in chosen}, 'shed_or_outside': hidden,
                'oam': sum(len(g) for _, _, _, g, _ in chosen), 'peak_scanline': max(lines.values(), default=0),
                'scanlines': [lines[y] for y in range(FIELD_H)], 'camera': list(camera),
                'partial_field_cells': any(v % CELL for v in camera) or FIELD_W % CELL != 0 or FIELD_H % CELL != 0,
                'full_reticle': any(role == 'reticle' and len(g) == 4 for role, _, _, g, _ in chosen)}

    def scene_sheet(self, out):
        font = ImageFont.load_default(size=13)
        sheet = Image.new('RGB', (1000, 4 * 326 + 12), '#141820')
        draw = ImageDraw.Draw(sheet)
        for index, (name, image) in enumerate(self.samples.items()):
            x, y = 12 + (index % 3) * 330, 12 + (index // 3) * 326
            draw.text((x, y), name.replace('-', ' ').upper(), font=font, fill='#e9d9b6')
            sheet.paste(image.resize((320, 288), Image.Resampling.NEAREST), (x, y + 22))
            image.save(out / f'{name}.png')
        sheet = sheet.crop((0, 0, 1000, ((len(self.samples) + 2) // 3) * 326 + 12))
        sheet.save(out / 'contact-sheet.png')

    def atlas_sheet(self, group, out):
        roles = self.group(group)
        roles = [role for role in roles.values() if not role.name.endswith('_compact')]
        # Settlement foreground is viewed as joined elevations in the scene sheet.
        if group == 'settlement':
            roles = [role for role in roles if not re.search(r'_[xy]\d+', role.name)]
        cols, width, height = 8, 112, 74
        sheet = Image.new('RGB', (cols * width, (len(roles) + cols - 1) // cols * height), '#141820')
        draw = ImageDraw.Draw(sheet)
        font = ImageFont.load_default(size=9)
        for index, role in enumerate(roles):
            x, y = (index % cols) * width + 4, (index // cols) * height + 4
            stamp = self.stamp(role.name).resize((48, 48), Image.Resampling.NEAREST)
            sheet.paste(stamp, (x, y), stamp)
            if role.compact:
                patch = self.stamp(role.compact).resize((48, 48), Image.Resampling.NEAREST)
                sheet.paste(patch, (x + 51, y), patch)
            label = role.name.replace('plant_', '').replace('_', ' ')
            if len(label) > 22:
                split = label.rfind(' ', 0, 22)
                label = label[:split] + '\n' + label[split+1:]
            draw.multiline_text((x, y + 48), label, font=font, fill='#ded1bb', spacing=0)
        sheet.save(out / f'atlas-{group}.png')


def manifest(groups, roles, out, allocation):
    art_header = (MINE / 'src/art_assets.h').read_text()
    overview = json.loads((HERE / 'inventory.json').read_text())
    for layer, enum, prefix in (('background', 'MineBgTile', 'ART_'), ('objects', 'MineObjTile', 'ART_S_')):
        names = re.search(r'enum ' + enum + r' \{(.*?)_COUNT\n', art_header, re.DOTALL)[1]
        expected = set(re.findall(r'\b' + prefix + r'\w+', names)) - {'ART_BG', 'ART_OBJ'}
        assert expected == set(overview[layer]), (layer, sorted(expected - overview[layer]), sorted(set(overview[layer]) - expected))
    exempt = ('settlement ', 'fixed ')
    for layer in ('background', 'objects', 'dynamic_background', 'dynamic_objects'):
        for key, value in overview[layer].items():
            for name in value if isinstance(value, list) else [value]:
                if name.startswith(exempt) or key in ('SETTLEMENT_DAY_STAGES', 'UNINSTALLED_PLANT'):
                    continue
                assert name in roles, (key, name)

    art = {}
    for name in ART_GROUPS:
        group = [role for role in roles.values() if role.group == name]
        counts = Counter(role.layer for role in group)
        patterns = {kind: {piece[2] for role in group if (role.layer == 'obj') == (kind == 'obj') for piece in pieces(role)}
                    for kind in ('bg', 'obj')}
        art[name] = {'roles': counts, 'unique_bg': len(patterns['bg']), 'unique_obj': len(patterns['obj']),
                     'pattern_bytes': sum(map(len, patterns.values())) * 16}
    raw = {kind: {piece[2] for role in roles.values() if (role.layer == 'obj') == (kind == 'obj') for piece in pieces(role)}
           for kind in ('bg', 'obj')}
    checks = {
        'complete_overview_mapping': True,
        'pattern_bitplanes_round_trip': True,
        'all_native_captures_160x144': all(Image.open(path).size == (160, 144) for path in out.glob('*.png')
                                           if not path.name.startswith(('atlas-', 'contact-'))),
        'crop_and_oam_limits': all(s['partial_field_cells'] and s['oam'] <= 40 and s['peak_scanline'] <= 10 for s in allocation.values()),
        'dense_full_reticle': allocation['overlap-compact']['full_reticle'],
        'dense_compact_freight': any(name.startswith('cart_g3') for name in allocation['overlap-compact']['admitted']),
        'dense_compact_hostiles': all(any(name.startswith(prefix) for name in allocation['overlap-compact']['admitted'])
                                      for prefix in ('fungus', 'vine', 'ooze')),
        'near_edge_cursor_fully_visible': allocation['cropped-edge']['full_reticle'],
        'panel_preserves_cursor_and_fixed_hud': allocation['panel-overlap']['full_reticle'] and
                Image.open(out / 'panel-overlap.png').crop((0, 128, 160, 144)).tobytes() ==
                Image.open(out / 'overlap-compact.png').crop((0, 128, 160, 144)).tobytes(),
        'dense_effect_cue': any(name.startswith(('arc_spark', 'shot')) for name in allocation['overlap-compact']['admitted']),
    }
    for name in ('rail_a', 'rail_b', 'rail_fast', 'rail_lit', 'rail_fast_lit', 'rail_switch'):
        assert all(row[0] == row[-1] and row[0] != '.' for row in roles[name].pixels[19:22]), name
    for name in ('shaft_cable_a', 'shaft_cable_b', 'shaft_head_cable'):
        assert all(row[11] != '0' or row[12] != '0' for row in roles[name].pixels[16:])
    checks['shared_rail_and_cable_anchor'] = True
    assert all(checks.values()), checks
    paths = [HERE / f'{name}.json' for name in (*ART_GROUPS, 'inventory')] + [Path(__file__), *sorted(out.glob('*.png'))]
    report = {
        'description': 'Editable role compositing study using indexed 24×24 sources. OAM is a reference allocation, not cartridge measurement.',
        'screen': [160, 144], 'field': [160, 128], 'cell': [24, 24],
        'overview_art_ids': len(overview['background']) + len(overview['objects']),
        'palettes': {layer: len(values) for layer, values in PALETTES.items()},
        'role_family_costs': art,
        'draft_unique_patterns': {key: len(values) for key, values in raw.items()},
        'draft_unique_pattern_bytes': sum(map(len, raw.values())) * 16,
        'checks': checks, 'allocation': allocation,
        'sha256': {str(path.relative_to(ROOT)): digest(path) for path in paths},
    }
    return json.dumps(report, indent=2) + '\n'


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--out', type=Path, default=ACCEPTANCE)
    args = args.parse_args()
    out = args.out.resolve()
    out.mkdir(exist_ok=True, parents=True)
    groups, roles = load_roles()
    preview = Preview(groups, roles)
    preview.surface('camp', 'day', (16, 0))
    preview.surface('camp', 'day', (176, 0), name='surface-camp-winding')
    preview.surface('workshop', 'dusk', (72, 0))
    preview.surface('town', 'night', (248, 8), freight=True)
    preview.surface('town', 'dawn', (120, 0))
    allocation = {}
    for name, camera, mode, compact, panel in (
        ('loaded-gallery', (16, 16), 'gallery', False, False),
        ('threatened-depth', (24, 24), 'threats', False, False),
        ('overlap-compact', (48, 8), 'threats', True, False),
        ('cropped-edge', (56, 40), 'gallery', False, False),
        ('panel-overlap', (48, 8), 'threats', True, True),
    ):
        allocation[name] = preview.gallery(name, camera, mode, compact, panel)
    preview.machines('plant-conditions', (
        ('plant_drill', 'plant_drill_running_1', 'plant_drill_exhausted_track_basic', 'plant_heavy_drill',
         'plant_heavy_drill_running_1', 'plant_boiler_track_basic', 'plant_boiler_disabled_track_basic'),
        ('plant_turret', 'plant_turret_raised', 'plant_arc_capacitor_track_fast', 'plant_arc_fire',
         'plant_arc_rising', 'plant_crane_winch', 'plant_armoured_lift_head'),
        ('plant_damaged', 'plant_disabled', 'plant_exhausted', 'plant_blocked',
         'plant_no_power', 'plant_repair', 'plant_retired'),
    ))
    preview.scene_sheet(out)
    for name in ART_GROUPS:
        preview.atlas_sheet(name, out)
    (out / 'measurements.json').write_text(manifest(groups, roles, out, allocation))
    print(f'{len(roles)} editable roles, {len(preview.samples)} native-size frame studies')


if __name__ == '__main__':
    main()
