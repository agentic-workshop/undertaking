#include "render.h"

#include <stdint.h>
#include <string.h>

#include "art_assets.h"
#include "hal.h"
#include "sim.h"
#include "ui.h"

enum {
    TILE_PIXELS = 8,
    RING_ROWS = 32,
    WINDOW_ROWS = UI_VIEW_ROWS + 2,
    CRANE_HOOK_X = 15,
    SPRITES = 40,
    SPRITES_PER_LINE = 10
};

typedef struct {
    uint8_t tiles[WORLD_W];
    uint8_t attrs[WORLD_W];
} TerrainRow;

static uint8_t bg_world_rows[RING_ROWS];
static uint8_t bg_revisions[RING_ROWS];
static TerrainRow cached_surface[UI_VIEW_ROWS];
static uint8_t cached_surface_valid[UI_VIEW_ROWS];
static uint8_t cached_surface_revision[UI_VIEW_ROWS];
static uint8_t window_cache[WINDOW_ROWS][WORLD_W];
static uint8_t glyph_tiles[128];
static uint8_t row_tiles[WORLD_W], row_attrs[WORLD_W];
static uint8_t sprite_lines[UI_VIEW_ROWS];
static uint8_t visible_rows, sprite_count, previous_sprites, session;

static const uint8_t menu_attrs[WORLD_W] = {
    ART_P_HUD, ART_P_HUD, ART_P_HUD, ART_P_HUD, ART_P_HUD,
    ART_P_HUD, ART_P_HUD, ART_P_HUD, ART_P_HUD, ART_P_HUD,
    ART_P_HUD, ART_P_HUD, ART_P_HUD, ART_P_HUD, ART_P_HUD,
    ART_P_HUD, ART_P_HUD, ART_P_HUD, ART_P_HUD, ART_P_HUD
};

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

static uint8_t gallery_tile(uint8_t x, uint8_t y, uint8_t pattern)
{
    uint8_t within_level = y % WORLD_LEVEL_STRIDE;
    if (within_level == WORLD_FIRST_LEVEL_Y - 1u) {
        if (x == 4u || x == 8u || x == 12u || x == 16u) {
            return ART_GALLERY_LAMP;
        }
        return ART_GALLERY_BEAM;
    }
    if (within_level == WORLD_FIRST_LEVEL_Y) {
        if (x == WORLD_GALLERY_LEFT || x == WORLD_GALLERY_RIGHT) {
            return ART_AIR_STRUT;
        }
        if (x == 6u || x == 14u) {
            return ART_AIR_STRUT_CROSS;
        }
    }
    if (y >= 36u && pattern < 4u) {
        return ART_MYCELIUM_A + (pattern & 1u);
    }
    return pattern < 2u ? ART_AIR_DUST : ART_AIR;
}

static uint8_t tile_at(uint8_t x, uint8_t y, uint8_t building, uint8_t *attr)
{
    uint8_t pattern = ((x * 13u + y * 5u) ^ (x >> 1u) ^ (y >> 1u)) & 15u;
    uint8_t terrain, tile;

    *attr = ART_BG_PALETTE_COUNT;
    switch (building) {
        case B_DRILL:
        case B_HEAVY_DRILL: return ART_BUILD_DRILL;
        case B_RAIL: return ART_RAIL_A + (pattern & 1u);
        case B_FAST_CART: return ART_RAIL_SWITCH;
        case B_BOILER: return ART_BOILER_L;
        case B_CRANE: return ART_CRANE_POST;
        case B_TURRET:
        case B_ARC: return ART_TURRET_PAD;
        case B_ARC_CAPACITOR: return ART_BUILD_CAPACITOR;
        case B_ARMOURED_LIFT:
            *attr = ART_P_IRON;
            return ART_SHAFT_HEAD;
        default: break;
    }

    terrain = world_terrain(x, y);
    if (y < WORLD_SURFACE_Y || terrain == TERRAIN_AIR) {
        return y <= WORLD_SURFACE_Y ? sky_tile(x, y, pattern) : gallery_tile(x, y, pattern);
    }
    switch (terrain) {
        case TERRAIN_SHAFT:
            if (y == WORLD_SURFACE_Y) {
                return ART_SHAFT_HEAD;
            }
            if (y == WORLD_H - 1u) {
                return ART_SHAFT_BASE;
            }
            return ART_SHAFT_A + (y & 1u);
        case TERRAIN_SURFACE:
            return ART_SURFACE_FLOOR;
        case TERRAIN_ORE1:
            return ART_ORE_LOW_A + (pattern & 1u);
        case TERRAIN_ORE2:
            return ART_ORE_HIGH_A + (pattern & 1u);
        case TERRAIN_ORE3:
            *attr = ART_P_VIOLET;
            return ART_ORE_HIGH_A + (pattern & 1u);
        default:
            *attr = stratum_palette(y);
            if (y == WORLD_H - 1u) {
                return ART_ROCK_BEDROCK;
            }
            if (y >= 60u && (x < 7u || x >= 14u) && pattern < 6u) {
                *attr = ART_BG_PALETTE_COUNT;
                return ART_DEEP_HEAT;
            }
            tile = ART_ROCK_A + (pattern & 3u);
            if (world_terrain(x, y - 1u) == TERRAIN_AIR) {
                tile = ART_ROCK_CAP_A + (pattern & 1u);
            }
            return tile;
    }
}

static uint8_t building_row(uint8_t y)
{
    return y == WORLD_SURFACE_Y || y % WORLD_LEVEL_STRIDE == WORLD_FIRST_LEVEL_Y;
}

static void fill_world_row(uint8_t y, uint8_t is_site, uint8_t *tiles, uint8_t *attrs)
{
    uint8_t x, attr, tile, building;
    for (x = 0; x < WORLD_W; ++x) {
        building = is_site ? world_building(x, y) : B_NONE;
        tile = tile_at(x, y, building, &attr);
        tiles[x] = tile;
        attrs[x] = attr == ART_BG_PALETTE_COUNT ? mine_bg_default_palettes[tile] : attr;
    }
}

static void draw_world(void)
{
    uint8_t revision = world_render_revision();
    uint8_t y, slot, is_site, mutable;
    for (y = ui.scroll; y < ui.scroll + UI_VIEW_ROWS; ++y) {
        slot = y & (RING_ROWS - 1u);
        is_site = building_row(y);
        mutable = is_site || y % WORLD_LEVEL_STRIDE == WORLD_FIRST_LEVEL_Y + 1u;
        if (bg_world_rows[slot] == y && (bg_revisions[slot] == revision || !mutable)) {
            continue;
        }
        if (y < UI_VIEW_ROWS) {
            TerrainRow *row = &cached_surface[y];
            if (!cached_surface_valid[y] || (mutable && cached_surface_revision[y] != revision)) {
                fill_world_row(y, is_site, row->tiles, row->attrs);
                cached_surface_valid[y] = 1;
                cached_surface_revision[y] = revision;
            }
            hal_bg_row(0, slot, WORLD_W, row->tiles, row->attrs);
        } else {
            fill_world_row(y, is_site, row_tiles, row_attrs);
            hal_bg_row(0, slot, WORLD_W, row_tiles, row_attrs);
        }
        bg_world_rows[slot] = y;
        bg_revisions[slot] = revision;
    }
}

static void reset_seed_rows(void)
{
    uint8_t slot;

    /* The skyline, shaft entrance and ceiling above the first worksite are
     * independent of the seed. The buildable surface row still changes. */
    for (slot = 0; slot < RING_ROWS; ++slot) {
        if (bg_world_rows[slot] >= WORLD_FIRST_LEVEL_Y || bg_world_rows[slot] == WORLD_SURFACE_Y) {
            bg_world_rows[slot] = 0xff;
        }
    }
    cached_surface_valid[WORLD_SURFACE_Y] = 0;
    memset(&cached_surface_valid[WORLD_FIRST_LEVEL_Y], 0, UI_VIEW_ROWS - WORLD_FIRST_LEVEL_Y);
}

static void window_row(uint8_t row, const uint8_t *attrs)
{
    if (memcmp(window_cache[row], row_tiles, WORLD_W) != 0) {
        hal_window_row(0, row, WORLD_W, row_tiles, attrs);
        memcpy(window_cache[row], row_tiles, WORLD_W);
    }
}

static void draw_menu(uint8_t rows)
{
    uint8_t row, x;
    const char *line;
    for (row = 0; row < rows; ++row) {
        line = ui_menu_line(row);
        for (x = 0; x < WORLD_W && line[x]; ++x) {
            row_tiles[x] = glyph_tiles[(uint8_t)line[x] & 127u];
        }
        memset(&row_tiles[x], ART_HUD_FILL, WORLD_W - x);
        window_row(row, menu_attrs);
    }
}

static void hud_row(uint8_t row)
{
    memset(row_attrs, ART_P_HUD, WORLD_W);
    row_attrs[WORLD_W - 1u] = mine_bg_default_palettes[row_tiles[WORLD_W - 1u]];
    window_row(row, row_attrs);
}

static void decimal(uint8_t x, uint8_t width, uint16_t value, uint16_t maximum)
{
    static const uint16_t places[] = {1u, 10u, 100u, 1000u, 10000u};
    if (value > maximum) {
        value = maximum;
    }
    while (width) {
        const uint16_t place = places[--width];
        uint8_t tile = ART_GLYPH_FIRST + 1u;
        while (value >= place) {
            value -= place;
            ++tile;
        }
        row_tiles[x++] = tile;
    }
}

static void draw_hud(const SimState *sim, uint8_t menu_rows, uint8_t threats)
{
    memset(row_tiles, ART_HUD_FILL, WORLD_W);
    row_tiles[0] = ART_ICON_CASH;
    decimal(1, 5, sim->cash, UINT16_MAX);
    row_tiles[6] = ART_HUD_DIVIDER;
    row_tiles[7] = ART_ICON_ORE;
    decimal(8, 3, sim->extracted, 999);
    row_tiles[11] = ART_HUD_DIVIDER;
    row_tiles[12] = ART_ICON_CREW;
    decimal(13, 2, sim->crew, 99);
    row_tiles[15] = ART_HUD_DIVIDER;
    row_tiles[16] = ART_ICON_THREAT;
    decimal(17, 1, threats, 9);
    row_tiles[19] = threats ? ART_HUD_ALERT : ART_HUD_EDGE;
    hud_row(menu_rows);

    memset(row_tiles, ART_HUD_FILL, WORLD_W);
    row_tiles[0] = ART_ICON_POWER;
    decimal(1, 2, sim->power, 99);
    row_tiles[3] = glyph_tiles['/'];
    decimal(4, 2, sim->demand, 99);
    row_tiles[6] = ART_HUD_DIVIDER;
    row_tiles[7] = ART_ICON_CLOCK;
    decimal(8, 2, sim->fuel, 99);
    row_tiles[10] = ART_HUD_DIVIDER;
    row_tiles[11] = ART_ICON_ARROW;
    decimal(12, 2, ui.y, 99);
    row_tiles[14] = ART_HUD_DIVIDER;
    row_tiles[15] = ART_ICON_WORK;
    decimal(16, 2, sim->truck_load, 99);
    row_tiles[19] = sim->debt ? ART_HUD_ALERT : ART_HUD_FILL;
    hud_row(menu_rows + 1u);
}

static void sprite(uint8_t x, uint8_t y, uint8_t tile, uint8_t attr)
{
    uint8_t row = y - ui.scroll;
    if (row >= visible_rows || sprite_lines[row] == SPRITES_PER_LINE) {
        return;
    }
    ++sprite_lines[row];
    hal_sprite(sprite_count++, (x + 1u) * TILE_PIXELS, (row + 2u) * TILE_PIXELS, tile, attr);
}

static uint8_t threat_sprites(const SimState *sim, uint8_t animation)
{
    enum { FLIP_X = 0x20 };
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
    sprite(SHAFT_X, lift->y, tile, lift->hp ? ART_O_BRASS : ART_O_CORAL);

    for (i = 0; i < SIM_CART_COUNT; ++i) {
        const SimCart *cart = &sim->carts[i];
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
    hal_load_obj(ART_OBJ_COUNT, mine_obj_tiles);
    hal_bg_palettes(ART_BG_PALETTE_COUNT, mine_bg_palettes);
    hal_obj_palettes(ART_OBJ_PALETTE_COUNT, mine_obj_palettes);
    memset(bg_world_rows, 0xff, sizeof bg_world_rows);
    memset(cached_surface_valid, 0, sizeof cached_surface_valid);
    memset(window_cache, 0xff, sizeof window_cache);
    memset(glyph_tiles, ART_GLYPH_FIRST + 42u, sizeof glyph_tiles); /* '?' */
    for (i = 0; mine_glyphs[i]; ++i) {
        glyph_tiles[(uint8_t)mine_glyphs[i]] = ART_GLYPH_FIRST + i;
    }
    glyph_tiles[' '] = ART_HUD_FILL;
    session = ui.session;
    previous_sprites = 0;
    for (i = 0; i < SPRITES; ++i) {
        hal_sprite(i, 0, 0, 0, 0);
    }
}

void render_frame(void)
{
    const SimState *sim = sim_state();
    uint8_t menu_rows = ui_menu_rows();
    uint8_t active_session = ui.session;

    if (session != active_session) {
        session = active_session;
        reset_seed_rows();
    }
    visible_rows = UI_VIEW_ROWS - menu_rows;
    draw_world();
    draw_menu(menu_rows);
    draw_hud(sim, menu_rows, draw_sprites(sim));
    hal_view((ui.scroll & (RING_ROWS - 1u)) * TILE_PIXELS, visible_rows * TILE_PIXELS);
}
