#include "render.h"

#include <stdint.h>
#include <string.h>

#include "art_assets.h"
#include "book.h"
#ifdef MINE_CAMPAIGN
#include "codex/reader/reader.h"
#endif
#include "game.h"
#include "hal.h"
#include "hud.h"
#include "minerals.h"
#include "sim.h"
#include "settlement.h"
#include "title.h"
#include "ui.h"
#include "wildlife.h"
#include "world_internal.h"
#include "zoom_assets.h"
#include "zoom_controls.h"
#include "zoom_render.h"
#include "zoom_projection.h"
#ifdef MINE_HOUSE
#include "house.h"
#endif
#ifdef MINE_HOURS
#include "hours/fuel.h"
#include "hours/giants.h"
#include "hours/machinery.h"
#include "hours/stone.h"
#include "menu/panel.h"
#include "menu/speech.h"
#include "menu/voices.h"
#ifndef MINE_HOST
#include <gb/gb.h>
#endif
#endif

enum {
    TILE_PIXELS = 8,
    RING_ROWS = 32,
    PANEL_TEXT_TILES = 15,
    PANEL_TEXT_LENGTH = PANEL_TEXT_TILES * 2,
    FLIP_X = 0x20,
    FLIP_Y = 0x40,
    BEHIND_TERRAIN = 0x80,
    BG_BANK_1 = 0x08,
    PANEL_ATTR = 0x88,
    CRANE_HOOK_X = 15,
    SPRITES = 40,
    BAT_SLOT = SPRITES - 3,
    BIRD_SLOT = SPRITES - 2,
    DISC_SLOT = SPRITES - 1,
    SPRITES_PER_LINE = 10,
    DEFENCE_EFFECT_SPRITES = 6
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
/* Overview and detail terrain are rebuilt when the field switches scale. */
static union {
    TerrainRow overview[UI_VIEW_ROWS];
    struct {
        ZoomMapRoles roles[ZOOM_MAP_ROLE_ROWS];
        uint8_t object_tags[40u];
    } detail;
} surface_cache;
#ifdef MINE_CAMPAIGN
/* The field is rebuilt after a House visit. Lend its unused fixed bank
 * drawing buffer to the temporary checkpoint copier during that visit. */
typedef char TransferFits[sizeof(surface_cache)>=256u ? 1 : -1];
uint8_t *campaign_buffer(void) MINE_BANKED
{
    return (uint8_t *)&surface_cache;
}
#endif
static uint8_t cached_surface_valid[UI_VIEW_ROWS];
static uint8_t cached_surface_revision[UI_VIEW_ROWS];
static uint8_t starting_surface_revision[UI_VIEW_ROWS];
static uint8_t panel_text[UI_MENU_MAX_ROWS][PANEL_TEXT_LENGTH];
static uint8_t panel_styles[UI_MENU_MAX_ROWS];
static uint8_t packed_text[PANEL_TEXT_TILES * TILE_PIXELS];
static uint8_t row_tiles[WORLD_W], row_attrs[WORLD_W];
static uint8_t sprite_lines[UI_VIEW_ROWS];
static uint8_t panel_phase, panel_scroll;
static uint8_t prepared_lines;
static uint8_t foxfire_phase;
static uint8_t sprite_count, previous_sprites, session;
static uint8_t ambient_subframe;
static uint16_t art_seed;
enum { SCREEN_MINE, SCREEN_TITLE, SCREEN_BOOK, SCREEN_UNSET };
static uint8_t screen;

enum {
    CABLE_HEAD = ART_CABLE_HEAD, CABLE_EVEN = ART_CABLE_EVEN, CABLE_ODD = ART_CABLE_ODD,
    FIELD_OVERVIEW = 1u, FIELD_DETAIL = 3u, FIELD_TRANSITION = 0u
};
static uint8_t field_scale = FIELD_OVERVIEW, zoom_failure;
static uint8_t zoom_origin_x, zoom_origin_y;
static uint8_t zoom_site_x, zoom_site_y, zoom_scene_session, zoom_scene_revision, zoom_threats;
static uint8_t zoom_scene_debt;
static uint16_t zoom_scene_tick, zoom_scene_cash, zoom_scene_spent;
static uint8_t cable_end;
static uint8_t stratum_palette(uint8_t y)
{
    static const uint8_t palette[] = { ART_P_SHALE, ART_P_SLATE, ART_P_IRON, ART_P_VIOLET };
    return palette[y / WORLD_LEVEL_STRIDE];
}

static uint8_t building_tile(uint8_t building, uint8_t rail)
{
    uint8_t fast = rail == WORLD_PAD_FAST ? ART_FAST_TRACK_DRILL - ART_TRACK_DRILL : 0u;
    switch (building) {
        case B_DRILL:
        case B_HEAVY_DRILL: return rail ? ART_TRACK_DRILL + fast : ART_BUILD_DRILL;
        case B_RAIL: return ART_RAIL_LIT;
        case B_FAST_CART: return ART_RAIL_SWITCH;
        case B_BOILER: return rail ? ART_TRACK_BOILER + fast : ART_BOILER_L;
        case B_CRANE: return ART_CRANE_POST;
        case B_TURRET:
        case B_ARC: return rail ? ART_TRACK_TURRET + fast : ART_TURRET_PAD;
        case B_ARC_CAPACITOR: return rail ? ART_TRACK_ARC_CAP + fast : ART_BUILD_CAPACITOR;
        case B_ARMOURED_LIFT: return ART_SHAFT_HEAD;
        default: return ART_AIR;
    }
}

static void yard_row(uint8_t y, uint8_t *tiles, uint8_t *attrs)
{
    uint8_t x;
    settlement_row(y, tiles, attrs);
    if (y != WORLD_SURFACE_Y) return;
    for (x = 0; x < WORLD_W; ++x) {
        uint8_t machine = world_building(x, y);
        if (x == SHAFT_X) {
            tiles[x] = cable_end > y ? CABLE_HEAD : ART_SHAFT_HEAD;
            attrs[x] = (cable_end > y ? BG_BANK_1 : 0u) |
                       (machine == B_ARMOURED_LIFT ? ART_P_IRON : ART_P_BRASS);
        } else if (machine != B_NONE && !(machine == B_CRANE && x == WORLD_START_CRANE_X)) {
            tiles[x] = building_tile(machine, 0u);
            attrs[x] = mine_bg_default_palettes[tiles[x]];
        }
    }
}

static void fill_world_row(uint8_t y, uint8_t *tiles, uint8_t *attrs)
{
    uint8_t above_y = y ? y - 1u : 0u;
    const uint8_t *terrain = world_terrain_cells[y];
    const uint8_t *above = world_terrain_cells[above_y];
    uint8_t bottom = world_shaft_bottom();
    uint8_t stratum = stratum_palette(y);
    uint8_t left_face = SHAFT_X, right_face = SHAFT_X;
    uint8_t shaft_frontier = y == bottom + 1u && bottom < WORLD_LAST_LEVEL_Y;
    uint8_t bedrock = y == WORLD_H - 1u;
    uint8_t phase = y * 5u, depth_pattern = y >> 1u;
    uint8_t seed_low = (uint8_t)art_seed, seed_high = art_seed >> 8u;
    uint8_t layer = y / WORLD_LEVEL_STRIDE;
    uint8_t course = seed_low + seed_high + layer;
    uint8_t bedding = ((y + course) & 7u) == 0u;
    uint8_t x;
    if (y <= WORLD_SURFACE_Y) {
        yard_row(y, tiles, attrs);
        return;
    }
    phase += seed_low ^ seed_high;
    if (y >= WORLD_FIRST_LEVEL_Y && y <= bottom) {
        left_face = SHAFT_X - 1u;
        right_face = SHAFT_X + 1u;
        while (left_face > WORLD_GALLERY_LEFT &&
               (terrain[left_face] & WORLD_CELL_TAG) == WORLD_CELL_FLOOR) --left_face;
        while (right_face < WORLD_GALLERY_RIGHT &&
               (terrain[right_face] & WORLD_CELL_TAG) == WORLD_CELL_FLOOR) ++right_face;
        if (!world_tunnel_frontier(left_face, y)) left_face = SHAFT_X;
        if (!world_tunnel_frontier(right_face, y)) right_face = SHAFT_X;
    }
#ifdef MINE_HOURS
    /* Keep four running addresses. Rebuilding all four offsets per tile
     * costs another LCD frame when the overview scrolls under the dial. */
    uint8_t *ink = tiles;
    uint8_t *palette = attrs;
    for (x = 0; x < WORLD_W; ++x, phase += 13u, ++terrain, ++above, ++ink, ++palette) {
        uint8_t pattern = (phase ^ (phase >> 3u) ^ (x >> 1u) ^ depth_pattern) & 15u;
        uint8_t tile, attr = ART_BG_PALETTE_COUNT;
        uint8_t cell = *terrain;
        bool gallery = (cell & WORLD_CELL_TAG) == WORLD_CELL_FLOOR;
        uint8_t top = *above;
#else
    for (x = 0; x < WORLD_W; ++x, phase += 13u) {
        uint8_t pattern = (phase ^ (phase >> 3u) ^ (x >> 1u) ^ depth_pattern) & 15u;
        uint8_t tile, attr = ART_BG_PALETTE_COUNT;
        uint8_t cell = terrain[x];
        bool gallery = (cell & WORLD_CELL_TAG) == WORLD_CELL_FLOOR;
        uint8_t top = above[x];
#endif
        bool open_above = (top & WORLD_CELL_TAG) == WORLD_CELL_FLOOR ||
                          top == WORLD_CELL_HEADROOM;
        uint8_t building;
        if (cell == 0u) {
            /* Solid cells cannot hold machinery. Most of each row follows this path. */
            attr = stratum;
            if (shaft_frontier && x == SHAFT_X) {
                tile = ART_SHAFT_FRONTIER;
                attr = ART_P_BRASS;
            } else if (x != SHAFT_X && (x == left_face || x == right_face)) {
                tile = ART_ROCK_SOFT;
                attr = ART_P_BRASS | (x < SHAFT_X ? FLIP_X : 0);
            } else if (bedrock) {
                tile = ART_ROCK_BEDROCK;
            } else if (open_above) {
                tile = ART_ROCK_CAP_A + (pattern & 1u);
            } else if (y == WORLD_SURFACE_Y + 2u) {
                tile = ART_SUBSOIL_A + (pattern & 1u);
            } else if (bedding) {
                tile = ART_BEDDING_A + ((x + course) & 3u);
            } else {
                tile = ART_ROCK_A + (pattern & 3u);
                if (layer && (pattern & 4u)) {
                    tile = ART_SLATE_FACE_A + (layer - 1u) * 2u + (pattern & 1u);
                }
                if (pattern & 8u) attr |= FLIP_X;
            }
#ifdef MINE_HOURS
            *ink = tile;
            *palette = attr;
#else
            tiles[x] = tile;
            attrs[x] = attr;
#endif
            continue;
        }
        building = gallery ? world_building(x, y) : B_NONE;
        if (building != B_NONE) {
            tile = building_tile(building, gallery ? cell & WORLD_PAD_TRACK : 0u);
        } else if (gallery) {
            tile = world_is_lit(x, y) ? ART_GALLERY_LIT : ART_GALLERY_FLOOR;
        } else if (cell == WORLD_CELL_HEADROOM) {
            if (world_has_lamp(x, y + 1u)) {
                tile = ART_GALLERY_LAMP;
            } else {
                tile = ART_GALLERY_BEAM;
                if (!world_is_lit(x, y + 1u)) attr = ART_P_SLATE;
            }
        } else if (cell == WORLD_CELL_SHAFT) {
            if (y < cable_end) {
                tile = CABLE_EVEN + (y & 1u);
                attr = BG_BANK_1 | ART_P_BRASS;
            }
            else if (y == bottom) tile = ART_SHAFT_BASE;
            else tile = ART_SHAFT_A + (y & 1u);
        } else if (cell == WORLD_CELL_SURFACE) {
            tile = ART_SOIL_A + (pattern & 1u);
        } else {
            Terrain kind = world_solid_terrain(x, y);
            if (kind == TERRAIN_ORE1) {
                tile = ART_ORE_LOW_A + (pattern & 1u);
                attr = ART_P_BRASS;
            } else if (kind == TERRAIN_ORE2) {
                tile = ART_ORE_HIGH_A + (pattern & 1u);
                attr = ART_P_COPPER;
            } else if (kind == TERRAIN_ORE_CLEAVABLE) {
                tile = ART_ORE_CLEAVABLE;
                attr = ART_P_COPPER;
            } else if (kind == TERRAIN_ORE_FOXFIRE) {
                tile = MINE_FOXFIRE_BG_TILE;
                attr = ART_P_VIOLET | BG_BANK_1;
            } else {
                tile = ART_ORE_RICH;
                attr = ART_P_VIOLET;
                if (pattern & 1u) attr |= FLIP_X;
            }
            if (!open_above) attr = (attr & (FLIP_X | BG_BANK_1)) | stratum;
        }
#ifdef MINE_HOURS
        *ink = tile;
        *palette = attr == ART_BG_PALETTE_COUNT ? mine_bg_default_palettes[tile] : attr;
#else
        tiles[x] = tile;
        attrs[x] = attr == ART_BG_PALETTE_COUNT ? mine_bg_default_palettes[tile] : attr;
#endif
    }
#ifdef MINE_HOURS
    hours_stone_row(y, tiles, attrs);
#endif
}

void render_zoom_roles(uint8_t y, uint8_t lift_y, uint8_t *tiles, uint8_t *attrs) MINE_BANKED
{
    if (y > WORLD_SURFACE_Y) {
        uint8_t overview_cable = cable_end;
        cable_end = lift_y;
        fill_world_row(y, tiles, attrs);
        cable_end = overview_cable;
        return;
    }

    memset(tiles, y < WORLD_SURFACE_Y ? ART_SURFACE_SKY : ART_SURFACE_FLOOR, WORLD_W);
    memset(attrs, ART_P_VIOLET, WORLD_W);
    if (y == WORLD_SURFACE_Y) {
        uint8_t x;
        for (x = 0u; x < WORLD_W; ++x) {
            uint8_t machine = world_building(x, y);
            if (x == SHAFT_X) {
                tiles[x] = lift_y > y ? CABLE_HEAD : ART_SHAFT_HEAD;
                attrs[x] = machine == B_ARMOURED_LIFT ? ART_P_IRON : ART_P_BRASS;
            } else if (machine != B_NONE && !(machine == B_CRANE && x == WORLD_START_CRANE_X)) {
                tiles[x] = building_tile(machine, 0u);
                attrs[x] = mine_bg_default_palettes[tiles[x]];
            }
        }
    }
}

static uint8_t draw_revision(uint8_t y)
{
    return (y < WORLD_FIRST_LEVEL_Y - 1u && y != WORLD_SURFACE_Y) ?
           0u : world_row_revision(y);
}

#ifdef MINE_HOURS
static void overview_plant(uint8_t y, const uint8_t **tiles, const uint8_t **attrs)
{
    if (*tiles != row_tiles) {
        memcpy(row_tiles, *tiles, WORLD_W);
        memcpy(row_attrs, *attrs, WORLD_W);
        *tiles = row_tiles;
        *attrs = row_attrs;
    }
    hours_machine_overview(y, row_tiles, row_attrs);
}
#endif

static void draw_world(const PanelBounds *panel)
{
    uint8_t y, slot, revision;
    uint8_t panel_top = ui.scroll + panel->y;
    uint8_t end = ui.scroll + UI_VIEW_ROWS;
#ifdef MINE_HOURS
    uint16_t plants = hours_machine_rows(ui.scroll);
#endif
    if (end > WORLD_H) end = WORLD_H;
    for (y = ui.scroll; y < end; ++y) {
        slot = y & (RING_ROWS - 1u);
        revision = draw_revision(y);
#ifdef MINE_HOURS
        uint8_t plant = plants & 1u;
        plants >>= 1u;
        if (!plant && bg_world_rows[slot] == y && bg_revisions[slot] == revision) {
#else
        if (bg_world_rows[slot] == y && bg_revisions[slot] == revision) {
#endif
            continue;
        }
        const uint8_t *tiles = row_tiles, *attrs = row_attrs;
        if (y < UI_VIEW_ROWS) {
            TerrainRow *row = &surface_cache.overview[y];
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
#ifdef MINE_HOURS
        if (plant) overview_plant(y, &tiles, &attrs);
#endif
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

static void reset_seed_rows(uint16_t seed)
{
    uint8_t slot, y;
    uint8_t same_seed = art_seed == seed;

    /* The skyline is fixed. Seeded material and excavated terrain start below it. */
    for (slot = 0; slot < RING_ROWS; ++slot) {
        if (bg_world_rows[slot] >= UI_VIEW_ROWS) bg_world_rows[slot] = 0xff;
    }
    for (y = WORLD_SURFACE_Y; y < UI_VIEW_ROWS; ++y) {
        uint8_t revision = draw_revision(y);
        if ((same_seed || y == WORLD_SURFACE_Y) && cached_surface_valid[y] &&
            cached_surface_revision[y] == starting_surface_revision[y]) {
            cached_surface_revision[y] = revision;
            if (bg_world_rows[y] == y) bg_revisions[y] = revision;
        } else {
            cached_surface_valid[y] = 0;
            if (bg_world_rows[y] == y) bg_world_rows[y] = 0xff;
        }
        starting_surface_revision[y] = revision;
    }
    art_seed = seed;
}

static const uint8_t *compact_glyph(uint8_t ch)
{
    if ((uint8_t)(ch - ART_PANEL_FONT_FIRST) >= ART_PANEL_FONT_COUNT) ch = '?';
    return mine_panel_font[ch - ART_PANEL_FONT_FIRST];
}

void render_book_icons(uint8_t first) MINE_BANKED
{
    static const uint8_t icons[] = {
        ART_ICON_CASH, ART_ICON_ORE, ART_ICON_CREW, ART_ICON_THREAT,
        ART_ICON_POWER, ART_ICON_CLOCK, ART_ICON_ARROW, ART_ICON_WORK
    };
    uint8_t i;

    for (i = 0; i < sizeof icons; ++i) {
        hal_extra_bg(first + i, 1, &mine_bg_tiles[(uint16_t)icons[i] * 16u]);
    }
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

static void upload_panel_pairs(uint8_t row, uint8_t first, uint8_t count
#ifdef MINE_HOURS
                               , uint8_t style
#endif
                               )
{
    render_pack_text(&panel_text[row][first * 2u], count, packed_text);
#ifdef MINE_HOURS
    if (style & UI_ROW_FOCUS) {
        field_panel_focus_text(ART_PANEL_TEXT_FIRST + row * PANEL_TEXT_TILES + first,
                               count, packed_text);
        return;
    }
#endif
    hal_panel_text_tiles(ART_PANEL_TEXT_FIRST + row * PANEL_TEXT_TILES + first,
                         count, packed_text);
}

/* Update consecutive changed pairs, leaving inter-column padding in ROM. */
static uint8_t update_panel_text(uint8_t row, const char *text
#ifdef MINE_HOURS
                                 , uint8_t style
#endif
                                 )
{
    uint8_t i, first = 0, count = 0, map_changed = 0;
    uint8_t *cached = panel_text[row];
#ifdef MINE_HOURS
    uint8_t focus_changed = (style ^ panel_styles[row]) & UI_ROW_FOCUS;
#endif
    for (i = 0; i < PANEL_TEXT_TILES; ++i, cached += 2) {
        uint8_t left = *text ? (uint8_t)*text++ : ' ';
        uint8_t right = *text ? (uint8_t)*text++ : ' ';
        uint8_t empty = left == ' ' && right == ' ';
        if (cached[0] != left || cached[1] != right
#ifdef MINE_HOURS
            || focus_changed
#endif
            ) {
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
            upload_panel_pairs(row, first, count
#ifdef MINE_HOURS
                               , style
#endif
                               );
            count = 0;
        }
    }
    if (count) upload_panel_pairs(row, first, count
#ifdef MINE_HOURS
                                 , style
#endif
                                 );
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
        if (update_panel_text(line, line < menu_rows ? ui_menu_line(line) : ""
#ifdef MINE_HOURS
                              , style
#endif
                              ) ||
            style != panel_styles[line]) {
            changed |= bit;
        }
        panel_styles[line] = style;
        prepared_lines |= bit;
    }
    return changed;
}

#ifndef MINE_HOURS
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
#endif

static void draw_panel(const PanelBounds *panel, uint8_t dirty_rows)
{
    uint8_t row, row_bit = 1, last = panel->height - 1u;
    uint8_t detail = field_scale == FIELD_DETAIL;
    uint8_t x = detail ? zoom_origin_x + panel->x : panel->x;
    uint8_t slot = (detail ? zoom_origin_y : ui.scroll) + panel->y;
    for (row = 0; row < panel->height; ++row, ++slot, row_bit <<= 1) {
        uint8_t width = panel->width;
        if (!(dirty_rows & row_bit)) continue;
#ifdef MINE_HOURS
        uint8_t style;
        if (!row) style = FIELD_PANEL_TOP;
        else if (row == last) style = FIELD_PANEL_BOTTOM;
        else if (panel_phase == MINE_PANEL_OPEN) {
            panel_line_tiles(row - 1u);
            style = panel_styles[row - 1u];
        } else {
            memset(row_tiles, ART_PANEL_EMPTY, width);
            style = 0;
        }
        field_panel_chrome(row_tiles, row_attrs, width, style);
#else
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
#endif
        hal_panel_row(x & (RING_ROWS - 1u), slot & (RING_ROWS - 1u), width, row_tiles, row_attrs);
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
                cached_surface_revision[y] == draw_revision(y)) {
                tiles = surface_cache.overview[y].tiles;
                attrs = surface_cache.overview[y].attrs;
            } else {
                fill_world_row(y, row_tiles, row_attrs);
            }
#ifdef MINE_HOURS
            overview_plant(y, &tiles, &attrs);
#endif
            hal_panel_row(x, slot, previous->width, &tiles[x], &attrs[x]);
        }
    }
}

static void acknowledge_restart(const PanelBounds *panel)
{
    uint8_t width = panel->width - 2u;
    uint8_t slot = (panel_scroll + panel->y + 1u) & (RING_ROWS - 1u);
    memset(row_tiles, ART_PANEL_EMPTY, width);
    memset(row_attrs, PANEL_ATTR, width);
    hal_bg_row(panel->x + 1u, slot, width, row_tiles, row_attrs);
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
    } else {
        event = MINE_PANEL_ADVANCE;
    }
    panel_phase = mine_fsm_next(MINE_FSM_PANEL, panel_phase, event);
}

static void sprite_at(uint8_t x, uint8_t y, uint8_t tile, uint8_t attr)
{
    /* Inputs use quarter cells, so the shot moves in two-pixel increments. */
    uint8_t relative_y = y - ui.scroll * 4u;
    uint8_t top, bottom;
    const PanelBounds *panel = &mine_panel_bounds[panel_phase];

    if (field_scale == FIELD_DETAIL) {
        sprite_count += zoom_sprite_add((uint16_t)x * 6u, (uint16_t)y * 6u, tile, attr);
        return;
    }
    if (relative_y > (UI_VIEW_ROWS - 1u) * 4u || sprite_count == SPRITES) return;
    top = relative_y >> 2u;
    bottom = (relative_y + 3u) >> 2u;
    if (sprite_lines[top] == SPRITES_PER_LINE ||
        sprite_lines[bottom] == SPRITES_PER_LINE) return;
    /* Any object that overlaps a panel cell must stay out of OAM. */
    if (panel->width &&
        (x >> 2u) < panel->x + panel->width && ((x + 3u) >> 2u) >= panel->x &&
        top < panel->y + panel->height && bottom >= panel->y) return;

    ++sprite_lines[top];
    if (bottom != top) ++sprite_lines[bottom];
    hal_sprite(sprite_count++, (x + 4u) * 2u, (relative_y + 8u) * 2u, tile, attr);
}

static void sprite(uint8_t x, uint8_t y, uint8_t tile, uint8_t attr)
{
    uint8_t row = y - ui.scroll;
    const PanelBounds *panel = &mine_panel_bounds[panel_phase];

    if (field_scale == FIELD_DETAIL) {
        sprite_count += zoom_sprite_add((uint16_t)x * 24u, (uint16_t)y * 24u, tile, attr);
        return;
    }
    if (row >= UI_VIEW_ROWS || sprite_count == SPRITES ||
        sprite_lines[row] == SPRITES_PER_LINE ||
        ((uint8_t)(x - panel->x) < panel->width &&
         (uint8_t)(row - panel->y) < panel->height)) return;

    ++sprite_lines[row];
    hal_sprite(sprite_count++, (x + 1u) * TILE_PIXELS, (row + 2u) * TILE_PIXELS, tile, attr);
}

#ifndef MINE_HOURS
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
#endif

static void freight_sprites(const SimState *sim)
{
    const SimLift *lift = &sim->lift;
    uint8_t i, tile, palette;

#ifdef MINE_HOURS
    if (lift->y <= world_shaft_bottom()) {
        uint16_t ink = hours_freight_ink(HOURS_PLANT_LIFT);
        sprite(SHAFT_X, lift->y, (uint8_t)ink, ink >> 8u);
    }
#else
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
#endif

    for (i = 0; i < SIM_CART_COUNT; ++i) {
        const SimCart *cart = &sim->carts[i];
        uint8_t terrain;
        if (cart->y >= WORLD_H) continue;
        terrain = world_terrain(cart->x, cart->y);
        if (terrain != TERRAIN_AIR && terrain != TERRAIN_SHAFT) continue;
#ifdef MINE_HOURS
        uint16_t ink = hours_freight_ink(HOURS_PLANT_CART + i);
        tile = (uint8_t)ink;
        palette = ink >> 8u;
#else
        tile = ART_S_CART;
        if (cart->load) {
            tile = cart->tier > 1u ? ART_S_CART_LOAD_HIGH : ART_S_CART_LOAD_LOW;
        }
        palette = cart->tier > 1u ? ART_O_ICE : ART_O_BRASS;
#endif
        sprite(cart->x, cart->y, tile, palette);
    }

    if (sim->crane_load) {
        palette = ART_O_BRASS;
#ifdef MINE_HOURS
        if (world_building(CRANE_HOOK_X, WORLD_SURFACE_Y) != B_NONE)
            palette |= BEHIND_TERRAIN;
#endif
        sprite(CRANE_HOOK_X, WORLD_SURFACE_Y, ART_S_CRANE_LOAD, palette);
    }
    if (sim->truck_away == MINE_TRUCK_DOCKED) {
        sprite(WORLD_TRUCK_X, WORLD_SURFACE_Y, ART_S_TRUCK, ART_O_BRASS);
    }
}

#ifndef MINE_HOURS
static const uint8_t detail_drill_roles[2][MINE_DRILL_DISABLED + 1u] = {
    {
        [MINE_DRILL_IDLE] = ZOOM_OBJ_PLANT_DRILL_EXHAUSTED_OBJ,
        [MINE_DRILL_RUNNING] = ZOOM_OBJ_PLANT_DRILL_RUNNING_0_OBJ,
        [MINE_DRILL_BLOCKED] = ZOOM_OBJ_PLANT_DRILL_OBJ,
        [MINE_DRILL_NO_POWER] = ZOOM_OBJ_PLANT_DRILL_OBJ,
        [MINE_DRILL_DISABLED] = ZOOM_OBJ_PLANT_DRILL_OBJ
    },
    {
        [MINE_DRILL_IDLE] = ZOOM_OBJ_PLANT_HEAVY_DRILL_EXHAUSTED_OBJ,
        [MINE_DRILL_RUNNING] = ZOOM_OBJ_PLANT_HEAVY_DRILL_RUNNING_0_OBJ,
        [MINE_DRILL_BLOCKED] = ZOOM_OBJ_PLANT_HEAVY_DRILL_OBJ,
        [MINE_DRILL_NO_POWER] = ZOOM_OBJ_PLANT_HEAVY_DRILL_OBJ,
        [MINE_DRILL_DISABLED] = ZOOM_OBJ_PLANT_HEAVY_DRILL_OBJ
    }
};

static void machine_sprites(const SimState *sim, uint8_t animation)
{
    uint8_t i, tile, palette;
    const SimMachine *machine = sim->machines;
    for (i = 0; i < sim->machine_count; ++i, ++machine) {
        if (field_scale == FIELD_DETAIL) {
            if (!zoom_cell_on_axis(machine->y, zoom_origin_y, ZOOM_FIELD_ROWS) ||
                !zoom_cell_on_axis(machine->x, zoom_origin_x, ZOOM_FIELD_COLS)) continue;
        } else if ((uint8_t)(machine->y - ui.scroll) >= UI_VIEW_ROWS) continue;
        uint8_t left = machine->x > SHAFT_X;

        switch (machine->kind) {
            case B_DRILL:
            case B_HEAVY_DRILL: {
                uint8_t heavy = machine->kind == B_HEAVY_DRILL;
                uint8_t pose = machine->phase == MINE_DRILL_RUNNING ? animation : 0u;
                tile = (left ? ART_S_DRILL_L0 : ART_S_DRILL_R0) + pose;
                if (field_scale == FIELD_DETAIL) {
                    uint8_t role = detail_drill_roles[heavy][machine->phase] + pose;
                    sprite_count += zoom_sprite_add_role((uint16_t)machine->x * 24u,
                        (uint16_t)machine->y * 24u, tile, role, left * FLIP_X);
                    continue;
                }
                palette = heavy ? ART_O_ICE : ART_O_BONE;
                break;
            }
            case B_TURRET:
            case B_ARC:
                if (machine->kind == B_ARC) {
                    tile = left ? ART_S_ARC_L : ART_S_ARC_R;
                    palette = ART_O_ICE;
                } else {
                    tile = left ? ART_S_TURRET_L : ART_S_TURRET_R;
                    palette = ART_O_COPPER;
                }
                if (machine->connected && machine->hp) {
                    uint8_t target_x = machine->phase == MINE_DEFENCE_IMPACT
                        ? machine->connected >> SIM_DEFENCE_CONTACT_SHIFT
                        : sim->enemies[machine->connected - 1u].x;
                    if (target_x != machine->x) left = target_x < machine->x;
                    tile = (machine->kind == B_ARC ? ART_S_ARC_LIFT_R : ART_S_TURRET_LIFT_R)
                         + (machine->phase != MINE_DEFENCE_RISING);
                    if (left) palette |= FLIP_X;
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
#endif

static void defence_effects(const SimState *sim, uint8_t animation)
{
    uint8_t i;
    uint8_t limit = sprite_count + DEFENCE_EFFECT_SPRITES;
    const SimMachine *machine = sim->machines;

    for (i = 0; i < sim->machine_count && sprite_count < limit; ++i, ++machine) {
        uint8_t arc = machine->kind == B_ARC;

        if (!arc && machine->kind != B_TURRET) continue;
        if (machine->phase == MINE_DEFENCE_IMPACT) {
            sprite(machine->connected >> SIM_DEFENCE_CONTACT_SHIFT, machine->tier,
                   ART_S_SPARK0 + animation, arc ? ART_O_ICE : ART_O_BRASS);
        } else if (machine->phase == MINE_DEFENCE_FIRING) {
            const SimEnemy *enemy = &sim->enemies[machine->connected - 1u];
            uint8_t late = machine->timer == 1u;
            uint8_t x = machine->x + enemy->x;
            uint8_t y = machine->y + enemy->y;
            uint8_t attr = arc ? ART_O_ICE : ART_O_BONE;
            uint8_t tile = arc ? ART_S_ARC_PULSE0 : ART_S_SHOT0;

            if (enemy->x < machine->x) attr |= FLIP_X;
            if (enemy->y > machine->y) attr |= FLIP_Y;
            /* Move the leading pulse to the quarter and three-quarter points. */
            sprite_at(x + (late ? enemy->x : machine->x) * 2u,
                      y + (late ? enemy->y : machine->y) * 2u, tile + late, attr);
            if (arc && late && sprite_count < limit) {
                sprite_at(x * 2u, y * 2u, ART_S_ARC_PULSE0, attr);
            }
        }
    }
}

static void smoke_sprites(const SimState *sim)
{
    if (field_scale == FIELD_DETAIL ? zoom_origin_y <= (WORLD_SURFACE_Y + 1u) * 3u :
                                    ui.scroll <= WORLD_SURFACE_Y) {
        static const uint8_t puff[] = { ART_S_PLUME0, ART_S_PLUME1, ART_S_PLUME2, ART_S_PLUME1 };
        const SimMachine *boiler = &sim->machines[0];
        if (boiler->powered && boiler->hp) {
            uint8_t phase = sim->tick & 3u;
            sprite(WORLD_START_BOILER_X, settlement_stage == SETTLEMENT_CAMP ? 2u : 1u,
                   puff[phase], ART_O_SOOT);
            if (settlement_stage == SETTLEMENT_TOWN) {
                uint8_t wind = (sim->tick >> 1u) & 3u;
                sprite_at(31u - wind, 2u, puff[(phase + 1u) & 3u], ART_O_SOOT);
                sprite_at(25u - wind, 1u, puff[(phase + 2u) & 3u], ART_O_SOOT);
            }
        }
    }
}

static void ambient_sprite(uint8_t index, uint8_t *lines, int16_t x, int16_t y, uint8_t tile, uint8_t attr)
{
    const PanelBounds *panel = &mine_panel_bounds[panel_phase];
    uint8_t top, bottom;
    if (index < sprite_count) return;
    if (!tile) goto hide;
    y -= (int16_t)(ui.scroll * TILE_PIXELS);
    if (x <= -TILE_PIXELS || x >= (int16_t)(WORLD_W * TILE_PIXELS) ||
        y <= -TILE_PIXELS || y > (int16_t)((UI_VIEW_ROWS - 1u) * TILE_PIXELS)) goto hide;
    if (panel->width && x < (panel->x + panel->width) * TILE_PIXELS && x + TILE_PIXELS > panel->x * TILE_PIXELS &&
        y < (panel->y + panel->height) * TILE_PIXELS && y + TILE_PIXELS > panel->y * TILE_PIXELS) goto hide;
    top = y < 0 ? 0u : (uint16_t)y >> 3u;
    bottom = (uint16_t)(y + TILE_PIXELS - 1) >> 3u;
    if (lines[top] == SPRITES_PER_LINE || lines[bottom] == SPRITES_PER_LINE) goto hide;
    ++lines[top];
    if (bottom != top) ++lines[bottom];
    hal_sprite(index, (uint8_t)(x + 8), (uint8_t)(y + 16), tile, attr);
    return;

hide:
    hal_sprite(index, 0, 0, 0, 0);
}

#ifdef MINE_HOURS
uint8_t hours_overview_stamp(int16_t x, int16_t y, const uint8_t *tiles,
                             const uint8_t *attrs, uint8_t count) MINE_BANKED
{
    const PanelBounds *panel = &mine_panel_bounds[panel_phase];
    uint8_t lines[UI_VIEW_ROWS], px[4] = {0}, py[4], shown = 0u;
    if (count != 1u && count != 4u) return 0u;
    memcpy(lines, sprite_lines, sizeof lines);
    y -= (int16_t)(ui.scroll * TILE_PIXELS);
    for (uint8_t i = 0; i < count; ++i) {
        int16_t left = x + (i & 1u) * TILE_PIXELS;
        int16_t top = y + (i >> 1u) * TILE_PIXELS;
        if (left <= -8 || left >= (int16_t)(WORLD_W * 8u) || top <= -8 ||
            top > (int16_t)((UI_VIEW_ROWS - 1u) * 8u)) continue;
        if (panel->width && left < (panel->x + panel->width) * 8 &&
            left + 8 > panel->x * 8 && top < (panel->y + panel->height) * 8 &&
            top + 8 > panel->y * 8) return 0u;
        uint8_t start = top < 0 ? 0u : (uint8_t)top >> 3u;
        uint8_t end = (uint8_t)(top + 7) >> 3u;
        if (lines[start] == SPRITES_PER_LINE || lines[end] == SPRITES_PER_LINE ||
            sprite_count + shown == SPRITES) return 0u;
        ++lines[start];
        if (start != end) ++lines[end];
        px[i] = (uint8_t)(left + 8);
        py[i] = (uint8_t)(top + 16);
        ++shown;
    }
    if (!shown) return 0u;
    memcpy(sprite_lines, lines, sizeof lines);
    for (uint8_t i = 0; i < count; ++i)
        if (px[i]) hal_sprite(sprite_count++, px[i], py[i], tiles[i], attrs[i]);
    return shown;
}
#endif

static void draw_atmosphere(const SimState *sim)
{
    SettlementDisc disc;
    static WildlifeSprites animals;
    uint8_t lines[UI_VIEW_ROWS];
    uint16_t frame = sim->tick * MINE_FRAMES_PER_TICK + ambient_subframe;
    settlement_sky(sim, ambient_subframe, &disc);
    wildlife_update(sim, frame, ui.scroll, &animals);
    memcpy(lines, sprite_lines, sizeof lines);
    /* Fixed trailing slots avoid a gap in the DMA frame if machinery adds an
     * object. Gameplay can still claim any slot and owns the scanline budget. */
    ambient_sprite(BAT_SLOT, lines, animals.bat.x, animals.bat.y,
                   animals.bat.active ? animals.bat.tile : 0u, animals.bat.attrs);
    ambient_sprite(BIRD_SLOT, lines, animals.bird.x, animals.bird.y,
                   animals.bird.active ? animals.bird.tile : 0u, animals.bird.attrs | BEHIND_TERRAIN);
    ambient_sprite(DISC_SLOT, lines, disc.x, disc.y, disc.tile, SETTLEMENT_SKY_OBJ_PALETTE | BEHIND_TERRAIN);
}

static uint8_t draw_sprites(const SimState *sim)
{
    uint8_t threats, i, animation = sim->tick & 1u;
    hal_hold_sprites();
    sprite_count = 0;
    memset(sprite_lines, 0, sizeof sprite_lines);

    sprite(ui.x, ui.y, ART_S_CURSOR, ART_O_ICE);
#ifdef MINE_HOURS
    freight_sprites(sim);
    threats = hours_overview_objects(sim);
#else
    threats = threat_sprites(sim, animation);
    freight_sprites(sim);
    machine_sprites(sim, animation);
#endif
    defence_effects(sim, animation);
    smoke_sprites(sim);
    for (i = sprite_count; i < previous_sprites; ++i) hal_sprite(i, 0, 0, 0, 0);
    previous_sprites = sprite_count;
    draw_atmosphere(sim);
#ifdef MINE_HOURS
    if (speech_shown || VOICE.line)
        speech_draw(ui.mode == MINE_MODE_ACTIVE && !panel_phase, 0u, ui.scroll);
#endif
    return threats;
}

#ifndef MINE_HOURS
static void upload_foxfire(uint8_t glint)
{
    uint8_t tile = glint ? ART_ORE_FOXFIRE_GLINT : ART_ORE_FOXFIRE;
    hal_panel_tiles(MINE_FOXFIRE_BG_TILE, 1u, &mine_bg_tiles[(uint16_t)tile * 16u]);
    foxfire_phase = glint;
}
#endif

static void load_cable(void)
{
    static const uint8_t guides[] = { ART_SHAFT_HEAD, ART_SHAFT_A, ART_SHAFT_B };
    uint8_t art[16], i, row;
    for (i = 0; i < 3u; ++i) {
        memcpy(art, &mine_bg_tiles[(uint16_t)guides[i] * 16u], sizeof art);
        for (row = 0; row < 16u; ++row) art[row] |= 0x08u;
        hal_panel_tiles(CABLE_HEAD + i, 1u, art);
    }
}

static void prepare_landscape(const SimState *sim, uint8_t reset)
{
    uint8_t y, changed = 0u, next = sim->lift.y;
    if (ui.scroll <= WORLD_SURFACE_Y || panel_scroll <= WORLD_SURFACE_Y || reset) {
        changed = settlement_update(sim, ui.scroll, reset);
        if (changed & YARD_RESTORE_PALETTE) {
            hal_sky_palette(&mine_bg_palettes[ART_P_VIOLET * 4u]);
        }
        if (changed & YARD_LAYOUT) {
            for (y = 0; y <= WORLD_SURFACE_Y; ++y) {
                if (bg_world_rows[y] == y) bg_world_rows[y] = 255u;
                cached_surface_valid[y] = 0;
            }
        }
    }
    if (next != cable_end) {
        uint8_t end = next > cable_end ? next : cable_end;
        uint8_t tile;
        for (y = next < cable_end ? next : cable_end; y < end; ++y) {
            uint8_t slot = y & (RING_ROWS - 1u);
            if (y < UI_VIEW_ROWS) cached_surface_valid[y] = 0;
            if (bg_world_rows[slot] != y) continue;
            if (reset || y < ui.scroll || y >= ui.scroll + UI_VIEW_ROWS) {
                bg_world_rows[slot] = 255u;
                continue;
            }
            /* The clock pauses inside panels. Only the crossed shaft cell
             * changes when the cage moves. */
            if (y == WORLD_SURFACE_Y) {
                uint8_t armoured = world_building(SHAFT_X, y) == B_ARMOURED_LIFT;
                tile = y < next ? CABLE_HEAD : ART_SHAFT_HEAD;
                hal_bg_cell(SHAFT_X, slot, tile, (y < next ? BG_BANK_1 : 0u) |
                            (armoured ? ART_P_IRON : ART_P_BRASS));
            } else if (y < next) {
                hal_bg_cell(SHAFT_X, slot, CABLE_EVEN + (y & 1u), BG_BANK_1 | ART_P_BRASS);
            } else {
                tile = ART_SHAFT_A + (y & 1u);
                hal_bg_cell(SHAFT_X, slot, tile, mine_bg_default_palettes[tile]);
            }
        }
        cable_end = next;
    }
}

static void init_mine(uint8_t reset_hud)
{
    uint8_t i;
    hal_load_bg(ART_BG_COUNT, mine_bg_tiles);
#ifdef MINE_HOURS
    foxfire_phase = sim_state()->tick & 7u;
    zoom_scene_tick = sim_state()->tick - 1u;
    hours_stone_load(foxfire_phase);
    hours_machine_load();
#endif
    /* Detail stores its objects in bank 1 and starts its bank-1 terrain at
     * tile 160. Reuse the overview objects, panel, foxfire and cable on return. */
    if (reset_hud) {
#ifdef MINE_HOURS
        field_panel_load();
#else
        hal_panel_tiles(0, ART_PANEL_FRAME_COUNT, mine_panel_tiles);
        upload_foxfire(0u);
#endif
        load_cable();
        hal_load_obj(ART_OBJ_COUNT, mine_obj_tiles);
#ifdef MINE_HOURS
        hours_overview_actor_load();
        speech_reset();
        voices_resume();
#endif
        hal_obj_palettes(ART_OBJ_PALETTE_COUNT, mine_obj_palettes);
    }
    hal_bg_palettes(ART_BG_PALETTE_COUNT, mine_bg_palettes);
    memset(bg_world_rows, 0xff, sizeof bg_world_rows);
    memset(cached_surface_valid, 0, sizeof cached_surface_valid);
    memset(panel_text, ' ', sizeof panel_text);
    memset(panel_styles, 0, sizeof panel_styles);
    panel_phase = mine_fsm_initial(MINE_FSM_PANEL);
    panel_scroll = prepared_lines = 0;
    if (reset_hud) hud_init();
    session = ui.session;
    art_seed = sim_state()->seed;
    cable_end = sim_state()->lift.y;
    settlement_update(sim_state(), ui.scroll, 2u);
    previous_sprites = 0;
    for (i = WORLD_SURFACE_Y; i < UI_VIEW_ROWS; ++i) {
        starting_surface_revision[i] = draw_revision(i);
    }
    for (i = 0; i < SPRITES; ++i) {
        hal_sprite(i, 0, 0, 0, 0);
    }
}

void render_init(void) MINE_BANKED
{
    screen = ui.mode == MINE_MODE_TITLE ? SCREEN_UNSET : SCREEN_MINE;
    if (screen == SCREEN_MINE) init_mine(1u);
}

uint8_t render_animating(void) MINE_BANKED
{
    return screen == SCREEN_MINE &&
           (field_scale == FIELD_TRANSITION ||
            (panel_phase != MINE_PANEL_HIDDEN && panel_phase != MINE_PANEL_OPEN));
}

static void preload_reveal_text(uint8_t menu_rows)
{
    uint8_t line = (panel_phase - MINE_PANEL_SEED) * 2u;
    prepare_panel_text(line, 2u, menu_rows);
}

static void render_update(uint8_t redraw)
{
    const SimState *sim = sim_state();
    uint8_t menu_rows = ui_menu_rows(), dirty_rows = 0;
    uint8_t previous = panel_phase, camera_changed = panel_scroll != ui.scroll;
    const PanelBounds *panel;
    step_panel(menu_rows);
    if (!redraw && panel_phase == previous) return;
    panel = &mine_panel_bounds[panel_phase];
    const PanelBounds *prior_panel = &mine_panel_bounds[camera_changed ? MINE_PANEL_HIDDEN : previous];
    if (camera_changed) restore_panel_rows(&mine_panel_bounds[previous]);
    uint8_t restarted = session != ui.session;
    if (restarted) {
        session = ui.session;
        if (previous == MINE_PANEL_OPEN) acknowledge_restart(&mine_panel_bounds[previous]);
        reset_seed_rows(sim->seed);
    }
    if (!restarted && !camera_changed && !menu_rows && previous != MINE_PANEL_HIDDEN) {
        /* Stage the visible menu dismissal before unrelated dirty scene rows. */
        restore_panel_rows(prior_panel);
        uint8_t threats = draw_sprites(sim);
        hal_zoom_overview_view(ui.scroll, UI_VIEW_ROWS * TILE_PIXELS, panel_phase,
                               mine_zoom_request.serial);
        if (redraw) {
            draw_world(prior_panel);
            hud_draw(sim, ui.y, threats);
        }
        return;
    }
    if (redraw) {
#ifdef MINE_HOURS
        uint8_t revision = world_render_revision();
        uint8_t pad = mine_pad_sample;
        uint8_t local_move = !previous && !panel_phase && !restarted && !camera_changed &&
                             pad && pad < UI_A;
        /* Direction input in an unchanged viewport only moves the reticle.
         * Keep the plant overlays in VRAM and still compose objects and HUD. */
        if (!local_move || zoom_scene_tick != sim->tick || zoom_scene_revision != revision) {
#ifndef MINE_HOST
            /* Publish only the reticle's X byte through the ordinary OAM DMA.
             * The same row retains its sprite budget during the terrain draw. */
            if (local_move && !speech_shown && !mine_view_pending &&
                shadow_OAM[0].y == (uint8_t)((ui.y - ui.scroll + 2u) * TILE_PIXELS))
                shadow_OAM[0].x = (ui.x + 1u) * TILE_PIXELS;
#endif
            prepare_landscape(sim, restarted);
            draw_world(prior_panel);
            hours_stone_animate(foxfire_phase, sim->tick & 7u);
            foxfire_phase = sim->tick & 7u;
            zoom_scene_tick = sim->tick;
            zoom_scene_revision = revision;
        }
        prepared_lines = 0;
#else
        uint8_t glint = (sim->tick & 7u) == 1u;
        prepared_lines = 0;
        prepare_landscape(sim, restarted);
        draw_world(prior_panel);
        if (ui.scroll + UI_VIEW_ROWS > WORLD_LAST_LEVEL_Y + 1u - WORLD_SHALLOW_OFFSET &&
            glint != foxfire_phase) {
            upload_foxfire(glint);
        }
#endif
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
    hal_zoom_overview_view(ui.scroll, UI_VIEW_ROWS * TILE_PIXELS, panel_phase,
                           mine_zoom_request.serial);
    if (render_animating()) preload_reveal_text(menu_rows);
}

static void detail_atmosphere(const SimState *sim)
{
    SettlementDisc disc;
    uint16_t frame = sim->tick * MINE_FRAMES_PER_TICK + ambient_subframe;
    WildlifeSprites animals;
    if (settlement_zoom_sky(sim, ambient_subframe, zoom_origin_y, &disc))
        hal_sky_palette(&mine_bg_palettes[ART_P_VIOLET * 4u]);
    wildlife_update(sim, frame, zoom_origin_y / 3u, &animals);
    if (animals.bat.active) zoom_sprite_add(animals.bat.x * 3, animals.bat.y * 3, animals.bat.tile, animals.bat.attrs);
    if (animals.bird.active) zoom_sprite_add(animals.bird.x * 3, animals.bird.y * 3, animals.bird.tile,
                                             animals.bird.attrs | BEHIND_TERRAIN);
    if (disc.tile) zoom_sprite_add(disc.x * 3, disc.y * 3, disc.tile,
                                    SETTLEMENT_SKY_OBJ_PALETTE | BEHIND_TERRAIN);
}

static void begin_detail_transition(void)
{
    field_scale = FIELD_TRANSITION;
    panel_phase = MINE_PANEL_HIDDEN;
    prepared_lines = 0u;
    hal_sky_disable();
    hal_sky_palette(&mine_bg_palettes[ART_P_VIOLET * 4u]);
    settlement_invalidate_light();
    hal_zoom_transition();
}

static void present_detail(void)
{
    hal_zoom_view(zoom_origin_x * TILE_PIXELS, zoom_origin_y * TILE_PIXELS,
                  UI_VIEW_ROWS * TILE_PIXELS, panel_phase, mine_zoom_request.serial);
}

static void render_detail(void)
{
    const SimState *sim = sim_state();
    uint8_t menu_rows = ui_menu_rows();
    uint8_t before = panel_phase;
    PanelBounds prior = mine_panel_bounds[before];
    ZoomMapRequest request;
    uint8_t reuse;

    if (field_scale == FIELD_OVERVIEW) {
        zoom_map_invalidate(surface_cache.detail.roles);
        zoom_sprites_cache_roles(surface_cache.detail.object_tags);
        begin_detail_transition();
        return;
    }
    if (field_scale == FIELD_TRANSITION && mine_view_pending) return;

    request.x = mine_zoom_request.x_tiles;
    request.y = mine_zoom_request.y_tiles;
    request.session = ui.session;
    reuse = field_scale == FIELD_DETAIL && zoom_origin_x == request.x && zoom_origin_y == request.y &&
            zoom_scene_session == request.session && zoom_scene_tick == sim->tick &&
            zoom_scene_cash == sim->cash && zoom_scene_spent == sim->spent &&
            zoom_scene_debt == sim->debt && zoom_scene_revision == world_render_revision();
    if (!reuse) {
        request.lift_y = sim->lift.y;
        request.settlement = settlement_stage_for(sim);
#ifdef MINE_HOURS
        request.foxfire = sim->tick & 7u;
#else
        request.foxfire = (sim->tick & 7u) == 1u;
#endif
        request.night = ((uint8_t)sim->tick >> 6u) == 2u;
        art_seed = sim->seed;
#ifdef MINE_CAMPAIGN
        request.tick=sim->tick;
        /* Only release pins from a latched plane. A late second pan within
         * this render must protect both the old and intermediate images. */
        if (field_scale == FIELD_DETAIL && !mine_view_pending &&
            (request.x != zoom_origin_x || request.y != zoom_origin_y)) zoom_map_retire();
#endif
        ZoomMapResult update = zoom_map_update(&request, &prior, field_scale == FIELD_TRANSITION);
        if (update == ZOOM_MAP_READY && field_scale == FIELD_DETAIL &&
            !before && request.x == zoom_origin_x && request.y == zoom_origin_y &&
            game_detail_late_pad()) {
            if (request.x != mine_zoom_request.x_tiles || request.y != mine_zoom_request.y_tiles) {
                request.x = mine_zoom_request.x_tiles;
                request.y = mine_zoom_request.y_tiles;
                update = zoom_map_update(&request, &prior, 0u);
            }
        }
        if (update == ZOOM_MAP_NEEDS_TRANSITION) {
            begin_detail_transition();
            return;
        }
        if (update != ZOOM_MAP_READY) {
            if (update == ZOOM_MAP_FAILED) zoom_failure = MINE_ZOOM_FAILURE_STREAM;
            return;
        }
        field_scale = FIELD_DETAIL;
        zoom_origin_x = request.x;
        zoom_origin_y = request.y;
        zoom_scene_session = request.session;
        zoom_scene_tick = sim->tick;
        zoom_scene_cash = sim->cash;
        zoom_scene_spent = sim->spent;
        zoom_scene_debt = sim->debt;
        zoom_scene_revision = world_render_revision();
    }

    step_panel(menu_rows);
    if (!menu_rows && before != MINE_PANEL_HIDDEN) zoom_map_restore_panel(&prior);
    uint8_t dirty_rows = panel_phase != before ? 0xffu : 0u;
    if (panel_phase == MINE_PANEL_OPEN) {
        prepared_lines = 0u;
        dirty_rows |= prepare_panel_text(0u, UI_MENU_MAX_ROWS, menu_rows);
    }
    PanelBounds panel = mine_panel_bounds[panel_phase];
    draw_panel(&panel, dirty_rows);

    if (reuse) {
        zoom_sprites_reframe(&panel, ((int16_t)ui.x - zoom_site_x) * 24,
                             ((int16_t)ui.y - zoom_site_y) * 24);
    } else {
        /* Stage an unmasked snapshot. The panel clips its published OAM but
         * the underlying frame remains available for immediate dismissal. */
        const PanelBounds clear = { 0u, 0u, 0u, 0u };
        SettlementDisc disc;
        zoom_sprites_begin(&request, &clear);
        sprite_count = 0u;
        sprite(ui.x, ui.y, ART_S_CURSOR, ART_O_ICE);
        zoom_sprites_cursor_done();
#ifdef MINE_CAMPAIGN
        zoom_threats = campaign_objects(sim);
#else
        zoom_threats = threat_sprites(sim, sim->tick & 1u);
        sprite_count += zoom_freight_sprites(sim);
#endif
        defence_effects(sim, sim->tick & 1u);
#ifndef MINE_CAMPAIGN
        machine_sprites(sim, sim->tick & 1u);
#endif
        zoom_sprites_detail();
        if (settlement_zoom_sky(sim, ambient_subframe, zoom_origin_y, &disc))
            hal_sky_palette(&mine_bg_palettes[ART_P_VIOLET * 4u]);
        zoom_sprites_present();
        if (panel.height) zoom_sprites_reframe(&panel, 0, 0);
    }
#ifdef MINE_HOURS
    if (speech_shown || VOICE.line)
        speech_draw(ui.mode == MINE_MODE_ACTIVE && !panel_phase ? FIELD_DETAIL : 0u,
                    zoom_origin_x, zoom_origin_y);
#endif
    zoom_site_x = ui.x;
    zoom_site_y = ui.y;
    hud_draw(sim, ui.y, zoom_threats);
    present_detail();
    if (render_animating()) preload_reveal_text(menu_rows);
}

uint8_t render_zoom_failure(void) MINE_BANKED
{
    uint8_t failure = zoom_failure;
    zoom_failure = 0u;
    return failure;
}

static void render_field(void)
{
#ifdef MINE_HOURS
    voices_tick(ui.mode == MINE_MODE_ACTIVE && ui.interaction == MINE_INTERACTION_FIELD &&
                !mine_zoom_switching);
#endif
    if (mine_zoom_request.scale == FIELD_DETAIL) {
        render_detail();
        return;
    }

    if (field_scale == FIELD_DETAIL) {
        begin_detail_transition();
        return;
    }
    if (field_scale == FIELD_TRANSITION) {
        if (mine_view_pending) return;
        field_scale = FIELD_OVERVIEW;
        init_mine(0u);
    }
    render_update(1u);
}

void render_frame(void) MINE_BANKED
{
    uint8_t previous = screen;
    uint8_t book_from_title = ui.mode == MINE_MODE_TITLE_CODEX;
    uint8_t resume_display = 0u;
    if (ui.mode == MINE_MODE_TITLE) screen = SCREEN_TITLE;
    else if (ui.mode == MINE_MODE_CODEX || book_from_title) {
#ifdef MINE_CAMPAIGN
        codex_visit(book_from_title);
        return;
#else
        screen = SCREEN_BOOK;
#endif
    }
    else screen = SCREEN_MINE;

    if (screen != previous) {
        resume_display = hal_suspend();
        hal_show_objects(screen == SCREEN_MINE);
        if (screen == SCREEN_MINE) {
            if (previous == SCREEN_BOOK && field_scale == FIELD_OVERVIEW) {
                hal_bg_palettes(2u, mine_bg_palettes);
                hud_restore();
                settlement_invalidate_light();
            } else {
                field_scale = FIELD_OVERVIEW;
                init_mine(1u);
            }
            hal_zoom_prepare_transition();
        } else {
            if (previous == SCREEN_MINE) {
                if (field_scale == FIELD_OVERVIEW) restore_panel_rows(&mine_panel_bounds[panel_phase]);
                step_panel(0u);
            }
            hal_sky_disable();
            hal_view(0u, 0u, MINE_PANEL_HIDDEN);
        }
    }

    if (screen == SCREEN_TITLE) title_render(screen != previous);
#ifndef MINE_CAMPAIGN
    else if (screen == SCREEN_BOOK) book_render(screen != previous, book_from_title);
#endif
    else render_field();
    if (resume_display) hal_enable();
}

void render_animate(void) MINE_BANKED
{
    if (field_scale == FIELD_OVERVIEW && mine_zoom_request.scale != FIELD_DETAIL) render_update(0u);
    else render_field();
}

#ifdef MINE_HOUSE
/* The visit borrows both VRAM pattern banks. Rebuild the active camera
 * from the current simulation without starting another shift. */
void house_resume_view(void) MINE_BANKED
{
    /* Restore the overview behind the same blank map used during a zoom
     * change. Keep the LCD running all the way back to the field. */
    static const uint8_t row[20] = {
        ART_PANEL_EMPTY,ART_PANEL_EMPTY,ART_PANEL_EMPTY,ART_PANEL_EMPTY,ART_PANEL_EMPTY,
        ART_PANEL_EMPTY,ART_PANEL_EMPTY,ART_PANEL_EMPTY,ART_PANEL_EMPTY,ART_PANEL_EMPTY,
        ART_PANEL_EMPTY,ART_PANEL_EMPTY,ART_PANEL_EMPTY,ART_PANEL_EMPTY,ART_PANEL_EMPTY,
        ART_PANEL_EMPTY,ART_PANEL_EMPTY,ART_PANEL_EMPTY,ART_PANEL_EMPTY,ART_PANEL_EMPTY
    };
    static const uint8_t pane[20] = {8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8};
    hal_view(0u,144u,0u);
    hal_vsync();
    hal_show_objects(0u);
    hal_panel_tiles(ART_PANEL_EMPTY,1u,mine_panel_tiles+ART_PANEL_EMPTY*16u);
    hal_window_row(0u,HAL_PIT_HUD_MAP_ROW,20u,row,pane);
    hal_window_row(0u,HAL_PIT_HUD_MAP_ROW+1u,20u,row,pane);
    hal_zoom_prepare_transition();
    hal_zoom_transition();
    hal_vsync();
    field_scale = FIELD_OVERVIEW;
    render_init();
    render_frame();
    hal_vsync();
}
#endif

void render_set_ambient_time(uint8_t subframe) MINE_BANKED
{
    ambient_subframe = subframe;
}

void render_ambient(uint8_t subframe) MINE_BANKED
{
    ambient_subframe = subframe;
    if (screen != SCREEN_MINE) return;
    if (field_scale == FIELD_OVERVIEW) draw_atmosphere(sim_state());
    else if (field_scale == FIELD_DETAIL) {
        zoom_map_retire();
        if (!panel_phase && !mine_view_pending && zoom_map_refine_relief()) {
            mine_frame_settled = 0u;
            present_detail();
            return;
        }
        if ((subframe & 3u) == 3u && !mine_view_pending && !hal_pad()) {
            mine_frame_settled = 0u;
            const SimState *sim = sim_state();
            zoom_sprites_resume();
            sprite_count = 0u;
            smoke_sprites(sim);
            detail_atmosphere(sim);
            zoom_sprites_present();
#ifdef MINE_HOURS
            if (speech_shown) speech_ambient();
#endif
            present_detail();
        } else {
            SettlementDisc disc;
            if (settlement_zoom_sky(sim_state(), ambient_subframe, zoom_origin_y, &disc))
                hal_sky_palette(&mine_bg_palettes[ART_P_VIOLET * 4u]);
        }
    }
}
