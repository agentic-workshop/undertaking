#!/usr/bin/env python3
"""Compile editable detail cells into packed CGB patterns, sites and OBJ stamps."""

import argparse
from dataclasses import dataclass
import hashlib
from itertools import groupby
import json
from pathlib import Path
import os
import re
import subprocess
from tempfile import TemporaryDirectory

TILE = 8
CELL = 24
SURFACE_W, SURFACE_H = 60, 15
STAGES = ('camp', 'workshop', 'town')
NIGHT_STARS = (('sky_stars_0', 3, 0), ('sky_stars_0', 11, 0),
               ('sky_stars_1', 7, 1), ('sky_stars_1', 15, 0))
YARD_ANCHORS = (('crane_hook', 15, 4), ('truck_anchor', 16, 4))
SKY_PALETTE = 6
RELIEF_COUNT = 8
PATTERN_MASK = 0x07ff
PALETTE_SHIFT = 11
FLIP_X, FLIP_Y = 0x4000, 0x8000
DELTA = 0x2000
TRANSPARENT = ('.' * TILE,) * TILE
SOURCES = ('geology', 'plant', 'settlement', 'objects', 'interface')
MINE = Path(__file__).resolve().parents[2]
SOURCE_DIR = MINE / 'assets/zoom'
SRC_DIR = MINE / 'src'
ART_HEADER = SRC_DIR / 'art_assets.h'
CAPTURE = MINE / 'tests/art/zoom_capture.c'
PALETTES = MINE / 'assets/palettes.txt'
OUTPUTS = ('zoom_assets.c', 'zoom_assets.h', 'zoom_patterns_a.c',
           'zoom_patterns_b.c', 'zoom_patterns_c.c')

# Exact ONO-039 linker-bank free space before the zoom runtime. Keep room for
# the verified banked reader and stock owners before placing immutable data.
PATTERN_A_MAX = 740
PATTERN_B_FREE = 12200
PATTERN_B_MAX = 220
PATTERN_C_MAX = 640
ARCHIVED_MARKERS = ('settlement ', 'fixed ')
FLOORED_PLANT = ('plant_drill', 'plant_heavy_drill', 'plant_boiler_',
                 'plant_turret_pad', 'plant_arc_capacitor', 'plant_crane_post')

# Explicit defaults from mine/assets/palettes.txt. Existing BG palette attrs
# provide the ore/stratum choice for these indexed roles.
INHERITED = ('shale_', 'slate_', 'iron_', 'violet_', 'bedding_', 'rock_cap',
             'bedrock', 'subsoil_', 'ironstone_', 'copper_', 'cleavable_copper',
             'foxfire')


@dataclass(frozen=True)
class Art:
    layer: str
    palette: int
    planes: tuple
    pixels: tuple
    origin: tuple | None = None
    compact: str | None = None
    pivot: tuple | None = None


def read_source(root):
    docs = {}
    art = {}
    for family in SOURCES:
        docs[family] = json.loads((root / f'{family}.json').read_text())
        for name, value in docs[family]['roles'].items():
            if name in art:
                raise ValueError(f'Duplicate role {name}')
            layer = value.get('layer', 'obj' if family == 'objects' else 'bg')
            rows = tuple(value['pixels'])
            if len(rows) != CELL or any(len(row) != CELL for row in rows):
                raise ValueError(f'{name}: expected a {CELL}×{CELL} image')
            domain = set('.123' if layer == 'obj' else '.0123')
            if any(set(row) - domain for row in rows):
                raise ValueError(f'{name}: invalid indexed color')
            palette = value['palette']
            planes = tuple(value.get('tile_palettes', [palette] * 9))
            if layer not in ('bg', 'obj', 'sky') or len(planes) != 9 or not all(0 <= n < 8 for n in planes):
                raise ValueError(f'{name}: invalid palette or layer')
            origin = tuple(value['origin']) if 'origin' in value else None
            pivot = tuple(value['pivot']) if 'pivot' in value else None
            if origin and (len(origin) != 2 or not all(0 <= n <= CELL - TILE for n in origin)):
                raise ValueError(f'{name}: invalid compact-piece origin')
            if pivot and (len(pivot) != 2 or not all(0 <= n < CELL for n in pivot)):
                raise ValueError(f'{name}: invalid pivot')
            art[name] = Art(layer, palette, planes, rows, origin, value.get('compact'), pivot)
    return docs, art


def tile_pixels(image, x, y):
    return tuple(row[x:x + TILE] for row in image[y:y + TILE])


def over(bottom, top):
    return tuple(''.join(old if new == '.' else new for old, new in zip(a, b))
                 for a, b in zip(bottom, top))


def transform(rows, flags):
    if flags & FLIP_X:
        rows = tuple(row[::-1] for row in rows)
    if flags & FLIP_Y:
        rows = rows[::-1]
    return rows


def encode(rows):
    return bytes(sum(((int(value) >> bit) & 1) << (7 - x) for x, value in enumerate(row))
                 for row in rows for bit in range(2))


def decode(data):
    rows = []
    for lo, hi in zip(data[::2], data[1::2]):
        rows.append(''.join(str(((lo >> x) & 1) | (((hi >> x) & 1) << 1)) for x in range(7, -1, -1)))
    return tuple(rows)


class Patterns:
    def __init__(self):
        self.indices = {}
        self.values = []
        self.by_layer = {'bg': set(), 'obj': set()}

    def tile(self, rows, palette, layer):
        source = tuple(row.replace('.', '0') for row in rows)
        data, flags = min((encode(transform(source, flags)), flags)
                          for flags in (0, FLIP_X, FLIP_Y, FLIP_X | FLIP_Y))
        index = self.indices.get(data)
        if index is None:
            index = len(self.values)
            self.indices[data] = index
            self.values.append(data)
        if index > PATTERN_MASK:
            raise ValueError(f'The catalog exceeds the {PATTERN_MASK + 1}-pattern packed format')
        self.by_layer[layer].add(index)
        assert transform(decode(self.values[index]), flags) == source
        return index | (palette << PALETTE_SHIFT) | flags


def role_enum(header, name):
    block = re.search(r'enum ' + name + r'\s*\{(.*?)\};', header, re.DOTALL)[1]
    return re.findall(r'\bART_(?!BG_COUNT\b|OBJ_COUNT\b)[A-Z_0-9]+\b', block)


def art_variants(art, overview):
    # The authored plates own the body and its footing. The live BG uses a
    # separate gallery floor or rail plate, beneath the OBJ at local row 18.
    for name in tuple(art):
        if name.startswith(('plant_drill', 'plant_heavy_drill')):
            source = art[name]
            if source.layer == 'bg' and 'track' not in name:
                palette = 5 if 'heavy' in name else 4
                target = f'{name}_obj'
                pixels = tuple(row.replace('0', '1') for row in source.pixels)
                compact = 'plant_heavy_drill_compact' if 'heavy' in name else 'plant_drill_compact'
                art[target] = Art('obj', palette, (palette,) * 9, pixels, compact=compact, pivot=(12, 18))
    for family, palette, detail in (
        ('plant_drill', 4, ('..112...', '..13321.', '11222321', '.223231.', '112211..', '.2111...', '.222221.', '11111111')),
        ('plant_heavy_drill', 5, ('.1122...', '.233321.', '12222231', '.232221.', '.23211..', '.2221...', '1122221.', '11111111')),
    ):
        rows = ['.' * CELL] * CELL
        for y, line in enumerate(detail, 11):
            rows[y] = '.' * 8 + line + '.' * 8
        art[f'{family}_compact'] = Art('obj', palette, (palette,) * 9, tuple(rows), (8, 11), pivot=(12, 18))

    objects = dict(overview['objects'])
    for key in objects:
        name = objects[key]
        if f'{name}_obj' in art:
            objects[key] = f'{name}_obj'
    objects['SETTLEMENT_SUN'] = 'sky_sun'
    objects['SETTLEMENT_MOON'] = 'sky_moon'
    objects['SETTLEMENT_BAT_FAINT0'] = 'bat_faint_0'
    objects['SETTLEMENT_BAT_FAINT0 + 1'] = 'bat_faint_1'
    return objects


def background(pat, art):
    names = [name for name, image in art.items() if image.layer == 'bg']
    cells = []
    for name in names:
        image = art[name]
        cell = []
        for y in range(0, CELL, TILE):
            for x in range(0, CELL, TILE):
                rows = tile_pixels(image.pixels, x, y)
                index = (y // 8) * 3 + x // 8
                palette = image.planes[index]
                if name.startswith(INHERITED):
                    palette = 0
                if y == 16 and name.startswith(('rail_', *FLOORED_PLANT)):
                    base = tile_pixels(art['gallery_floor_lit'].pixels, x, y)
                    rows = over(base, rows)
                cell.append(pat.tile(rows, palette, 'bg'))
        cells.append(cell)
    if len(names) >= 255:
        raise ValueError('BG roles need a wider role ID')
    return names, cells


def objects(pat, art):
    names = [name for name, image in art.items() if image.layer == 'obj']
    # The renderer chooses a grade via a shared stride from each empty
    # custody stamp. Preserve that ABI if the editable source is reordered.
    stride = names.index('cart_g1') - names.index('cart_empty')
    for base in ('cart', 'cart_fast', 'cage', 'cage_armoured', 'cage_disabled',
                 'cage_armoured_disabled', 'crane', 'truck'):
        empty = base if base.endswith('_disabled') else f'{base}_empty'
        for grade in range(1, 4):
            if names[names.index(empty) + grade * stride] != f'{base}_g{grade}':
                raise ValueError(f'{base}: freight grade ordering changed')
    if names.index('cage_armoured_empty') - names.index('cage_empty') != (
            names.index('cage_armoured_disabled') - names.index('cage_disabled')):
        raise ValueError('Armoured and disabled cage stamps disagree on the armoured offset')
    stamps, pieces = [], []
    for name in names:
        image = art[name]
        start = len(pieces)
        if image.origin:
            offsets = (image.origin,)
            x, y = image.origin
            for py, row in enumerate(image.pixels):
                for px, value in enumerate(row):
                    if value != '.' and (not x <= px < x + TILE or not y <= py < y + TILE):
                        raise ValueError(f'{name}: opaque pixel outside of compact piece')
        else:
            offsets = [(x, y) for y in range(0, CELL, TILE) for x in range(0, CELL, TILE)]
        for x, y in offsets:
            rows = tile_pixels(image.pixels, x, y)
            if rows != TRANSPARENT:
                palette = image.planes[3 * (y // 8) + x // 8]
                pieces.append((pat.tile(rows, palette, 'obj'), x, y))
        compact = names.index(image.compact) if image.compact else 255
        stamps.append((start, len(pieces) - start, compact))
    for first, count, compact in stamps:
        assert count <= 9 and first + count <= len(pieces)
        assert compact == 255 or stamps[compact][1] == 1
    if len(names) >= 255:
        raise ValueError('OBJ roles need a wider role ID')
    return names, stamps, pieces


def layout_tiles(layout, art):
    tiles = []
    for y in range(SURFACE_H):
        for x in range(SURFACE_W):
            role = layout[y // 3][x // 3]
            tiles.append(tile_pixels(art[role].pixels, x % 3 * 8, y % 3 * 8) if role else TRANSPARENT)
    return tiles


def stage_tiles(pat, material, ridge, stars, variation):
    day_map = []
    night_overrides = {}
    for world_y in range(SURFACE_H):
        for world_x in range(SURFACE_W):
            position = SURFACE_W * world_y + world_x
            max_relief = min(world_y // 2, RELIEF_COUNT - 1)
            day_run = []
            for relief in range(max_relief + 1):
                behind = ridge[position - SURFACE_W * relief]
                day = over(behind, material[position])
                day_run.append(pat.tile(day, SKY_PALETTE, 'bg'))
                if position in stars:
                    night = over(over(stars[position], behind), material[position])
                    if night != day:
                        night_overrides[position] = pat.tile(night, SKY_PALETTE, 'bg')
            if len(set(day_run)) == 1:
                day_map.append(day_run[0])
                continue
            day_run += (RELIEF_COUNT - len(day_run)) * [day_run[-1]]
            day_map.append(variation(tuple(day_run)))
    return day_map, night_overrides


def overlay_tiles(base, art, stamps):
    for name, cx, cy in stamps:
        for y in range(3):
            for x in range(3):
                pos = (cy * 3 + y) * SURFACE_W + cx * 3 + x
                base[pos] = over(base.get(pos, TRANSPARENT), tile_pixels(art[name].pixels, x * 8, y * 8))
    return base


def surface(pat, art, document):
    # A world tile that can be shown with camera Y >= 0 has relief <= its
    # half-height tile row. Runs pad to that last legal sample for lookahead.
    # Runs record only changing entries. The 16-bit base word points to its
    # variant chain using an otherwise unavailable surface palette value of 4.
    source = document['layouts']
    ridge = layout_tiles(source['ridge'], art)
    day_maps = []
    night_map = {}
    runs = {}
    records = []

    def variant(run):
        if run not in runs:
            runs[run] = len(records)
            assert runs[run] < 0x1000
            base = run[0]
            changes = [(relief, tile) for relief, tile in enumerate(run[1:], 1)
                       if tile != run[relief - 1]]
            mask = sum(1 << (relief - 1) for relief, _ in changes)
            records.extend((mask, base & 0xff, base >> 8))
            for _, tile in changes:
                records.extend((tile & 0xff, tile >> 8))
        return DELTA | runs[run]

    stars = overlay_tiles({}, art, NIGHT_STARS)
    for stage in STAGES:
        material = dict(enumerate(layout_tiles(source[stage], art)))
        overlay_tiles(material, art, YARD_ANCHORS)
        day, night = stage_tiles(pat, material, ridge, stars, variant)
        day_maps.append(day)
        for position, value in night.items():
            if position in night_map and night_map[position] != value:
                raise ValueError('Night star changes foreground treatment between stages')
            night_map[position] = value
    return day_maps, records, sorted(night_map.items())


def label(name, prefix):
    return prefix + name.upper()


def wrap(values, fmt, number=12):
    return '\n'.join('    ' + ', '.join(fmt(value) for value in values[i:i + number]) + ','
                     for i in range(0, len(values), number))


def generated():
    return '/* Generated by mine/tools/art/zoom_export.py. */\n'


def declarations(bg, obj, total):
    bg_enum = '\n'.join(f'    {label(name, "ZOOM_BG_")},' for name in bg)
    obj_enum = '\n'.join(f'    {label(name, "ZOOM_OBJ_")},' for name in obj)
    return generated() + f"""#ifndef MINE_ZOOM_ASSETS_H
#define MINE_ZOOM_ASSETS_H

#include <stdint.h>
#include "banking.h"

#define ZOOM_TILE_PATTERN_MASK 0x{PATTERN_MASK:04x}u
#define ZOOM_TILE_PALETTE_SHIFT {PALETTE_SHIFT}u
#define ZOOM_TILE_FLIP_X 0x{FLIP_X:04x}u
#define ZOOM_TILE_FLIP_Y 0x{FLIP_Y:04x}u
#define ZOOM_OBJ_NO_ROLE 0xffu
#define ZOOM_PATTERN_COUNT {total}u

typedef uint16_t ZoomTile;

typedef struct {{
    ZoomTile packed;
    uint8_t x, y;
}} ZoomObjPiece;

typedef struct {{
    uint16_t first;
    uint8_t count, compact;
}} ZoomObjRole;

enum ZoomBgRole {{
{bg_enum}
    ZOOM_BG_ROLE_COUNT
}};

enum ZoomArtObjRole {{
{obj_enum}
#ifdef MINE_CAMPAIGN
    PROFILE_FUNGUS_0, PROFILE_FUNGUS_1, PROFILE_VINE_0, PROFILE_VINE_1,
    PROFILE_OOZE_0, PROFILE_OOZE_1, PROFILE_HIT,
    GLINT_CAGE, GLINT_CRANE, GLINT_TRUCK,
#endif
    ZOOM_OBJ_ROLE_COUNT
}};

#ifdef MINE_CAMPAIGN
extern const uint8_t zoom_bg_roles[];
extern const ZoomTile zoom_bg_cells[][9];
#else
extern const uint8_t zoom_bg_roles[160];
extern const ZoomTile zoom_bg_cells[ZOOM_BG_ROLE_COUNT][9];
#endif
extern const uint8_t zoom_obj_roles[116];
extern const uint8_t zoom_obj_flip[116];
extern const ZoomObjRole zoom_obj_stamps[ZOOM_OBJ_ROLE_COUNT];
extern const ZoomObjPiece zoom_obj_pieces[];

ZoomTile zoom_surface_tile(uint8_t stage, uint8_t world_tx, uint8_t world_ty,
                           uint8_t relief, uint8_t night) MINE_BANKED;
void zoom_surface_span(uint8_t stage, uint8_t world_tx, uint8_t world_ty,
                       uint8_t relief, uint8_t night, uint8_t count, ZoomTile *out) MINE_BANKED;
uint8_t zoom_surface_relief_span(uint8_t stage, uint8_t world_tx, uint8_t world_ty,
                                uint8_t from, uint8_t to, uint8_t count, ZoomTile *out) MINE_BANKED;
void zoom_upload_bg_pattern(uint16_t pattern, uint8_t tile, uint8_t bank) MINE_BANKED;
void zoom_upload_obj_pattern(uint16_t pattern, uint8_t tile) MINE_BANKED;

#endif
"""


def metadata(bg_role, bg_cells, obj_role, obj_stamps, obj_pieces, inventory, object_map, header, limits):
    bg_overview = role_enum(header, 'MineBgTile')
    obj_overview = role_enum(header, 'MineObjTile')
    if len(bg_overview) != len(inventory['background']) or len(obj_overview) != len(inventory['objects']):
        raise ValueError('Live overview ABI differs from the reviewed mapping')
    bg1 = {}
    for i, key in enumerate(bg_overview):
        name = inventory['background'][key]
        bg1[i] = label('air' if name.startswith(ARCHIVED_MARKERS) else name, 'ZOOM_BG_')
    for i, key in enumerate(('CABLE_HEAD', 'CABLE_EVEN', 'CABLE_ODD'), 157):
        bg1[i] = label(inventory['dynamic_background'][key], 'ZOOM_BG_')
    obj1 = {i: label(object_map[key], 'ZOOM_OBJ_') for i, key in enumerate(obj_overview)}
    for i, key in enumerate(('SETTLEMENT_SUN', 'SETTLEMENT_MOON', 'SETTLEMENT_BAT_FAINT0', 'SETTLEMENT_BAT_FAINT0 + 1'), 112):
        obj1[i] = label(object_map[key], 'ZOOM_OBJ_')
    mirrored = re.compile(r'(?:WORKER|DRILL|ENEMY)_L[01]|(?:TURRET|TURRET_FIRE|ARC)_L$')
    flip = {i: '0x20u' for i, key in enumerate(obj_overview) if mirrored.search(key)}
    hex16 = lambda value: f'0x{value:04x}u'
    cells = '\n'.join('    { ' + ', '.join(map(hex16, row)) + ' },' for row in bg_cells)
    sprites = '\n'.join(f'    {{ {first}u, {count}u, {compact}u }},' for first, count, compact in obj_stamps)
    pieces = '\n'.join(f'    {{ {hex16(packed)}, {x}u, {y}u }},' for packed, x, y in obj_pieces)
    a, b, c = limits
    return generated() + f'''#include "zoom_assets.h"

void zoom_patterns_a_write(uint16_t index, uint8_t slot, uint8_t plane) MINE_BANKED;
void zoom_patterns_b_write(uint16_t index, uint8_t slot, uint8_t plane) MINE_BANKED;
void zoom_patterns_c_write(uint16_t index, uint8_t slot, uint8_t plane) MINE_BANKED;

const uint8_t zoom_bg_roles[160] = {{
{wrap([bg1.get(i, 'ZOOM_BG_AIR') for i in range(160)], str, 5)}
}};

const ZoomTile zoom_bg_cells[ZOOM_BG_ROLE_COUNT][9] = {{
{cells}
}};

const uint8_t zoom_obj_roles[116] = {{
{wrap([obj1.get(i, 'ZOOM_OBJ_NO_ROLE') for i in range(116)], str, 4)}
}};

const uint8_t zoom_obj_flip[116] = {{
{wrap([flip.get(i, '0u') for i in range(116)], str)}
}};

const ZoomObjRole zoom_obj_stamps[ZOOM_OBJ_ROLE_COUNT] = {{
{sprites}
}};

const ZoomObjPiece zoom_obj_pieces[] = {{
{pieces}
}};

static void upload_pattern(uint16_t pattern, uint8_t tile, uint8_t plane)
{{
    if (pattern < {a}u) {{
        zoom_patterns_a_write(pattern, tile, plane);
    }} else if (pattern < {a+b}u) {{
        zoom_patterns_b_write(pattern - {a}u, tile, plane);
    }} else if (pattern < {a+b+c}u) {{
        zoom_patterns_c_write(pattern - {a+b}u, tile, plane);
    }}
}}

void zoom_upload_bg_pattern(uint16_t pattern, uint8_t tile, uint8_t bank) MINE_BANKED
{{
    upload_pattern(pattern, tile, bank);
}}

void zoom_upload_obj_pattern(uint16_t pattern, uint8_t tile) MINE_BANKED
{{
    upload_pattern(pattern, tile, 2u);
}}
'''


def pattern_bank(suffix, data):
    lines = wrap(bytes().join(data), lambda value: f'0x{value:02x}', 16)
    return generated() + f'''#include "zoom_assets.h"
#include "hal.h"

static const uint8_t patterns[] = {{
{lines}
}};

void zoom_patterns_{suffix}_write(uint16_t index, uint8_t slot, uint8_t plane) MINE_BANKED
{{
    const uint8_t *pixels = patterns + (index << 4u);
    if (plane == 2u) {{
        hal_zoom_obj_pattern(1u, slot, 1u, pixels);
    }} else {{
        hal_zoom_bg_pattern(plane, slot, 1u, pixels);
    }}
}}
'''


def pack_map(maps):
    # Low-detail sky rows often repeat wholesale across stages. RLE is used
    # only for sparse rows to bound the lookup loop at the cost of raw gaps.
    offsets, data = {}, []
    rows_by_stage = []
    for stage in maps:
        rows = []
        for start in range(0, len(stage), SURFACE_W):
            words = tuple(stage[start:start + SURFACE_W])
            if words not in offsets:
                runs = [(len(list(items)), tile) for tile, items in groupby(words)]
                offset = len(data)
                if len(runs) <= 22:
                    offsets[words] = 0x8000 | offset
                    end = 0
                    for length, tile in runs:
                        end += length
                        data.extend((end, tile & 0xff, tile >> 8))
                else:
                    offsets[words] = offset
                    for tile in words:
                        data.extend((tile & 0xff, tile >> 8))
            rows.append(offsets[words])
        rows_by_stage.append(rows)
    return rows_by_stage, data


def surface_data(rows, table, runs, night, maps):
    row_offsets = '\n'.join('    { ' + ', '.join(f'0x{v:04x}' for v in stage) + ' },' for stage in rows)
    night_slots = '\n'.join(f'    {{ {k % SURFACE_W}u, 0x{v:04x}u }},' for k, v in night)
    night_rows = [sum(key < row * SURFACE_W for key, _ in night) for row in range(7)]
    def step_masks(stage):
        masks = []
        for row in range(SURFACE_H):
            mask = 0
            for value in stage[row * SURFACE_W:(row + 1) * SURFACE_W]:
                if value & 0x3800 == DELTA:
                    mask |= runs[value ^ DELTA]
            masks.append(mask)
        # Night stars occupy the six rows above the ridge. Their packed
        # override must never replace a tile returned as a relief change.
        if any(masks[:6]):
            raise ValueError('Relief varies inside the static star rows')
        return masks

    variant_rows = '\n'.join('    { ' + ', '.join(f'0x{mask:02x}' for mask in step_masks(stage)) + ' },'
                             for stage in maps)
    return f'''
static const uint16_t surface_rows[3][{SURFACE_H}] = {{
{row_offsets}
}};

static const uint8_t surface_map[] = {{
{wrap(table, lambda v: f'0x{v:02x}')}
}};

static const uint8_t relief_changes[] = {{
{wrap(runs, lambda v: f'0x{v:02x}')}
}};

static const uint8_t row_relief_steps[3][{SURFACE_H}] = {{
{variant_rows}
}};

static const uint8_t night_rows[] = {{ {", ".join(map(str, night_rows))} }};
static const uint16_t night_stars[][2] = {{
{night_slots}
}};

static const uint8_t relief_masks[] = {{ 0u, 1u, 3u, 7u, 15u, 31u, 63u, 127u }};

static ZoomTile sample_variant(const uint8_t *entry, uint8_t mask)
{{
    static const uint8_t offsets[] = {{ 0u, 2u, 2u, 4u, 2u, 4u, 4u, 6u, 2u, 4u, 4u, 6u, 4u, 6u, 6u, 8u }};
    uint8_t steps = *entry++ & mask;
    entry += offsets[steps & 15u] + offsets[steps >> 4u];
    return entry[0] | ((uint16_t)entry[1] << 8);
}}

static ZoomTile surface_word(const uint8_t *entry, uint8_t relief)
{{
    ZoomTile tile = entry[0] | ((uint16_t)entry[1] << 8);
    if ((tile & 0x3800u) != 0x{SKY_PALETTE << PALETTE_SHIFT:04x}u) {{
        uint8_t mask = relief_masks[relief < {RELIEF_COUNT}u ? relief : {RELIEF_COUNT - 1}u];
        return sample_variant(&relief_changes[tile ^ 0x{DELTA:04x}u], mask);
    }}
    return tile;
}}

static void surface_span(uint8_t stage, uint8_t world_tx, uint8_t world_ty,
                        uint8_t relief, uint8_t night, uint8_t count, ZoomTile *out)
{{
    uint16_t offset;
    uint8_t run, star = 0u, star_end = 0u;
    const uint8_t *entry;

    if (stage >= 3u || world_ty >= {SURFACE_H}u || world_tx >= {SURFACE_W}u ||
        count > {SURFACE_W}u - world_tx) {{
        while (count--) *out++ = 0x{SKY_PALETTE << PALETTE_SHIFT:04x}u;
        return;
    }}
    if (night && world_ty <= 5u) {{
        star = night_rows[world_ty];
        star_end = night_rows[world_ty + 1u];
    }}
    offset = surface_rows[stage][world_ty];
    run = offset >> 15u;
    entry = &surface_map[offset & 0x7fffu];
    if (!run) entry += (uint16_t)world_tx << 1;
    while (count--) {{
        if (run) while (world_tx >= *entry) entry += 3;
        while (star < star_end && night_stars[star][0] < world_tx) ++star;
        if (star < star_end && night_stars[star][0] == world_tx) {{
            *out++ = night_stars[star++][1];
        }} else {{
            *out++ = surface_word(entry + run, relief);
        }}
        if (!run) entry += 2;
        ++world_tx;
    }}
}}

void zoom_surface_span(uint8_t stage, uint8_t world_tx, uint8_t world_ty,
                       uint8_t relief, uint8_t night, uint8_t count, ZoomTile *out) MINE_BANKED
{{
    surface_span(stage, world_tx, world_ty, relief, night, count, out);
}}

ZoomTile zoom_surface_tile(uint8_t stage, uint8_t world_tx, uint8_t world_ty,
                           uint8_t relief, uint8_t night) MINE_BANKED
{{
    ZoomTile tile;
    surface_span(stage, world_tx, world_ty, relief, night, 1u, &tile);
    return tile;
}}

/* A zero word represents a position where this relief step leaves the tile
 * intact. Each changed word has the explicit skyline palette. */
uint8_t zoom_surface_relief_span(uint8_t stage, uint8_t world_tx, uint8_t world_ty,
                                uint8_t from, uint8_t to, uint8_t count, ZoomTile *out) MINE_BANKED
{{
    uint8_t from_mask = relief_masks[from], to_mask = relief_masks[to];
    uint8_t step_mask = from_mask ^ to_mask;
    if (!(row_relief_steps[stage][world_ty] & step_mask)) return 0u;
    uint16_t offset = surface_rows[stage][world_ty];
    uint8_t run = offset >> 15u, any = 0u;
    const uint8_t *entry = &surface_map[offset & 0x7fffu];
    if (!run) entry += (uint16_t)world_tx << 1;
    while (count--) {{
        if (run) while (world_tx >= *entry) entry += 3;
        const uint8_t *word = entry + run;
        ZoomTile tile = 0u;
        if ((word[1] & 0x38u) != {SKY_PALETTE << 3}u) {{
            const uint8_t *variant = &relief_changes[(word[0] | ((uint16_t)word[1] << 8)) ^ 0x{DELTA:04x}u];
            uint8_t steps = *variant & step_mask;
            if (steps) {{
                tile = sample_variant(variant, to_mask);
                if (!(steps & (steps - 1u)) || tile != sample_variant(variant, from_mask)) any = 1u;
                else tile = 0u;
            }}
        }}
        *out++ = tile;
        if (!run) entry += 2;
        ++world_tx;
    }}
    return any;
}}

'''


def generate(source, art_header, palettes):
    docs, art = read_source(source)
    inventory = json.loads((source / 'inventory.json').read_text())
    object_map = art_variants(art, inventory)
    pat = Patterns()
    assert pat.tile(('0' * 8,) * 8, 0, 'bg') == 0
    bg, cells = background(pat, art)
    obj, stamps, pieces = objects(pat, art)
    surface_maps, runs, night = surface(pat, art, docs['settlement'])
    offsets, packed_map = pack_map(surface_maps)
    surface_bytes = 3 * SURFACE_H * 2 + len(packed_map) + len(runs) + 4 * len(night) + 7
    data_b_max = (PATTERN_B_FREE - surface_bytes) // 16
    a = min(len(pat.values), PATTERN_A_MAX)
    b = min(len(pat.values) - a, data_b_max, PATTERN_B_MAX)
    c = len(pat.values) - a - b
    if b < 1 or c > PATTERN_C_MAX:
        raise ValueError(f'ROM banks cannot fit {len(pat.values)} patterns plus {surface_bytes} surface-map bytes '
                         f'with allocations {a}, {b}, {c}')
    sources = {
        'zoom_assets.h': declarations(bg, obj, len(pat.values)),
        'zoom_assets.c': metadata(bg, cells, obj, stamps, pieces, inventory, object_map, art_header.read_text(), (a, b, c)),
        'zoom_patterns_a.c': pattern_bank('a', pat.values[:a]),
        'zoom_patterns_b.c': pattern_bank('b', pat.values[a:a + b]) + surface_data(offsets, packed_map, runs, night, surface_maps),
        'zoom_patterns_c.c': pattern_bank('c', pat.values[a + b:]),
    }
    counts = {
        'roles': {'bg': len(bg), 'obj': len(obj), 'settlement': len(docs['settlement']['layouts'])},
        'bank_pattern_counts': {'4': a, '5': b, '3': c},
        'dictionary_patterns': len(pat.values),
        'patterns_per_layer': {layer: len(ids) for layer, ids in pat.by_layer.items()},
        'compiled_pattern_bytes': 16 * len(pat.values),
        'compiled_surface_map_bytes': surface_bytes,
        'compiled_role_bytes': len(bg) * 18 + len(stamps) * 4 + len(pieces) * 4 + 392,
        'surface_variant_bytes': len(runs),
        'surface_night_stars': len(night),
        'rgb555': rgb555_words(palettes),
        'palette_sha256': hashlib.sha256(palettes.read_bytes()).hexdigest(),
        'source_sha256': {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                          for path in sorted(source.glob('*.json')) if path.name != 'manifest.json'},
        'output_sha256': {name: hashlib.sha256(content.encode()).hexdigest() for name, content in sources.items()},
    }
    return sources, counts, pat.values


def rgb555_words(path):
    result = {'BG': {}, 'OBJ': {}}
    for line in path.read_text().splitlines():
        if not line or line.startswith('#'):
            continue
        layer, name, *colors = line.split()
        rgb = [tuple(map(int, value.split(','))) for value in colors]
        assert len(rgb) == 4 and all(len(components) == 3 and all(0 <= c < 32 for c in components)
                                     for components in rgb), line
        result[layer][name] = [r | (g << 5) | (b << 10) for r, g, b in rgb]
    result['OBJ']['CELESTIAL'] = [0x0000, 0x437f, 0x7f98, 0x3948]
    assert len(result['BG']) == len(result['OBJ']) == 8
    return result


def verify_compiled(source, art_header, outputs, patterns, capture):
    with TemporaryDirectory(prefix='ono-zoom-art-check-') as directory:
        binary = Path(directory) / 'capture'
        c_sources = [outputs / name for name in OUTPUTS if name.endswith('.c')]
        subprocess.run([
            os.environ.get('CC', 'cc'), '-Wall', '-Wextra', '-Werror', '-std=c99',
            '-I', str(outputs), '-I', str(art_header.parent), str(capture),
            *map(str, c_sources), '-o', str(binary),
        ], check=True)
        raw = subprocess.check_output([str(binary), 'patterns'])
        if raw != b''.join(patterns):
            raise ValueError('Compiled bank reader disagrees with encoded bitplanes')
        surface_raw = subprocess.check_output([str(binary), 'surface'])

    docs, art = read_source(source)
    source = docs['settlement']['layouts']
    ridge = layout_tiles(source['ridge'], art)
    stars = overlay_tiles({}, art, NIGHT_STARS)
    entries = iter(zip(surface_raw[::2], surface_raw[1::2]))
    checked = 0
    for stage in STAGES:
        foreground = overlay_tiles(dict(enumerate(layout_tiles(source[stage], art))), art, YARD_ANCHORS)
        for y in range(SURFACE_H):
            for x in range(SURFACE_W):
                position = y * SURFACE_W + x
                for relief in range(y // 2 + 1):
                    land = ridge[position - relief * SURFACE_W]
                    day = over(land, foreground[position])
                    night = over(over(stars.get(position, TRANSPARENT), land), foreground[position])
                    for expected in (day, night):
                        lo, hi = next(entries)
                        tile = lo | (hi << 8)
                        assert (tile >> PALETTE_SHIFT) & 7 == SKY_PALETTE
                        source_rows = tuple(row.replace('.', '0') for row in expected)
                        pixels = transform(decode(patterns[tile & PATTERN_MASK]), tile)
                        assert pixels == source_rows, (stage, x, y, relief, pixels, source_rows)
                        checked += 1
    assert next(entries, None) is None
    print(f'Compiled upload and 2bpp pixel equivalence passed for {len(patterns)} patterns and {checked} surface entries')


def native_fixture(compiler, art_header, outputs, capture, archive):
    from collections import Counter
    from PIL import Image, ImageChops
    from pyboy import PyBoy

    scenes = ('camp-day', 'workshop-dusk', 'town-night-loading', 'town-dawn', 'loaded-gallery',
              'threatened-depth', 'compact-overlap', 'panel-overlap', 'edge-ore-and-bedrock')
    archive.mkdir(parents=True, exist_ok=True)
    rom = archive / 'zoom-atlas.gbc'
    symbols = rom.with_suffix('.noi')
    units = [(capture, 0), (art_header.with_suffix('.c'), 1), (outputs / 'zoom_assets.c', 7),
             (outputs / 'zoom_patterns_a.c', 4), (outputs / 'zoom_patterns_b.c', 5),
             (outputs / 'zoom_patterns_c.c', 3)]
    with TemporaryDirectory(prefix='ono-zoom-art-native-') as directory:
        objects = []
        for source, bank in units:
            obj = Path(directory) / (source.stem + '.o')
            subprocess.run([
                str(compiler), f'-Wf-bo{bank}', '-DMINE_BANKED_ROM', '-I' + str(outputs),
                '-I' + str(art_header.parent), '-c', str(source), '-o', str(obj),
            ], check=True)
            objects.append(str(obj))
        subprocess.run([str(compiler), '-Wl-m', '-Wl-j', '-Wm-yC', '-Wm-yt0x19', '-Wm-yo8',
                        '-o', rom.name, *objects], cwd=archive, check=True)

    fields = {key: int(value, 16) & 0xffff for key, value in
              re.findall(r'^DEF (_zoom_capture_\w+) (0x[0-9a-fA-F]+)$', symbols.read_text(), re.MULTILINE)}
    boy = PyBoy(str(rom), window='null', sound_emulated=False)
    frames = {}
    try:
        for index, scene in enumerate(scenes):
            for _ in range(240):
                boy.tick(1, True)
                if boy.memory[fields['_zoom_capture_done']] == index + 1:
                    break
            else:
                raise ValueError(f'Native fixture timed out while rendering {scene}')
            boy.tick(3, True)
            assert boy.memory[fields['_zoom_capture_case']] == index
            frame = boy.screen.image.convert('RGB')
            assert frame.size == (160, 144) and len(frame.getcolors(256)) > 12
            png = archive / f'{scene}.png'
            frame.save(png)
            positions = list(boy.memory[0xfe00:0xfea0])
            sprites = [y - 16 for y in positions[::4] if 8 < y < 160]
            lines = Counter(line for y in sprites for line in range(max(0, y), y + 8))
            peak = max(lines.values(), default=0)
            assert len(sprites) <= 40 and peak <= 10 and max(lines, default=0) < 128
            frames[scene] = {
                'sha256': hashlib.sha256(png.read_bytes()).hexdigest(),
                'oam': len(sprites),
                'peak_scanline': peak,
                'bg_patterns': boy.memory[fields['_zoom_capture_bg']],
            }
            boy.button('right')
    finally:
        boy.stop(save=False)
    with Image.open(archive / 'compact-overlap.png') as overlap, Image.open(archive / 'panel-overlap.png') as panel:
        hud = (0, 128, 160, 144)
        assert overlap.crop(hud).tobytes() == panel.crop(hud).tobytes()
        assert ImageChops.difference(overlap, panel).getbbox() is not None
    report = {
        'method': 'Native GBDK atlas fixture. PPU paints editable assets compiled by zoom_export.py.',
        'rom_sha256': hashlib.sha256(rom.read_bytes()).hexdigest(),
        'noi_sha256': hashlib.sha256(symbols.read_bytes()).hexdigest(),
        'capture_source_sha256': hashlib.sha256(capture.read_bytes()).hexdigest(),
        'panel_hud_pixels_equal': True,
        'frames': frames,
    }
    (archive / 'capture-manifest.json').write_text(json.dumps(report, indent=2) + '\n')
    # The binary, map and symbols identify the fixture. IHX duplicates the ROM.
    rom.with_suffix('.ihx').unlink()
    print(f'Captured {len(frames)} native LCD atlas compositions')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=SOURCE_DIR)
    parser.add_argument('--src', type=Path, default=SRC_DIR)
    parser.add_argument('--art-header', type=Path, default=ART_HEADER)
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--palettes', type=Path, default=PALETTES)
    parser.add_argument('--capture', type=Path, default=CAPTURE)
    parser.add_argument('--verify-capture', action='store_true')
    parser.add_argument('--lcd-capture', type=Path, help='build and capture a native GBDK atlas fixture')
    parser.add_argument('--lcc', type=Path, default=Path(os.environ.get(
        'GBDK_HOME', Path.home() / 'Library/Application Support/modretro-chromatic/toolchain/.local/gbdk'
    )) / 'bin/lcc')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    outputs, result, patterns = generate(args.source, args.art_header, args.palettes)
    manifest = args.manifest or (args.source / 'manifest.json')
    files = {args.src / name: content for name, content in outputs.items()}
    files[manifest] = json.dumps(result, indent=2) + '\n'
    for path, content in files.items():
        if args.check:
            if not path.exists() or path.read_text() != content:
                raise SystemExit(f'Stale generated artwork: {path}')
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
    if args.verify_capture:
        verify_compiled(args.source, args.art_header, args.src, patterns, args.capture)
    if args.lcd_capture:
        native_fixture(args.lcc, args.art_header, args.src, args.capture, args.lcd_capture.resolve())
    print(json.dumps({k: v for k, v in result.items() if not k.endswith('sha256') and k != 'rgb555'}, indent=2))


if __name__ == '__main__':
    main()
