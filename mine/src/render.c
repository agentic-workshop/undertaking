#include "render.h"

#include <stdint.h>
#include <string.h>

#include "art_assets.h"
#include "hal.h"
#include "hud.h"
#include "sim.h"
#include "ui.h"

enum {
    TILE_PIXELS = 8,
    RING_ROWS = 32,
    PANEL_TEXT_TILES = 15,
    PANEL_TEXT_LENGTH = PANEL_TEXT_TILES * 2,
    FLIP_X = 0x20,
    FLIP_Y = 0x40,
    PANEL_ATTR = 0x88,
    CRANE_HOOK_X = 15,
    SPRITES = 40,
    SPRITES_PER_LINE = 10
};

typedef struct {
    uint8_t tiles[WORLD_W];
    uint8_t attrs[WORLD_W];
} TerrainRow;

const PanelBounds mine_panel_bounds[MINE_PANEL_OPEN + 1u] = {
    [MINE_PANEL_HIDDEN] = { 0, 0, 0, 0 },
    [MINE_PANEL_SEED] = { 8, 8, 4, 2 },
    [MINE_PANEL_UNFOLD] = { 5, 7, 10, 4 },
    [MINE_PANEL_EXPAND] = { 3, 6, 14, 6 },
    [MINE_PANEL_OPEN] = { 1, 5, 18, 8 },
};

static uint8_t bg_world_rows[RING_ROWS];
static uint8_t bg_revisions[RING_ROWS];
static TerrainRow cached_surface[UI_VIEW_ROWS];
static uint8_t cached_surface_valid[UI_VIEW_ROWS];
static uint8_t cached_surface_revision[UI_VIEW_ROWS];
static uint8_t panel_text[UI_MENU_MAX_ROWS][PANEL_TEXT_LENGTH];
static uint8_t panel_styles[UI_MENU_MAX_ROWS];
static uint8_t packed_text[PANEL_TEXT_TILES * TILE_PIXELS];
static uint8_t row_tiles[WORLD_W], row_attrs[WORLD_W];
static uint8_t sprite_lines[UI_VIEW_ROWS];
static uint8_t panel_phase, panel_hold, panel_scroll;
static uint8_t prepared_lines;
static uint8_t sprite_count, previous_sprites, session;

/* The cabin and headframe have fixed silhouettes above the buildable floor. */
static const uint8_t skyline[WORLD_SURFACE_Y][WORLD_W] = {
    [0] = { [5] = ART_CHIMNEY_TOP },
    [1] = {
        [5] = ART_CHIMNEY, [9] = ART_HEADFRAME_TOP_L,
        [10] = ART_HEADFRAME_TOP_R, [11] = ART_CRANE_L,
        [12] = ART_CRANE_M, [13] = ART_CRANE_M, [14] = ART_CRANE_M,
        [CRANE_HOOK_X] = ART_CRANE_R
    },
    [2] = {
        [1] = ART_CABIN_ROOF_L, [2] = ART_CABIN_ROOF, [3] = ART_CABIN_ROOF,
        [4] = ART_CABIN_ROOF, [5] = ART_CABIN_ROOF, [6] = ART_CABIN_ROOF_R,
        [8] = ART_CHIMNEY_TOP, [9] = ART_HEADFRAME_L, [10] = ART_HEADFRAME_R,
        [11] = ART_CRANE_POST, [CRANE_HOOK_X] = ART_CRANE_WINCH
    },
    [3] = {
        [1] = ART_CABIN_WALL, [2] = ART_CABIN_WINDOW, [3] = ART_CABIN_WALL,
        [4] = ART_CABIN_WINDOW, [5] = ART_CABIN_WINDOW, [6] = ART_CABIN_WALL,
        [8] = ART_CHIMNEY, [9] = ART_HEADFRAME_L, [10] = ART_HEADFRAME_R,
        [11] = ART_CRANE_POST, [CRANE_HOOK_X] = ART_CRANE_HOOK,
        [18] = ART_CABIN_ROOF_L, [19] = ART_CABIN_ROOF
    }
};

static uint8_t stratum_palette(uint8_t y)
{
    static const uint8_t palette[] = { ART_P_SHALE, ART_P_SLATE, ART_P_IRON, ART_P_VIOLET };
    return palette[y / WORLD_LEVEL_STRIDE];
}

static uint8_t sky_tile(uint8_t x, uint8_t y, uint8_t pattern)
{
    if (y < WORLD_SURFACE_Y && skyline[y][x] != ART_AIR) {
        return skyline[y][x];
    }
    if (pattern < 2u && y < WORLD_SURFACE_Y) {
        return ART_SURFACE_STAR;
    }
    if (y == WORLD_SURFACE_Y) {
        switch (x) {
            case 1:
            case 4:
            case 6: return ART_CABIN_WALL;
            case 3: return ART_CABIN_DOOR;
            case 2:
            case 5:
            case 19: return ART_CABIN_WINDOW;
            case 7: return ART_PIPE;
            case 9: return ART_BOILER_R;
            case 0:
            case 13: return ART_LAMP;
            case 17: return ART_SURFACE_POST;
            case 18: return ART_CABIN_WALL;
            default: break;
        }
    }
    return ART_SURFACE_SKY;
}

static uint8_t building_tile(uint8_t building, uint8_t pattern, uint8_t lit)
{
    switch (building) {
        case B_DRILL:
        case B_HEAVY_DRILL: return ART_BUILD_DRILL;
        case B_RAIL: return lit ? ART_RAIL_LIT : ART_RAIL_A + (pattern & 1u);
        case B_FAST_CART: return ART_RAIL_SWITCH;
        case B_BOILER: return ART_BOILER_L;
        case B_CRANE: return ART_CRANE_POST;
        case B_TURRET:
        case B_ARC: return ART_TURRET_PAD;
        case B_ARC_CAPACITOR: return ART_BUILD_CAPACITOR;
        case B_ARMOURED_LIFT: return ART_SHAFT_HEAD;
        default: return ART_AIR;
    }
}

static void fill_world_row(uint8_t y, uint8_t *tiles, uint8_t *attrs)
{
    const Terrain *terrain = world_terrain_row(y);
    const Terrain *above = y ? world_terrain_row(y - 1u) : terrain;
    uint8_t bottom = world_shaft_bottom();
    uint8_t stratum = stratum_palette(y);
    uint8_t gallery = y <= bottom && y > WORLD_SURFACE_Y && world_is_service_row(y);
    uint8_t ceiling = y < bottom && y > WORLD_SURFACE_Y && world_is_service_row(y + 1u);
    uint8_t shaft_frontier = y == bottom + 1u && bottom < WORLD_LAST_LEVEL_Y;
    uint8_t bedrock = y == WORLD_H - 1u;
    const BuildingKind *buildings = (gallery || y == WORLD_SURFACE_Y) ?
                                    world_building_row(y) : NULL;
    uint8_t phase = y * 5u, depth_pattern = y >> 1u;
    uint8_t x;
    for (x = 0; x < WORLD_W; ++x, phase += 13u) {
        uint8_t pattern = (phase ^ (x >> 1u) ^ depth_pattern) & 15u;
        uint8_t tile, attr = ART_BG_PALETTE_COUNT;
        uint8_t kind = terrain[x];
        uint8_t building;
        if (kind == TERRAIN_ROCK) {
            /* Solid cells cannot hold machinery. Most of each row follows this path. */
            attr = stratum;
            if (shaft_frontier && x == SHAFT_X) {
                tile = ART_SHAFT_FRONTIER;
                attr = ART_P_BRASS;
            } else if (gallery && world_tunnel_frontier(x, y)) {
                tile = ART_ROCK_SOFT;
                attr = ART_P_BRASS | (x < SHAFT_X ? FLIP_X : 0);
            } else if (bedrock) {
                tile = ART_ROCK_BEDROCK;
            } else if (above[x] == TERRAIN_AIR) {
                tile = ART_ROCK_CAP_A + (pattern & 1u);
            } else {
                tile = ART_ROCK_A + (pattern & 3u);
                if (pattern & 8u) attr |= FLIP_X;
            }
            tiles[x] = tile;
            attrs[x] = attr;
            continue;
        }
        building = buildings ? buildings[x] : B_NONE;
        if (building != B_NONE) {
            tile = building_tile(building, pattern, building == B_RAIL && gallery &&
                                                   world_is_lit(x, y));
            if (building == B_ARMOURED_LIFT) attr = ART_P_IRON;
        } else if (y < WORLD_SURFACE_Y || (y == WORLD_SURFACE_Y && kind == TERRAIN_AIR)) {
            tile = sky_tile(x, y, pattern);
        } else if (kind == TERRAIN_AIR) {
            if (gallery) {
                tile = world_is_lit(x, y) ? ART_GALLERY_LIT : ART_GALLERY_FLOOR;
            } else if (ceiling) {
                if (world_has_lamp(x, y + 1u)) {
                    tile = ART_GALLERY_LAMP;
                } else {
                    tile = ART_GALLERY_BEAM;
                    if (!world_is_lit(x, y + 1u)) attr = ART_P_SLATE;
                }
            } else {
                tile = pattern < 2u ? ART_AIR_DUST : ART_AIR;
            }
        } else if (kind == TERRAIN_SHAFT) {
            if (y == WORLD_SURFACE_Y) tile = ART_SHAFT_HEAD;
            else if (y == bottom) tile = ART_SHAFT_BASE;
            else tile = ART_SHAFT_A + (y & 1u);
        } else if (kind == TERRAIN_SURFACE) {
            tile = ART_SURFACE_FLOOR;
        } else {
            if (kind == TERRAIN_ORE1) {
                tile = ART_ORE_LOW_A + (pattern & 1u);
                attr = ART_P_BRASS;
            } else if (kind == TERRAIN_ORE2) {
                tile = ART_ORE_HIGH_A + (pattern & 1u);
                attr = ART_P_COPPER;
            } else {
                tile = ART_ORE_RICH;
                attr = ART_P_VIOLET;
                if (pattern & 1u) attr |= FLIP_X;
            }
            if (above[x] != TERRAIN_AIR) attr = (attr & FLIP_X) | stratum;
        }
        tiles[x] = tile;
        attrs[x] = attr == ART_BG_PALETTE_COUNT ? mine_bg_default_palettes[tile] : attr;
    }
}

static void draw_world(const PanelBounds *panel)
{
    uint8_t y, slot, revision;
    uint8_t panel_top = ui.scroll + panel->y;
    uint8_t end = ui.scroll + UI_VIEW_ROWS;
    if (end > WORLD_H) end = WORLD_H;
    for (y = ui.scroll; y < end; ++y) {
        slot = y & (RING_ROWS - 1u);
        revision = (y < WORLD_FIRST_LEVEL_Y - 1u && y != WORLD_SURFACE_Y) ?
                   0u : world_row_revision(y);
        if (bg_world_rows[slot] == y && bg_revisions[slot] == revision) {
            continue;
        }
        const uint8_t *tiles = row_tiles, *attrs = row_attrs;
        if (y < UI_VIEW_ROWS) {
            TerrainRow *row = &cached_surface[y];
            if (!cached_surface_valid[y] || cached_surface_revision[y] != revision) {
                fill_world_row(y, row->tiles, row->attrs);
                cached_surface_valid[y] = 1;
                cached_surface_revision[y] = revision;
            }
            tiles = row->tiles;
            attrs = row->attrs;
        } else {
            fill_world_row(y, row_tiles, row_attrs);
        }
        if ((uint8_t)(y - panel_top) < panel->height) {
            uint8_t right = panel->x + panel->width;
            hal_bg_row(0, slot, panel->x, tiles, attrs);
            hal_bg_row(right, slot, WORLD_W - right, &tiles[right], &attrs[right]);
        } else {
            hal_bg_row(0, slot, WORLD_W, tiles, attrs);
        }
        bg_world_rows[slot] = y;
        bg_revisions[slot] = revision;
    }
}

static void reset_seed_rows(void)
{
    uint8_t slot, y;

    /* The skyline and the first two stone rows do not depend on the seed. */
    for (slot = 0; slot < RING_ROWS; ++slot) {
        y = bg_world_rows[slot];
        if (y >= UI_VIEW_ROWS || y == WORLD_SURFACE_Y ||
            (y >= WORLD_FIRST_LEVEL_Y - 1u && y <= WORLD_FIRST_LEVEL_Y + 1u)) {
            bg_world_rows[slot] = 0xff;
        }
    }
    cached_surface_valid[WORLD_SURFACE_Y] = 0;
    memset(&cached_surface_valid[WORLD_FIRST_LEVEL_Y - 1u], 0, 3u);

    /* Below the starter seam and above the next band, only the shaft changes.
     * Keep the cached stone and put its center column back in the new shift. */
    for (y = WORLD_FIRST_LEVEL_Y + 2u; y < UI_VIEW_ROWS; ++y) {
        uint8_t pattern = ((SHAFT_X * 13u + y * 5u) ^ (SHAFT_X >> 1u) ^ (y >> 1u)) & 15u;
        cached_surface[y].tiles[SHAFT_X] = ART_ROCK_A + (pattern & 3u);
        cached_surface[y].attrs[SHAFT_X] = ART_P_SHALE | (pattern & 8u ? FLIP_X : 0);
        cached_surface_revision[y] = world_row_revision(y);
        slot = y & (RING_ROWS - 1u);
        if (bg_world_rows[slot] == y) {
            hal_bg_cell(SHAFT_X, slot, cached_surface[y].tiles[SHAFT_X], cached_surface[y].attrs[SHAFT_X]);
            bg_revisions[slot] = cached_surface_revision[y];
        }
    }
}

static const uint8_t *compact_glyph(uint8_t ch)
{
    if ((uint8_t)(ch - ART_PANEL_FONT_FIRST) >= ART_PANEL_FONT_COUNT) ch = '?';
    return mine_panel_font[ch - ART_PANEL_FONT_FIRST];
}

void render_pack_text(const uint8_t *characters, uint8_t count, uint8_t *packed)
{
    while (count--) {
        const uint8_t *left = compact_glyph(*characters++);
        const uint8_t *right = compact_glyph(*characters++);
        uint8_t row;
        *packed++ = 0;
        for (row = 0; row < ART_PANEL_FONT_ROWS; ++row) {
            *packed++ = (uint8_t)(*left++ << 4) | *right++;
        }
        *packed++ = 0;
    }
}

static void upload_panel_pairs(uint8_t row, uint8_t first, uint8_t count)
{
    render_pack_text(&panel_text[row][first * 2u], count, packed_text);
    hal_panel_text_tiles(ART_PANEL_TEXT_FIRST + row * PANEL_TEXT_TILES + first,
                         count, packed_text);
}

/* Update consecutive changed pairs, leaving inter-column padding in ROM. */
static uint8_t update_panel_text(uint8_t row, const char *text)
{
    uint8_t i, first = 0, count = 0, map_changed = 0;
    uint8_t *cached = panel_text[row];
    for (i = 0; i < PANEL_TEXT_TILES; ++i, cached += 2) {
        uint8_t left = *text ? (uint8_t)*text++ : ' ';
        uint8_t right = *text ? (uint8_t)*text++ : ' ';
        uint8_t empty = left == ' ' && right == ' ';
        if (cached[0] != left || cached[1] != right) {
            if (empty != (cached[0] == ' ' && cached[1] == ' ')) map_changed = 1;
            cached[0] = left;
            cached[1] = right;
            if (!empty) {
                if (count == 0) first = i;
                ++count;
                continue;
            }
        }
        if (count) {
            upload_panel_pairs(row, first, count);
            count = 0;
        }
    }
    if (count) upload_panel_pairs(row, first, count);
    return map_changed;
}

static void panel_line_tiles(uint8_t line)
{
    const uint8_t *text = panel_text[line];
    uint8_t i, tile = ART_PANEL_TEXT_FIRST + line * PANEL_TEXT_TILES;
    for (i = 0; i < PANEL_TEXT_TILES; ++i, text += 2, ++tile) {
        row_tiles[i + 2u] = text[0] == ' ' && text[1] == ' ' ? ART_PANEL_EMPTY : tile;
    }
}

static uint8_t prepare_panel_text(uint8_t first, uint8_t count, uint8_t menu_rows)
{
    uint8_t line, changed = 0;
    for (line = first; line < first + count; ++line) {
        uint8_t bit = 1u << (line + 1u);
        if (prepared_lines & bit) continue;
        uint8_t style = line < menu_rows ? ui_menu_style(line) : 0;
        if (update_panel_text(line, line < menu_rows ? ui_menu_line(line) : "") ||
            style != panel_styles[line]) {
            changed |= bit;
        }
        panel_styles[line] = style;
        prepared_lines |= bit;
    }
    return changed;
}

static void frame_edge(uint8_t width, uint8_t bottom)
{
    uint8_t attr = PANEL_ATTR | ART_P_PANEL | (bottom ? FLIP_Y : 0);
    memset(row_tiles, ART_PANEL_HORIZONTAL, width);
    memset(row_attrs, attr, width);
    row_tiles[0] = row_tiles[width - 1u] = ART_PANEL_CORNER;
    row_attrs[width - 1u] |= FLIP_X;
}

static void frame_sides(uint8_t width, uint8_t style)
{
    uint8_t end = width - 1u;
    row_tiles[0] = ART_PANEL_VERTICAL;
    row_attrs[0] = PANEL_ATTR | ART_P_PANEL;
    if (style & UI_ROW_SCROLL) {
        row_tiles[end] = (style & UI_ROW_THUMB) ? ART_PANEL_HANDLE : ART_PANEL_RAIL;
        row_attrs[end] = PANEL_ATTR | ART_P_PANEL;
    } else {
        row_tiles[end] = ART_PANEL_VERTICAL;
        row_attrs[end] = PANEL_ATTR | ART_P_PANEL | FLIP_X;
    }
}

static uint8_t panel_palette(uint8_t style)
{
    if (style & (UI_ROW_TITLE | UI_ROW_FOCUS)) return ART_P_PANEL;
    if (style & UI_ROW_DENIED) return ART_P_COPPER;
    if (style & UI_ROW_GUIDE) return ART_P_IRON;
    return ART_P_HUD;
}

static void draw_panel(const PanelBounds *panel, uint8_t dirty_rows)
{
    uint8_t row, row_bit = 1, last = panel->height - 1u;
    uint8_t slot = ui.scroll + panel->y;
    for (row = 0; row < panel->height; ++row, ++slot, row_bit <<= 1) {
        uint8_t width = panel->width;
        if (!(dirty_rows & row_bit)) continue;
        if (!row || row == last) {
            frame_edge(width, row == last);
        } else if (panel_phase == MINE_PANEL_OPEN) {
            uint8_t line = row - 1u;
            uint8_t style = panel_styles[line];
            panel_line_tiles(line);
            row_tiles[1] = style & UI_ROW_FOCUS ? ART_PANEL_FOCUS : ART_PANEL_EMPTY;
            memset(row_attrs, PANEL_ATTR | panel_palette(style), width);
            frame_sides(width, style);
        } else {
            memset(row_tiles, ART_PANEL_EMPTY, width);
            memset(row_attrs, PANEL_ATTR | ART_P_HUD, width);
            frame_sides(width, 0);
        }
        hal_panel_row(panel->x, slot & (RING_ROWS - 1u), width, row_tiles, row_attrs);
    }
}

static void restore_panel_rows(const PanelBounds *previous)
{
    uint8_t i, y = panel_scroll + previous->y;
    uint8_t x = previous->x;
    for (i = 0; i < previous->height; ++i, ++y) {
        uint8_t slot = y & (RING_ROWS - 1u);
        if (panel_scroll != ui.scroll) {
            bg_world_rows[slot] = 0xffu;
        } else {
            const uint8_t *tiles = row_tiles, *attrs = row_attrs;
            if (y < UI_VIEW_ROWS && cached_surface_valid[y] &&
                cached_surface_revision[y] == bg_revisions[slot]) {
                tiles = cached_surface[y].tiles;
                attrs = cached_surface[y].attrs;
            } else {
                fill_world_row(y, row_tiles, row_attrs);
            }
            hal_panel_row(x, slot, previous->width, &tiles[x], &attrs[x]);
        }
    }
}

static void step_panel(uint8_t menu_rows)
{
    uint8_t event;
    if (!menu_rows) {
        if (panel_phase == MINE_PANEL_HIDDEN) return;
        event = MINE_PANEL_CLOSE;
    } else if (panel_phase == MINE_PANEL_HIDDEN) {
        event = MINE_PANEL_BEGIN;
    } else if (panel_phase == MINE_PANEL_OPEN) {
        return;
    } else if (panel_hold) {
        --panel_hold;
        return;
    } else {
        event = MINE_PANEL_ADVANCE;
    }
    panel_phase = mine_fsm_next(MINE_FSM_PANEL, panel_phase, event);
    panel_hold = 1;
}

static void sprite(uint8_t x, uint8_t y, uint8_t tile, uint8_t attr)
{
    uint8_t row = y - ui.scroll;
    const PanelBounds *panel = &mine_panel_bounds[panel_phase];
    /* A CGB BG pixel of color zero does not mask sprites even with priority. */
    if (row >= UI_VIEW_ROWS || sprite_lines[row] == SPRITES_PER_LINE ||
        ((uint8_t)(x - panel->x) < panel->width &&
         (uint8_t)(row - panel->y) < panel->height)) {
        return;
    }
    ++sprite_lines[row];
    hal_sprite(sprite_count++, (x + 1u) * TILE_PIXELS, (row + 2u) * TILE_PIXELS, tile, attr);
}

static uint8_t threat_sprites(const SimState *sim, uint8_t animation)
{
    uint8_t i, count = 0;
    for (i = 0; i < SIM_ENEMY_CAPACITY; ++i) {
        const SimEnemy *enemy = &sim->enemies[i];
        if (enemy->kind != SIM_THREAT_NONE) {
            uint8_t left = enemy->x > SHAFT_X;
            uint8_t tile, attr;
            if (enemy->kind == SIM_THREAT_VINE) {
                tile = ART_S_VINE0 + animation;
                attr = ART_O_MINT | (left ? FLIP_X : 0);
            } else if (enemy->kind == SIM_THREAT_OOZE) {
                tile = ART_S_OOZE0 + animation;
                attr = ART_O_ICE | (left ? FLIP_X : 0);
            } else {
                tile = (left ? ART_S_ENEMY_L0 : ART_S_ENEMY_R0) + animation;
                attr = ART_O_CORAL;
            }
            if (enemy->phase == MINE_THREAT_DESTROYED) {
                tile = ART_S_ENEMY_HIT;
                attr = ART_O_CORAL;
            }
            sprite(enemy->x, enemy->y, tile, attr);
            ++count;
        }
    }
    return count;
}

static void freight_sprites(const SimState *sim)
{
    const SimLift *lift = &sim->lift;
    uint8_t i, tile, palette;

    tile = ART_S_LIFT_L;
    if (world_building(SHAFT_X, WORLD_SURFACE_Y) == B_ARMOURED_LIFT) {
        tile = ART_S_LIFT_ARMOURED;
    }
    if (lift->load) {
        tile = ART_S_LIFT_CARGO;
    }
    if (lift->y <= world_shaft_bottom()) {
        sprite(SHAFT_X, lift->y, tile, lift->hp ? ART_O_BRASS : ART_O_CORAL);
    }

    for (i = 0; i < SIM_CART_COUNT; ++i) {
        const SimCart *cart = &sim->carts[i];
        uint8_t terrain;
        if (!world_level_chosen(i) || cart->y != world_level_y(i)) continue;
        terrain = world_terrain(cart->x, cart->y);
        if (terrain != TERRAIN_AIR && terrain != TERRAIN_SHAFT) continue;
        tile = ART_S_CART;
        if (cart->load) {
            tile = cart->tier > 1u ? ART_S_CART_LOAD_HIGH : ART_S_CART_LOAD_LOW;
        }
        palette = cart->tier > 1u ? ART_O_ICE : ART_O_BRASS;
        sprite(cart->x, cart->y, tile, palette);
    }

    if (sim->crane_load) {
        sprite(CRANE_HOOK_X, WORLD_SURFACE_Y, ART_S_CRANE_LOAD, ART_O_BRASS);
    }
    if (sim->truck_away == MINE_TRUCK_DOCKED) {
        sprite(WORLD_TRUCK_X, WORLD_SURFACE_Y, ART_S_TRUCK, ART_O_BRASS);
    }
}

static void machine_sprites(const SimState *sim, uint8_t animation)
{
    uint8_t i, tile, palette;
    for (i = 0; i < sim->machine_count; ++i) {
        const SimMachine *machine = &sim->machines[i];
        uint8_t left = machine->x > SHAFT_X;

        switch (machine->kind) {
            case B_DRILL:
            case B_HEAVY_DRILL:
                tile = left ? ART_S_DRILL_L0 : ART_S_DRILL_R0;
                palette = machine->kind == B_HEAVY_DRILL ? ART_O_ICE : ART_O_BONE;
                if (machine->phase == MINE_DRILL_RUNNING) {
                    tile += animation;
                }
                break;
            case B_TURRET:
            case B_ARC:
                tile = left ? ART_S_TURRET_L : ART_S_TURRET_R;
                palette = machine->kind == B_ARC ? ART_O_ICE : ART_O_COPPER;
                if (machine->timer && machine->powered) {
                    tile = left ? ART_S_TURRET_FIRE_L : ART_S_TURRET_FIRE_R;
                } else if (machine->kind == B_ARC) {
                    tile = left ? ART_S_ARC_L : ART_S_ARC_R;
                }
                break;
            case B_CRANE:
                tile = left ? ART_S_WORKER_L0 : ART_S_WORKER_R0;
                palette = ART_O_BONE;
                if (machine->powered && sim->crane_load) {
                    tile += animation;
                }
                break;
            default: continue;
        }
        sprite(machine->x, machine->y, tile, machine->hp ? palette : ART_O_CORAL);
    }
}

static uint8_t draw_sprites(const SimState *sim)
{
    uint8_t threats, i, animation = sim->tick & 1u;
    sprite_count = 0;
    memset(sprite_lines, 0, sizeof sprite_lines);

    sprite(ui.x, ui.y, ART_S_CURSOR, ART_O_ICE);
    threats = threat_sprites(sim, animation);
    freight_sprites(sim);
    machine_sprites(sim, animation);
    if (sim->power && animation) {
        sprite(WORLD_START_BOILER_X, 1, ART_S_SMOKE, ART_O_BONE);
    }

    for (i = sprite_count; i < previous_sprites; ++i) {
        hal_sprite(i, 0, 0, 0, 0);
    }
    previous_sprites = sprite_count;
    return threats;
}

void render_init(void)
{
    uint8_t i;
    hal_load_bg(ART_BG_COUNT, mine_bg_tiles);
    hal_panel_tiles(0, ART_PANEL_FRAME_COUNT, mine_panel_tiles);
    hal_load_obj(ART_OBJ_COUNT, mine_obj_tiles);
    hal_bg_palettes(ART_BG_PALETTE_COUNT, mine_bg_palettes);
    hal_obj_palettes(ART_OBJ_PALETTE_COUNT, mine_obj_palettes);
    memset(bg_world_rows, 0xff, sizeof bg_world_rows);
    memset(cached_surface_valid, 0, sizeof cached_surface_valid);
    memset(panel_text, ' ', sizeof panel_text);
    memset(panel_styles, 0, sizeof panel_styles);
    panel_phase = mine_fsm_initial(MINE_FSM_PANEL);
    panel_hold = panel_scroll = prepared_lines = 0;
    hud_init();
    session = ui.session;
    previous_sprites = 0;
    for (i = 0; i < SPRITES; ++i) {
        hal_sprite(i, 0, 0, 0, 0);
    }
}

uint8_t render_animating(void)
{
    return panel_phase != MINE_PANEL_HIDDEN && panel_phase != MINE_PANEL_OPEN;
}

static void preload_reveal_line(uint8_t previous, uint8_t menu_rows)
{
    uint8_t line = (panel_phase - MINE_PANEL_SEED) * 2u;
    if (panel_phase == previous) ++line;
    prepare_panel_text(line, 1u, menu_rows);
}

static void render_update(uint8_t redraw)
{
    const SimState *sim = sim_state();
    uint8_t menu_rows = ui_menu_rows(), dirty_rows = 0;
    uint8_t previous = panel_phase, camera_changed = panel_scroll != ui.scroll;
    const PanelBounds *panel;
    step_panel(menu_rows);
    if (!redraw && panel_phase == previous) {
        preload_reveal_line(previous, menu_rows);
        return;
    }
    panel = &mine_panel_bounds[panel_phase];
    const PanelBounds *prior_panel = &mine_panel_bounds[camera_changed ? MINE_PANEL_HIDDEN : previous];
    if (camera_changed) restore_panel_rows(&mine_panel_bounds[previous]);
    if (session != ui.session) {
        session = ui.session;
        reset_seed_rows();
    }
    if (redraw) {
        prepared_lines = 0;
        draw_world(prior_panel);
    }
    if (!menu_rows && !camera_changed) restore_panel_rows(prior_panel);
    if (panel_phase != previous || camera_changed) dirty_rows = 0xff;
    if (panel_phase == MINE_PANEL_OPEN) {
        dirty_rows |= prepare_panel_text(0, UI_MENU_MAX_ROWS, menu_rows);
    }
    draw_panel(panel, dirty_rows);
    uint8_t threats = draw_sprites(sim);
    if (redraw) hud_draw(sim, ui.y, threats);
    panel_scroll = ui.scroll;
    hal_view(ui.scroll, UI_VIEW_ROWS * TILE_PIXELS, panel_phase);
    if (render_animating()) preload_reveal_line(previous, menu_rows);
}

void render_frame(void)
{
    render_update(1);
}

void render_animate(void)
{
    render_update(0);
}
