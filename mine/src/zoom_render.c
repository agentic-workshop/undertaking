#include "zoom_render.h"

#include <stddef.h>
#include <string.h>

#include "art_assets.h"
#include "hal.h"
#include "minerals.h"
#include "world.h"
#include "zoom_assets.h"
#include "zoom_projection.h"
#include "zoom_objects.h"

enum {
    BUILD_ROWS = 4u,
    SKY_ROWS = (WORLD_SURFACE_Y + 1u) * ZOOM_CELL_TILES,
    PALETTE_MASK = 7u,
    BG_FLIP_X = 0x20u,
    BG_FLIP_Y = 0x40u,
    BG_VRAM_BANK = 0x08u,
    BG_BANK0_SLOTS = 254u,
    BG_BANK1_FIRST = 160u,
    BG_SLOTS = BG_BANK0_SLOTS + 256u - BG_BANK1_FIRST,
    BG_SLOT_BYTES = (BG_SLOTS + 7u) / 8u,
    BG_PATTERN_MASK = 0x07ffu,
    OBJ_SLOTS = 64u,
    OBJ_PALETTE_BANK = 8u,
    OBJ_NO_ROLE = 0xffu,
    OBJ_COMPACT_LIMIT = 9u
};

#define OBJ_LAYOUT_ADDRESS 0xd9d8u

typedef struct {
    uint8_t tiles[ZOOM_FIELD_COLS];
    uint8_t attrs[ZOOM_FIELD_COLS];
    uint8_t revision;
} ZoomMapRow;

typedef struct {
    uint8_t low, marked_high;
} ZoomObjectPattern;

typedef struct {
    ZoomMapRow rows[2][ZOOM_FIELD_ROWS];
    uint16_t patterns[BG_SLOTS];
    uint8_t referenced[2][BG_SLOT_BYTES];
    ZoomObjectBudget object_budget;
    ZoomObject object_stage[ZOOM_OAM_CAPACITY];
    ZoomObjectPattern object_patterns[OBJ_SLOTS];
} ZoomCache;

#ifdef MINE_BANKED_ROM
__at (0xd000) ZoomCache mine_zoom_cache;
__at (0xda00) uint8_t mine_zoom_cache_ceiling;
__at (OBJ_LAYOUT_ADDRESS) uint8_t mine_zoom_oam_roles[ZOOM_OAM_CAPACITY];
#else
ZoomCache mine_zoom_cache;
uint8_t mine_zoom_oam_roles[ZOOM_OAM_CAPACITY];
#endif
typedef char ZoomCacheFits[sizeof mine_zoom_cache <= OBJ_LAYOUT_ADDRESS - 0xd000u ? 1 : -1];
const uint16_t mine_zoom_cache_bytes = sizeof mine_zoom_cache;
const uint16_t mine_zoom_bg_slot_count = BG_SLOTS;
const uint16_t mine_zoom_bg_patterns_offset = offsetof(ZoomCache, patterns);

static ZoomMapRequest visible, building;
static uint8_t visible_plane, valid, building_row, retire_row;
static uint8_t previous_objects = ZOOM_OAM_CAPACITY, object_plane, object_mark;
static int16_t object_camera_x, object_camera_y;
static PanelBounds object_panel;
static uint8_t object_roles[ZOOM_OAM_CAPACITY];
static uint8_t object_compacts, object_next_expand, object_atmosphere, object_cursor;
static uint8_t *object_tags;

enum { ROLE_MASK = ZOOM_MAP_ROLE_ROWS - 1u };
static ZoomMapRoles *role_cache;
static uint8_t visible_revision;

void zoom_map_invalidate(ZoomMapRoles *cache) MINE_BANKED
{
    role_cache = cache;
    memset(role_cache, 0xff, sizeof(ZoomMapRoles) * ZOOM_MAP_ROLE_ROWS);
    valid = 0u;
    building_row = 0u;
    retire_row = 0u;
    memset(mine_zoom_cache.patterns, 0xff, sizeof mine_zoom_cache.patterns);
    memset(mine_zoom_cache.referenced, 0, sizeof mine_zoom_cache.referenced);
    uint8_t slot;
    for (slot = 0u; slot < OBJ_SLOTS; ++slot) {
        mine_zoom_cache.object_patterns[slot].low = (uint8_t)BG_PATTERN_MASK;
        mine_zoom_cache.object_patterns[slot].marked_high = BG_PATTERN_MASK >> 8u;
    }
    memset(mine_zoom_oam_roles, OBJ_NO_ROLE, sizeof mine_zoom_oam_roles);
    previous_objects = ZOOM_OAM_CAPACITY;
}

static uint8_t bit_for(uint16_t position)
{
    static const uint8_t masks[] = { 1u, 2u, 4u, 8u, 16u, 32u, 64u, 128u };
    return masks[position & 7u];
}

static uint16_t bg_slot(uint8_t tile, uint8_t attr)
{
    if (attr & BG_VRAM_BANK) return (uint16_t)tile + BG_BANK0_SLOTS - BG_BANK1_FIRST;
    return tile > ART_HUD_WARNING ? tile - 2u : tile;
}

static void reference_row(const ZoomMapRow *line, uint8_t *present)
{
    uint8_t i;
    for (i = 0; i < ZOOM_FIELD_COLS; ++i) {
        uint16_t slot = bg_slot(line->tiles[i], line->attrs[i]);
        present[slot >> 3u] |= bit_for(slot);
    }
}

static uint8_t *requested_slots;
static const uint8_t *displayed_slots;

static void begin_span_build(uint8_t hidden)
{
    requested_slots = mine_zoom_cache.referenced[visible_plane ^ 1u];
    displayed_slots = hidden ? NULL : mine_zoom_cache.referenced[visible_plane];
}

static inline uint8_t projected_attr(uint8_t flags, uint8_t base_attr, uint8_t bank)
{
    uint8_t palette = (flags >> 3u) & PALETTE_MASK;
    return (palette ? palette : base_attr & PALETTE_MASK) | bank |
           (((flags >> 1u) ^ base_attr) & BG_FLIP_X) |
           ((flags >> 1u) & BG_FLIP_Y);
}

static uint16_t resolve_pattern(uint16_t packed, uint8_t base_attr)
{
    /* Each high byte selects the start of its 256-pattern group in the slot ring. */
    static const uint16_t home[] = {
        0u, 256u % BG_SLOTS, 512u % BG_SLOTS, 768u % BG_SLOTS,
        1024u % BG_SLOTS, 1280u % BG_SLOTS, 1536u % BG_SLOTS, 1792u % BG_SLOTS
    };
    uint8_t flags = packed >> 8u;
    uint16_t key = packed & BG_PATTERN_MASK, slot;
    uint8_t mask, bank, id;
    uint8_t *used;
    uint8_t upload = 0u;
    slot = home[flags & 7u] + (uint8_t)packed;
    if (slot >= BG_SLOTS) slot -= BG_SLOTS;
    uint16_t start = slot;
    do {
        if (mine_zoom_cache.patterns[slot] == key) goto found;
        mask = bit_for(slot);
        uint8_t group = slot >> 3u;
        if (!(requested_slots[group] & mask) &&
            (!displayed_slots || !(displayed_slots[group] & mask))) {
            upload = 1u;
            goto found;
        }
        if (++slot == BG_SLOTS) slot = 0u;
    } while (slot != start);
    return 0xffffu;

found:
    used = &requested_slots[slot >> 3u];
    *used |= bit_for(slot);
    bank = slot >= BG_BANK0_SLOTS;
    if (bank) id = slot - BG_BANK0_SLOTS + BG_BANK1_FIRST;
    else id = slot < ART_HUD_FILL ? slot : slot + 2u;
    if (upload) {
        zoom_upload_bg_pattern(key, id, bank);
        mine_zoom_cache.patterns[slot] = key;
    }
    uint8_t attr = projected_attr(flags, base_attr, bank ? BG_VRAM_BANK : 0u);
    return ((uint16_t)attr << 8u) | id;
}

/* Avoid a software divide for each entering span on SM83. */
static const uint8_t cell_index[] = {
    0u, 0u, 0u, 1u, 1u, 1u, 2u, 2u, 2u, 3u, 3u, 3u, 4u, 4u, 4u, 5u, 5u, 5u,
    6u, 6u, 6u, 7u, 7u, 7u, 8u, 8u, 8u, 9u, 9u, 9u, 10u, 10u, 10u, 11u, 11u, 11u,
    12u, 12u, 12u, 13u, 13u, 13u, 14u, 14u, 14u, 15u, 15u, 15u, 16u, 16u, 16u, 17u, 17u, 17u,
    18u, 18u, 18u, 19u, 19u, 19u, 20u, 20u, 20u, 21u, 21u, 21u, 22u, 22u, 22u, 23u, 23u, 23u,
    24u, 24u, 24u, 25u, 25u, 25u, 26u, 26u, 26u, 27u, 27u, 27u, 28u, 28u, 28u, 29u, 29u, 29u,
    30u, 30u, 30u, 31u, 31u, 31u, 32u, 32u, 32u, 33u, 33u, 33u, 34u, 34u, 34u, 35u, 35u, 35u,
    36u, 36u, 36u, 37u, 37u, 37u, 38u, 38u, 38u, 39u, 39u, 39u, 40u, 40u, 40u, 41u, 41u, 41u,
    42u, 42u, 42u, 43u, 43u, 43u, 44u, 44u, 44u, 45u, 45u, 45u, 46u, 46u, 46u, 47u, 47u, 47u,
    48u, 48u, 48u, 49u, 49u, 49u, 50u, 50u, 50u, 51u, 51u, 51u, 52u, 52u, 52u, 53u, 53u, 53u,
    54u, 54u, 54u, 55u, 55u, 55u, 56u, 56u, 56u, 57u, 57u, 57u, 58u, 58u, 58u, 59u, 59u, 59u,
    60u, 60u, 60u, 61u, 61u, 61u, 62u, 62u, 62u, 63u, 63u, 63u
};
typedef char CellIndexCoversWorld[sizeof cell_index == WORLD_H * ZOOM_CELL_TILES ? 1 : -1];

static uint8_t relief_at(uint8_t y)
{
    y >>= 1u;
    return y < 7u ? y : 7u;
}

static uint8_t surface_change(const ZoomMapRequest *old, const ZoomMapRequest *request)
{
    return old->settlement != request->settlement || old->night != request->night ||
           relief_at(old->y) != relief_at(request->y);
}

static uint8_t role_tile(const ZoomMapRoles *roles, uint8_t x, uint8_t foxfire)
{
    uint8_t tile = roles->tiles[x];
    if (tile == MINE_FOXFIRE_BG_TILE && (roles->attrs[x] & BG_VRAM_BANK))
        return foxfire ? ART_ORE_FOXFIRE_GLINT : ART_ORE_FOXFIRE;
    return tile;
}

static uint8_t surface_tile_role(uint8_t tile)
{
    return tile == ART_SURFACE_SKY || tile == ART_SURFACE_FLOOR;
}

static uint8_t fill_geology_span(ZoomMapRow *row, const ZoomMapRequest *request,
                                 const ZoomSpan *span, const ZoomMapRoles *roles,
                                 uint8_t sub_y)
{
    uint8_t tile_x = request->x + span->first;
    uint8_t world_x = cell_index[tile_x];
    uint8_t sub_x = tile_x - world_x * ZOOM_CELL_TILES;
    uint8_t remaining = span->count;
    uint8_t *tile_out = &row->tiles[span->first], *attr_out = &row->attrs[span->first];
    while (remaining) {
        uint8_t tile = roles->tiles[world_x];
        uint8_t attrs = roles->attrs[world_x++];
        if (tile == MINE_FOXFIRE_BG_TILE && (attrs & BG_VRAM_BANK))
            tile = request->foxfire ? ART_ORE_FOXFIRE_GLINT : ART_ORE_FOXFIRE;
        const uint16_t *art = &zoom_bg_cells[zoom_bg_roles[tile]][sub_y];
        do {
            uint16_t resolved = resolve_pattern(art[attrs & BG_FLIP_X ? 2u - sub_x : sub_x], attrs);
            if (resolved == 0xffffu) return 0u;
            *tile_out++ = (uint8_t)resolved;
            *attr_out++ = resolved >> 8u;
        } while (--remaining && ++sub_x != ZOOM_CELL_TILES);
        sub_x = 0u;
    }
    return 1u;
}

static uint8_t fill_detail_span(ZoomMapRow *row, const ZoomMapRequest *request,
                                uint8_t tile_y, const ZoomSpan *span, const ZoomMapRoles *roles,
                                uint8_t sub_y, const ZoomMapRow *old,
                                int8_t shift, const PanelBounds *panel)
{
    uint8_t tile_x = request->x + span->first;
    uint8_t world_x = cell_index[tile_x];
    uint8_t sub_x = tile_x - world_x * ZOOM_CELL_TILES;
    uint8_t i = span->first, end = i + span->count;
    ZoomTile surface[ZOOM_FIELD_COLS];
    uint8_t sky = tile_y < SKY_ROWS;
    uint8_t masked = panel && (uint8_t)(tile_y - request->y - panel->y) < panel->height;

    if (sky) {
        zoom_surface_span(request->settlement, tile_x, tile_y,
                          relief_at(request->y), request->night, span->count, surface);
    }
    while (i < end) {
        uint8_t tile = role_tile(roles, world_x, request->foxfire);
        uint8_t base_attr = roles->attrs[world_x];
        const uint16_t *art = &zoom_bg_cells[zoom_bg_roles[tile]][sub_y];
        uint8_t use_surface = sky && surface_tile_role(tile);
        do {
            uint16_t packed = use_surface ? surface[i - span->first] :
                art[base_attr & BG_FLIP_X ? 2u - sub_x : sub_x];
            uint16_t resolved;
            uint8_t old_id = 0u, old_attr = 0u;
            if (old) {
                uint8_t prior = i + shift;
                old_id = old->tiles[prior];
                old_attr = old->attrs[prior];
                uint16_t slot = bg_slot(old_id, old_attr);
                if (mine_zoom_cache.patterns[slot] == (packed & BG_PATTERN_MASK)) {
                    row->tiles[i] = old_id;
                    row->attrs[i] = projected_attr(packed >> 8u, base_attr, old_attr & BG_VRAM_BANK);
                    goto compare;
                }
            }
            resolved = resolve_pattern(packed, base_attr);
            if (resolved == 0xffffu) return 0u;
            row->tiles[i] = (uint8_t)resolved;
            row->attrs[i] = resolved >> 8u;

compare:
            if (old && (!masked || (uint8_t)(i - panel->x) >= panel->width) &&
                (old_id != row->tiles[i] || old_attr != row->attrs[i]) &&
                !hal_zoom_queue_cell((request->x + i) & ZOOM_RING_MASK, tile_y & ZOOM_RING_MASK,
                                     row->tiles[i], row->attrs[i])) return 0u;
        } while (++i < end && ++sub_x < ZOOM_CELL_TILES);
        sub_x = 0u;
        ++world_x;
    }
    return 1u;
}

static uint8_t lift_change(uint8_t old_y, uint8_t lift_y, uint8_t world_y)
{
    return (world_y < old_y) != (world_y < lift_y);
}

static uint8_t roles_stale(const ZoomMapRoles *roles, uint8_t world_y,
                           uint8_t revision, uint8_t lift_y)
{
    return roles->world_y != world_y || roles->revision != revision ||
           lift_change(roles->lift_y, lift_y, world_y);
}

static void refresh_roles(ZoomMapRoles *roles, uint8_t world_y, uint8_t revision, uint8_t lift_y)
{
    roles->world_y = world_y;
    roles->revision = revision;
    roles->lift_y = lift_y;
    render_zoom_roles(world_y, lift_y, roles->tiles, roles->attrs);
}

static uint8_t fill_entering_span(ZoomMapRow *row, const ZoomMapRequest *request,
                                  uint8_t tile_y, const ZoomSpan *span,
                                  const ZoomMapRoles *roles, uint8_t sub_y)
{
    if (tile_y >= SKY_ROWS) return fill_geology_span(row, request, span, roles, sub_y);
    return fill_detail_span(row, request, tile_y, span, roles, sub_y, NULL, 0, NULL);
}

static void write_span(const ZoomMapRow *row, const ZoomMapRequest *request,
                       uint8_t screen_row, const ZoomSpan *span)
{
    if (!span->count) return;
    uint8_t x = (request->x + span->first) & ZOOM_RING_MASK;
    uint8_t y = (request->y + screen_row) & ZOOM_RING_MASK;
    hal_zoom_bg_span(x, y, span->count, &row->tiles[span->first], &row->attrs[span->first]);
}

static uint8_t same_origin(const ZoomMapRequest *old, const ZoomMapRequest *request)
{
    return old->x == request->x && old->y == request->y && old->session == request->session;
}

static void publish_map(const ZoomMapRequest *request)
{
    visible = *request;
    visible_revision = world_render_revision();
    visible_plane ^= 1u;
    valid = 1u;
    retire_row = 0u;
    building_row = 0u;
}

static ZoomMapResult build_hidden(const ZoomMapRequest *request)
{
    static const ZoomSpan screen_span = { 0u, ZOOM_FIELD_COLS };
    ZoomMapRow *next_rows = mine_zoom_cache.rows[visible_plane ^ 1u];
    uint8_t row, stop, tile_y, world_y, sub_y, previous = building_row;

    if (!building_row || !same_origin(&building, request)) {
        building_row = 0u;
    } else {
        uint8_t sky_changed = surface_change(&building, request);
        uint8_t fox_changed = building.foxfire != request->foxfire;
        for (row = 0u; row < building_row; ++row) {
            tile_y = request->y + row;
            world_y = cell_index[tile_y];
            if (next_rows[row].revision != world_row_revision(world_y) ||
                lift_change(building.lift_y, request->lift_y, world_y) ||
                (sky_changed && tile_y < SKY_ROWS) ||
                (fox_changed && world_y >= WORLD_LAST_LEVEL_Y + 1u - WORLD_SHALLOW_OFFSET)) {
                building_row = row;
                break;
            }
        }
    }
    if (!building_row || building_row < previous) {
        uint8_t *present = mine_zoom_cache.referenced[visible_plane ^ 1u];
        memset(present, 0, BG_SLOT_BYTES);
        for (row = 0u; row < building_row; ++row) reference_row(&next_rows[row], present);
    }
    if (building.session != request->session) memset(role_cache, 0xff, sizeof(ZoomMapRoles) * ZOOM_MAP_ROLE_ROWS);
    building = *request;
    begin_span_build(1u);
    stop = building_row + BUILD_ROWS;
    if (stop > ZOOM_FIELD_ROWS) stop = ZOOM_FIELD_ROWS;
    tile_y = request->y + building_row;
    world_y = cell_index[tile_y];
    sub_y = (tile_y - world_y * ZOOM_CELL_TILES) * ZOOM_CELL_TILES;
    for (row = building_row; row < stop; ++row, ++tile_y) {
        ZoomMapRow *line = &next_rows[row];
        ZoomMapRoles *roles = &role_cache[world_y & ROLE_MASK];
        uint8_t revision = world_row_revision(world_y);
        if (roles_stale(roles, world_y, revision, request->lift_y))
            refresh_roles(roles, world_y, revision, request->lift_y);
        line->revision = revision;
        if (!fill_entering_span(line, request, tile_y, &screen_span, roles, sub_y))
            return ZOOM_MAP_FAILED;
        write_span(line, request, row, &screen_span);
        sub_y += ZOOM_CELL_TILES;
        if (sub_y == ZOOM_CELL_TILES * ZOOM_CELL_TILES) {
            sub_y = 0u;
            ++world_y;
        }
    }
    building_row = stop;
    if (building_row != ZOOM_FIELD_ROWS) return ZOOM_MAP_BUILDING;
    publish_map(request);
    return ZOOM_MAP_READY;
}

static void compare_roles(const ZoomMapRoles *old, const ZoomMapRoles *next, uint8_t first,
                          uint8_t stop, uint8_t fox_changed, uint8_t *changed)
{
    uint8_t x;
    for (x = first; x < stop; ++x) {
        changed[x] = old->tiles[x] != next->tiles[x] || old->attrs[x] != next->attrs[x] ||
                     (fox_changed && next->tiles[x] == MINE_FOXFIRE_BG_TILE &&
                      (next->attrs[x] & BG_VRAM_BANK));
    }
}

ZoomMapResult zoom_map_update(const ZoomMapRequest *request, const PanelBounds *panel,
                              uint8_t field_hidden) MINE_BANKED
{
    const ZoomCamera prior = { visible.x, visible.y }, camera = { request->x, request->y };
    const ZoomMapRow *old_rows = mine_zoom_cache.rows[visible_plane];
    ZoomMapRow *next_rows = mine_zoom_cache.rows[visible_plane ^ 1u];
    static const ZoomSpan screen_span = { 0u, ZOOM_FIELD_COLS };
    ZoomSpan entering, dirty;
    uint8_t row, tile_y, world_y, sub_y, revision = 0u;
    uint8_t sky_changed, fox_changed, roles_changed = 0u;
    uint8_t change[WORLD_W];
    ZoomMapRoles *roles = NULL;
    int8_t shift = request->x - visible.x;
    uint8_t dy = request->y - visible.y;

    if (request->x > ZOOM_DETAIL_MAX_X || request->y > ZOOM_DETAIL_MAX_Y) return ZOOM_MAP_FAILED;
    if (field_hidden) return build_hidden(request);
    if (!valid || visible.session != request->session ||
        !zoom_is_small_pan(&prior, &camera) ||
        (panel->height && (shift || dy))) return ZOOM_MAP_NEEDS_TRANSITION;

    sky_changed = request->y < SKY_ROWS && surface_change(&visible, request);
    if (sky_changed && dy) {
        const ZoomMapRoles *floor = &role_cache[WORLD_SURFACE_Y & ROLE_MASK];
        if (floor->world_y != WORLD_SURFACE_Y || floor->revision != world_row_revision(WORLD_SURFACE_Y))
            floor = NULL;
        if (zoom_surface_relief_overflow(&visible, request, floor)) return ZOOM_MAP_NEEDS_TRANSITION;
    }
    fox_changed = visible.foxfire != request->foxfire &&
                  request->y + ZOOM_FIELD_ROWS > (WORLD_LAST_LEVEL_Y + 1u - WORLD_SHALLOW_OFFSET) * ZOOM_CELL_TILES;
    if (!shift && !dy && !sky_changed && !fox_changed &&
        (visible.lift_y == request->lift_y ||
         request->x + ZOOM_FIELD_COLS <= SHAFT_X * ZOOM_CELL_TILES ||
         request->x >= (SHAFT_X + 1u) * ZOOM_CELL_TILES) &&
        visible_revision == world_render_revision()) return ZOOM_MAP_READY;

    begin_span_build(0u);
    memcpy(requested_slots, displayed_slots, BG_SLOT_BYTES);
    entering.count = shift < 0 ? -shift : shift;
    entering.first = shift < 0 ? 0u : ZOOM_FIELD_COLS - entering.count;
    uint8_t column = shift < 0 ? entering.count : 0u;
    uint8_t old_column = column + shift, retained = ZOOM_FIELD_COLS - entering.count;
    uint8_t first = cell_index[request->x + column];
    uint8_t last = cell_index[request->x + column + retained - 1u] + 1u;
    tile_y = request->y;
    world_y = cell_index[tile_y];
    sub_y = (tile_y - world_y * ZOOM_CELL_TILES) * ZOOM_CELL_TILES;
    for (row = 0u; row < ZOOM_FIELD_ROWS; ++row, ++tile_y) {
        const uint8_t old_row = row + dy;
        ZoomMapRow *next = &next_rows[row];
        if (!roles || !sub_y) {
            roles = &role_cache[world_y & ROLE_MASK];
            revision = world_row_revision(world_y);
            uint8_t fox = fox_changed && world_y >= WORLD_LAST_LEVEL_Y + 1u - WORLD_SHALLOW_OFFSET;
            roles_changed = 0u;
            if (roles_stale(roles, world_y, revision, request->lift_y)) {
                ZoomMapRoles before = *roles;
                refresh_roles(roles, world_y, revision, request->lift_y);
                if (before.world_y == world_y) {
                    compare_roles(&before, roles, first, last, fox, change);
                    roles_changed = 1u;
                }
            } else if (fox) {
                compare_roles(roles, roles, first, last, fox, change);
                roles_changed = 1u;
            }
        }
        next->revision = revision;
        if (old_row >= ZOOM_FIELD_ROWS) {
            if (!fill_entering_span(next, request, tile_y, &screen_span, roles, sub_y)) goto hide;
            write_span(next, request, row, &screen_span);
        } else {
            const ZoomMapRow *old = &old_rows[old_row];
            if (sky_changed && tile_y < SKY_ROWS) {
                dirty.first = column;
                dirty.count = retained;
                if (!fill_detail_span(next, request, tile_y, &dirty, roles, sub_y, old, shift, panel)) goto hide;
            } else {
                memcpy(&next->tiles[column], &old->tiles[old_column], retained);
                memcpy(&next->attrs[column], &old->attrs[old_column], retained);
                if (roles_changed) {
                    uint8_t x = first;
                    uint8_t stop = column + retained;
                    uint8_t edge = (x + 1u) * ZOOM_CELL_TILES - request->x;
                    uint8_t pos;
                    for (pos = column; pos < stop; pos = edge, edge += ZOOM_CELL_TILES, ++x) {
                        if (change[x]) {
                            dirty.first = pos;
                            dirty.count = (edge < stop ? edge : stop) - pos;
                            if (!fill_detail_span(next, request, tile_y, &dirty, roles, sub_y, old, shift, panel)) goto hide;
                        }
                    }
                }
            }
            if (entering.count) {
                if (!fill_entering_span(next, request, tile_y, &entering, roles, sub_y)) goto hide;
                write_span(next, request, row, &entering);
            }
        }
        sub_y += ZOOM_CELL_TILES;
        if (sub_y == ZOOM_CELL_TILES * ZOOM_CELL_TILES) {
            sub_y = 0u;
            ++world_y;
        }
    }
    publish_map(request);
    return ZOOM_MAP_READY;

hide:
    retire_row = 0u;
    hal_zoom_discard();
    return ZOOM_MAP_NEEDS_TRANSITION;
}

void zoom_map_retire(void) MINE_BANKED
{
    if (!valid || retire_row >= ZOOM_FIELD_ROWS) return;
    uint8_t *retained = mine_zoom_cache.referenced[visible_plane ^ 1u];
    if (!retire_row) memset(retained, 0, BG_SLOT_BYTES);
    reference_row(&mine_zoom_cache.rows[visible_plane][retire_row++], retained);
    reference_row(&mine_zoom_cache.rows[visible_plane][retire_row++], retained);
    if (retire_row == ZOOM_FIELD_ROWS) {
        memcpy(mine_zoom_cache.referenced[visible_plane], retained, BG_SLOT_BYTES);
    }
}

void zoom_map_restore_panel(const PanelBounds *panel) MINE_BANKED
{
    uint8_t end = panel->y + panel->height, row;
    const ZoomMapRow *lines = mine_zoom_cache.rows[visible_plane];
    for (row = panel->y; row < end; ++row) {
        const ZoomMapRow *line = &lines[row];
        uint8_t x = (visible.x + panel->x) & ZOOM_RING_MASK;
        uint8_t y = (visible.y + row) & ZOOM_RING_MASK;
        hal_panel_row(x, y, panel->width, &line->tiles[panel->x], &line->attrs[panel->x]);
    }
}

static void clear_next_object_patterns(void)
{
    uint8_t count = OBJ_SLOTS;
    ZoomObjectPattern *pattern = mine_zoom_cache.object_patterns;
    object_mark = object_plane ? 0x40u : 0x80u;
    uint8_t keep = (uint8_t)~object_mark;
    do {
        pattern->marked_high &= keep;
        ++pattern;
    } while (--count);
}

void zoom_sprites_begin(const ZoomMapRequest *request, const PanelBounds *panel) MINE_BANKED
{
    clear_next_object_patterns();
    memset(&mine_zoom_cache.object_budget, 0, sizeof mine_zoom_cache.object_budget);
    object_camera_x = (uint16_t)request->x * ZOOM_TILE_PIXELS;
    object_camera_y = (uint16_t)request->y * ZOOM_TILE_PIXELS;
    object_panel = *panel;
    hal_hold_sprites();
}

static uint8_t object_pattern(uint16_t key)
{
    uint8_t low = (uint8_t)key, high = (uint8_t)(key >> 8u);
    uint8_t start = (low ^ (high * 17u)) & (OBJ_SLOTS - 1u);
    uint8_t i = start;
    ZoomObjectPattern *const entries = mine_zoom_cache.object_patterns;
    ZoomObjectPattern *entry = entries + start;
    do {
        uint8_t old_high = entry->marked_high;
        if (entry->low == low && (old_high & (BG_PATTERN_MASK >> 8u)) == high) {
            entry->marked_high = old_high | object_mark;
            return i;
        }
        if (!(old_high & 0xc0u)) {
            zoom_upload_obj_pattern(key, i);
            entry->low = low;
            entry->marked_high = high | object_mark;
            return i;
        }
        ++entry;
        if (++i == OBJ_SLOTS) {
            i = 0u;
            entry = entries;
        }
    } while (i != start);
    return OBJ_NO_ROLE;
}

/* OBJ stamp metadata uses the same palette and flip packing as BG patterns. */
static uint8_t object_piece(const ZoomObjPiece *source, uint8_t attr, ZoomObjectPiece *piece)
{
    uint16_t packed = source->packed;
    uint8_t palette = (packed >> 11u) & PALETTE_MASK;
    uint8_t slot = object_pattern(packed & BG_PATTERN_MASK);
    if (slot == OBJ_NO_ROLE) return 0u;
    piece->x = attr & BG_FLIP_X ? 16 - source->x : source->x;
    piece->y = attr & BG_FLIP_Y ? 16 - source->y : source->y;
    piece->tile = slot;
    piece->attr = ((attr & (uint8_t)~PALETTE_MASK) | palette | OBJ_PALETTE_BANK) ^
                  ((packed & 0x4000u ? BG_FLIP_X : 0u) | (packed & 0x8000u ? BG_FLIP_Y : 0u));
    return 1u;
}

static uint8_t add_stamp(int16_t x, int16_t y, uint8_t art, uint8_t role, uint8_t attr,
                         const ZoomObjRole *stamp, const ZoomObject *compact)
{
    ZoomObjectPiece pieces[OBJ_COMPACT_LIMIT];
    ZoomObjectStamp staged = { x, y, pieces, 0u };
    uint8_t i, original_count = mine_zoom_cache.object_budget.count;
    for (i = 0u; i < stamp->count && staged.count < OBJ_COMPACT_LIMIT; ++i) {
        const ZoomObjPiece *candidate = &zoom_obj_pieces[stamp->first + i];
        int16_t piece_x = x + (attr & BG_FLIP_X ? 16 - candidate->x : candidate->x);
        int16_t piece_y = y + (attr & BG_FLIP_Y ? 16 - candidate->y : candidate->y);
        if (piece_x <= -ZOOM_TILE_PIXELS || piece_x >= ZOOM_FIELD_WIDTH ||
            piece_y <= -ZOOM_TILE_PIXELS || piece_y > ZOOM_FIELD_HEIGHT - ZOOM_TILE_PIXELS) continue;
        if (compact && (uint8_t)(piece_x + 15u - compact->x) < 15u &&
            (uint8_t)(piece_y + 23u - compact->y) < 15u) continue;
        if (!object_piece(candidate, attr, &pieces[staged.count])) return 0u;
        ++staged.count;
    }
    uint8_t count = zoom_object_stamp(&mine_zoom_cache.object_budget, &object_panel,
                                      &staged, mine_zoom_cache.object_stage);
    for (i = 0u; i < count; ++i) {
        uint8_t slot = original_count + i;
        mine_zoom_oam_roles[slot] = art;
        if (object_tags) object_tags[slot] = art;
        object_roles[slot] = role;
    }
    return count;
}

static uint8_t add_role(int16_t x, int16_t y, uint8_t art, uint8_t role, uint8_t attr)
{
    x -= object_camera_x;
    y -= object_camera_y;
    if (x <= -ZOOM_CELL_PIXELS || x >= ZOOM_FIELD_WIDTH ||
        y <= -ZOOM_CELL_PIXELS || y >= ZOOM_FIELD_HEIGHT || role == OBJ_NO_ROLE) return 0u;
    const ZoomObjRole *stamp = &zoom_obj_stamps[role];
    if (stamp->compact != OBJ_NO_ROLE && art != ART_S_CURSOR) stamp = &zoom_obj_stamps[stamp->compact];
    return add_stamp(x, y, art, role, attr, stamp, NULL);
}

uint8_t zoom_sprite_add(int16_t x, int16_t y, uint8_t art, uint8_t attr) MINE_BANKED
{
    if (art >= sizeof zoom_obj_roles) return 0u;
    return add_role(x, y, art, zoom_obj_roles[art], attr ^ zoom_obj_flip[art]);
}

uint8_t zoom_sprite_add_role(int16_t x, int16_t y, uint8_t art, uint8_t role,
                              uint8_t attr) MINE_BANKED
{
    if (role >= ZOOM_OBJ_ROLE_COUNT) return 0u;
    return add_role(x, y, art, role, attr);
}

void zoom_sprites_cache_roles(uint8_t *roles) MINE_BANKED
{
    object_tags = roles;
}

void zoom_sprites_cursor_done(void) MINE_BANKED
{
    /* Two cursor corners can share a line. Reserve their space across the
     * field so moving the cursor cannot displace a freight or threat cue. */
    object_cursor = mine_zoom_cache.object_budget.count;
    memset(mine_zoom_cache.object_budget.scanline, 2u,
           sizeof mine_zoom_cache.object_budget.scanline);
}

void zoom_sprites_reframe(const PanelBounds *panel, int16_t dx, int16_t dy) MINE_BANKED
{
    ZoomObject *sprites = mine_zoom_cache.object_stage;
    uint8_t i;
    object_panel = *panel;
    if (dx || dy) {
        for (i = 0u; i < object_cursor; ++i) {
            sprites[i].x += dx;
            sprites[i].y += dy;
        }
    }
    hal_hold_sprites();
    hal_sprites((const uint8_t *)sprites, previous_objects, previous_objects);
    memcpy(mine_zoom_oam_roles, object_tags, previous_objects);
    if (panel->height) {
        uint8_t left = panel->x * 8u, right = left + panel->width * 8u + 8u;
        uint8_t top = panel->y * 8u + 8u, bottom = top + panel->height * 8u + 8u;
        for (i = 0u; i < previous_objects; ++i, ++sprites) {
            if (sprites->x > left && sprites->x < right &&
                sprites->y > top && sprites->y < bottom) {
                hal_hide_sprite(i);
                mine_zoom_oam_roles[i] = OBJ_NO_ROLE;
            }
        }
    }
}

void zoom_sprites_base(void) MINE_BANKED
{
    object_compacts = object_atmosphere = mine_zoom_cache.object_budget.count;
    object_next_expand = 0u;
}

void zoom_sprites_resume(void) MINE_BANKED
{
    ZoomObjectBudget *budget = &mine_zoom_cache.object_budget;
    uint8_t i;
    clear_next_object_patterns();
    for (i = 0u; i < object_atmosphere; ++i) {
        mine_zoom_cache.object_patterns[mine_zoom_cache.object_stage[i].tile].marked_high |= object_mark;
    }
    for (; i < budget->count; ++i) {
        const ZoomObject *ob = &mine_zoom_cache.object_stage[i];
        uint8_t end = ob->y - 8u;
        uint8_t y = ob->y <= 16u ? 0u : ob->y - 16u;
        while (y < end) --budget->scanline[y++];
    }
    budget->count = object_atmosphere;
    hal_hold_sprites();
}

void zoom_sprites_expand(uint8_t limit) MINE_BANKED
{
    while (limit && object_next_expand < object_compacts &&
           mine_zoom_cache.object_budget.count < ZOOM_OAM_CAPACITY) {
        uint8_t i = object_next_expand++;
        uint8_t art = object_tags ? object_tags[i] : mine_zoom_oam_roles[i];
        uint8_t role = object_roles[i];
        const ZoomObjRole *stamp = &zoom_obj_stamps[role];
        if (stamp->compact == OBJ_NO_ROLE || art == ART_S_CURSOR) continue;
        const ZoomObject *small = &mine_zoom_cache.object_stage[i];
        const ZoomObjPiece *base = &zoom_obj_pieces[zoom_obj_stamps[stamp->compact].first];
        uint8_t attr = small->attr ^ ((base->packed & 0x4000u ? BG_FLIP_X : 0u) |
                                     (base->packed & 0x8000u ? BG_FLIP_Y : 0u));
        int16_t x = (int16_t)small->x - 8 - (attr & BG_FLIP_X ? 16 - base->x : base->x);
        int16_t y = (int16_t)small->y - 16 - (attr & BG_FLIP_Y ? 16 - base->y : base->y);
        add_stamp(x, y, art, role, attr, stamp, small);
        --limit;
    }
}

void zoom_sprites_mark_atmosphere(void) MINE_BANKED
{
    object_atmosphere = mine_zoom_cache.object_budget.count;
}

void zoom_sprites_present(void) MINE_BANKED
{
    uint8_t count = mine_zoom_cache.object_budget.count;
    hal_sprites((const uint8_t *)mine_zoom_cache.object_stage, count, previous_objects);
    if (previous_objects > count) {
        memset(&mine_zoom_oam_roles[count], OBJ_NO_ROLE, previous_objects - count);
    }
    previous_objects = count;
    object_plane ^= 1u;
}
