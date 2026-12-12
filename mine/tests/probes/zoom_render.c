#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "art_assets.h"
#include "hal.h"
#include "minerals.h"
#include "zoom_assets.h"
#include "zoom_objects.h"
#include "zoom_projection.h"
#include "zoom_render.h"

enum {
    MAP_SIDE = 32,
    TILE_BYTES = 16,
    TILE_COUNT = 256,
    OBJ_SLOTS = 64,
    PANEL_ROWS = 8,
    VRAM_BANK = 8,
    FLIP_X = 0x20,
    FLIP_Y = 0x40
};

typedef struct {
    uint8_t id, attr;
} MapTile;

typedef struct {
    uint8_t x, y, count;
    MapTile tiles[ZOOM_FIELD_COLS];
} MapSpan;

typedef struct {
    MapTile map;
    uint8_t pattern[TILE_BYTES];
} VisibleTile;

typedef struct {
    VisibleTile field[ZOOM_FIELD_ROWS][ZOOM_FIELD_COLS];
} VisibleFrame;

/* A synchronous transfer may never touch a displayed ring cell or a pattern
   used by one. Overlap and panel writes are copied until the camera latch. */
static MapTile ring[MAP_SIDE][MAP_SIDE];
static uint8_t bg_patterns[2][TILE_COUNT][TILE_BYTES];
static uint8_t pattern_loaded[2][TILE_COUNT];
static uint8_t expected_patterns[ZOOM_PATTERN_COUNT][TILE_BYTES];
static uint8_t expected_loaded[ZOOM_PATTERN_COUNT];
static uint8_t obj_patterns[OBJ_SLOTS][TILE_BYTES], obj_loaded[OBJ_SLOTS];
static ZoomObject oam[ZOOM_OAM_CAPACITY], staged_oam[ZOOM_OAM_CAPACITY];
static uint8_t oam_held;
static uint8_t *capture_pattern;
static uint8_t did_capture;
static MapSpan overlap[HAL_ZOOM_OVERLAP_MAX], panel_rows[PANEL_ROWS];
static unsigned overlap_count, panel_count, relief_count;
static MapSpan relief_rows[9u];
static unsigned queued_peak, rejected, discarded, bank1_uploads;
static uint8_t span_writes[MAP_SIDE][MAP_SIDE];
static uint8_t roles[WORLD_H][WORLD_W], attributes[WORLD_H][WORLD_W], revisions[WORLD_H];
static uint8_t scroll_x, scroll_y, next_x, next_y, serial, next_serial;
static uint8_t visible, next_visible, pending, panel_phase, next_panel_phase;
static unsigned latched;
static ZoomMapRoles role_cache[ZOOM_MAP_ROLE_ROWS];
static uint8_t render_revision;
static const PanelBounds no_panel = {0, 0, 0, 0};

static unsigned ring_coordinate(unsigned absolute)
{
    return absolute % MAP_SIDE;
}

static const MapTile *screen_tile(unsigned x, unsigned y)
{
    return &ring[ring_coordinate(scroll_y / 8 + y)][ring_coordinate(scroll_x / 8 + x)];
}

static void apply_span(const MapSpan *span)
{
    for (unsigned column = 0; column < span->count; ++column) {
        ring[span->y][ring_coordinate(span->x + column)] = span->tiles[column];
    }
}

static void save_span(MapSpan *span, uint8_t x, uint8_t y, uint8_t count,
                      const uint8_t *ids, const uint8_t *attrs)
{
    assert(x < MAP_SIDE && y < MAP_SIDE && count && count <= ZOOM_FIELD_COLS);
    span->x = x;
    span->y = y;
    span->count = count;
    for (unsigned column = 0; column < count; ++column) {
        span->tiles[column] = (MapTile){ids[column], attrs[column]};
    }
}

static unsigned offset_in_ring(unsigned value, unsigned origin)
{
    return ring_coordinate(value + MAP_SIDE - origin);
}

void hal_zoom_bg_span(uint8_t x, uint8_t y, uint8_t count, const uint8_t *ids,
                      const uint8_t *attrs)
{
    MapSpan span;
    save_span(&span, x, y, count, ids, attrs);
    assert(!pending);
    for (unsigned column = 0; column < count; ++column) {
        unsigned ring_x = ring_coordinate(x + column);
        assert(!visible || offset_in_ring(y, scroll_y / 8) >= ZOOM_FIELD_ROWS ||
               offset_in_ring(ring_x, scroll_x / 8) >= ZOOM_FIELD_COLS);
        ++span_writes[y][ring_x];
    }
    apply_span(&span);
}

void hal_zoom_bg_pattern(uint8_t bank, uint8_t first, uint8_t count, const uint8_t *data)
{
    assert(bank < 2 && count && (unsigned)first + count <= TILE_COUNT);
    if (capture_pattern) {
        assert(count == 1);
        memcpy(capture_pattern, data, TILE_BYTES);
        did_capture = 1;
        return;
    }
    assert(!pending);
    for (unsigned i = 0; i < count; ++i) {
        unsigned slot = first + i;
        assert(bank ? slot >= 160 : (slot != ART_HUD_FILL && slot != ART_HUD_WARNING));
        if (visible) {
            for (unsigned y = 0; y < ZOOM_FIELD_ROWS; ++y) {
                for (unsigned x = 0; x < ZOOM_FIELD_COLS; ++x) {
                    const MapTile *tile = screen_tile(x, y);
                    assert(bank != !!(tile->attr & VRAM_BANK) || slot != tile->id);
                }
            }
        }
        memcpy(bg_patterns[bank][slot], data + i * TILE_BYTES, TILE_BYTES);
        pattern_loaded[bank][slot] = 1;
        bank1_uploads += bank;
    }
}

uint8_t hal_zoom_queue_cell(uint8_t x, uint8_t y, uint8_t id, uint8_t attr)
{
    assert(visible && !pending);
    if (overlap_count == HAL_ZOOM_OVERLAP_MAX) {
        ++rejected;
        return 0;
    }
    assert(offset_in_ring(y, scroll_y / 8) < ZOOM_FIELD_ROWS);
    assert(offset_in_ring(x, scroll_x / 8) < ZOOM_FIELD_COLS);
    save_span(&overlap[overlap_count++], x, y, 1, &id, &attr);
    if (queued_peak < overlap_count) queued_peak = overlap_count;
    return 1;
}

uint8_t hal_zoom_stage_relief(uint8_t x, uint8_t y, uint8_t count,
                              const uint8_t *ids, const uint8_t *attrs)
{
    assert(!pending && !panel_phase && relief_count < 9u);
    save_span(&relief_rows[relief_count++], x, y, count, ids, attrs);
    return 1u;
}

void hal_zoom_discard(void)
{
    assert(!pending);
    overlap_count = panel_count = relief_count = 0;
    ++discarded;
}

void hal_panel_row(uint8_t x, uint8_t y, uint8_t count, const uint8_t *ids,
                   const uint8_t *attrs)
{
    assert(!pending && panel_count < PANEL_ROWS);
    save_span(&panel_rows[panel_count++], x, y, count, ids, attrs);
}

void hal_zoom_view(uint8_t scroll_x_px, uint8_t scroll_y_px, uint8_t window_y,
                   uint8_t phase, uint8_t display_serial)
{
    assert(!pending && window_y == 128);
    next_panel_phase = phase;
    next_x = scroll_x_px;
    next_y = scroll_y_px;
    next_serial = display_serial;
    next_visible = 1;
    pending = 1;
}

void hal_zoom_transition(void)
{
    hal_zoom_discard();
    next_visible = 0;
    pending = 1;
}

static void latch_frame(void)
{
    assert(pending && (!overlap_count || next_visible));
    for (unsigned i = 0; i < overlap_count; ++i) apply_span(&overlap[i]);
    for (unsigned i = 0; i < panel_count; ++i) apply_span(&panel_rows[i]);
    for (unsigned i = 0; i < relief_count; ++i) apply_span(&relief_rows[i]);
    if (!next_visible) memset(oam, 0, sizeof oam);
    if (next_visible && oam_held) memcpy(oam, staged_oam, sizeof oam);
    oam_held = 0;
    visible = next_visible;
    panel_phase = visible ? next_panel_phase : 0;
    if (visible) {
        scroll_x = next_x;
        scroll_y = next_y;
        serial = next_serial;
    }
    overlap_count = panel_count = relief_count = pending = 0;
    ++latched;
}

/* The fixture drives the canonical role and revision boundary. The renderer
   still resolves the cartridge's generated metatiles and all pattern banks. */
void render_zoom_roles(uint8_t y, uint8_t lift_y, uint8_t *ids, uint8_t *attrs)
{
    assert(y < WORLD_H);
    memcpy(ids, roles[y], WORLD_W);
    memcpy(attrs, attributes[y], WORLD_W);
    if (ids[SHAFT_X] == ART_SHAFT_A && y < lift_y) ids[SHAFT_X] = ART_CABLE_EVEN;
}

uint8_t world_row_revision(uint8_t y)
{
    assert(y < WORLD_H);
    return revisions[y];
}

uint8_t world_render_revision(void)
{
    return render_revision;
}

void hal_zoom_obj_pattern(uint8_t bank, uint8_t first, uint8_t count, const uint8_t *data)
{
    assert(bank == 1 && count && (unsigned)first + count <= OBJ_SLOTS);
    assert(oam_held && !pending);
    for (unsigned slot = first; slot < (unsigned)first + count; ++slot) {
        if (visible) {
            for (unsigned i = 0; i < ZOOM_OAM_CAPACITY && oam[i].y; ++i) {
                assert(oam[i].tile != slot);
            }
        }
        memcpy(obj_patterns[slot], data + (slot - first) * TILE_BYTES, TILE_BYTES);
        obj_loaded[slot] = 1;
    }
}

void hal_hold_sprites(void)
{
    assert(!pending);
    if (!oam_held) memcpy(staged_oam, oam, sizeof oam);
    oam_held = 1;
}

void hal_sprite(uint8_t index, uint8_t x, uint8_t y, uint8_t tile, uint8_t attr)
{
    assert(oam_held && !pending && index < ZOOM_OAM_CAPACITY);
    assert(!y || (tile < OBJ_SLOTS && obj_loaded[tile]));
    staged_oam[index] = (ZoomObject){.x = x, .y = y, .tile = tile, .attr = attr};
}

void hal_sprites(const uint8_t *native_objects, uint8_t count, uint8_t prior_count)
{
    uint8_t i = 0;
    for (; i < count; ++i, native_objects += 4u) {
        hal_sprite(i, native_objects[1], native_objects[0], native_objects[2], native_objects[3]);
    }
    for (; i < prior_count; ++i) hal_sprite(i, 0u, 0u, 0u, 0u);
}

void hal_hide_sprite(uint8_t index)
{
    hal_sprite(index, 0u, 0u, 0u, 0u);
}

static void set_role(unsigned x, unsigned y, uint8_t role, uint8_t attr)
{
    roles[y][x] = role;
    attributes[y][x] = attr;
    ++revisions[y];
    ++render_revision;
}

static void seed_roles(unsigned seed)
{
    static const uint8_t terrain[] = {
        ART_AIR, ART_AIR_STRUT, ART_ROCK_A, ART_ROCK_B, ART_ROCK_CAP_A, ART_ROCK_BEDROCK,
        ART_ORE_LOW_A, ART_ORE_HIGH_B, ART_RAIL_B, ART_RAIL_SWITCH, ART_GALLERY_FLOOR,
        ART_GALLERY_BEAM, ART_LAMP, ART_RUBBLE, ART_BUILD_DRILL, ART_FAST_TRACK_ARC_CAP,
        ART_SOIL_A, ART_BEDDING_C, ART_SLATE_FACE_A, ART_IRON_FACE_B, ART_ORE_CLEAVABLE
    };
    for (unsigned y = 0; y < WORLD_H; ++y) {
        for (unsigned x = 0; x < WORLD_W; ++x) {
            unsigned variation = (x * 9 + y * 11 + seed) % sizeof terrain;
            uint8_t role = terrain[variation];
            uint8_t attr = (variation % 6 + 1) | ((x + y) % 3 == 0 ? FLIP_X : 0);
            if (y <= WORLD_SURFACE_Y) role = ART_SURFACE_SKY;
            if (y > WORLD_SURFACE_Y && x == SHAFT_X) role = ART_SHAFT_A;
            set_role(x, y, role, attr);
        }
    }
}

static const uint8_t *atlas_pattern(uint16_t index)
{
    assert(index < ZOOM_PATTERN_COUNT);
    if (!expected_loaded[index]) {
        did_capture = 0;
        capture_pattern = expected_patterns[index];
        zoom_upload_bg_pattern(index, 0, 0);
        assert(did_capture);
        capture_pattern = NULL;
        expected_loaded[index] = 1;
    }
    return expected_patterns[index];
}

static uint8_t relief_override = 0xffu;

static ZoomTile expected_tile(const ZoomMapRequest *request, unsigned x, unsigned y,
                              uint8_t *attr)
{
    unsigned abs_x = request->x + x, abs_y = request->y + y;
    unsigned world_x = abs_x / 3, world_y = abs_y / 3;
    unsigned sub_x = abs_x % 3, sub_y = abs_y % 3;
    uint8_t role = roles[world_y][world_x], base = attributes[world_y][world_x];
    ZoomTile packed;
    if (world_x == SHAFT_X && role == ART_SHAFT_A && world_y < request->lift_y) {
        role = ART_CABLE_EVEN;
    }
    if (role == MINE_FOXFIRE_BG_TILE && (base & VRAM_BANK)) {
        role = request->foxfire ? ART_ORE_FOXFIRE_GLINT : ART_ORE_FOXFIRE;
    }
    if (world_y <= WORLD_SURFACE_Y && (role == ART_SURFACE_SKY || role == ART_SURFACE_FLOOR)) {
        unsigned relief = relief_override == 0xffu ? request->y / 2 : relief_override;
        packed = zoom_surface_tile(request->settlement, abs_x, abs_y, relief < 2 ? relief : 2,
                                   request->night);
    } else {
        unsigned column = base & FLIP_X ? 2 - sub_x : sub_x;
        packed = zoom_bg_cells[zoom_bg_roles[role]][sub_y * 3 + column];
    }
    uint8_t override = (packed >> 11) & 7;
    unsigned x_flip = !!(base & FLIP_X) != !!(packed & 0x4000);
    *attr = (override ? override : base & 7) | (x_flip ? FLIP_X : 0) |
            (packed & 0x8000 ? FLIP_Y : 0);
    return packed & 0x7ff;
}

static int in_panel(const PanelBounds *panel, unsigned x, unsigned y)
{
    return panel && x >= panel->x && x < panel->x + panel->width &&
           y >= panel->y && y < panel->y + panel->height;
}

static uint8_t panel_marker(unsigned x, unsigned y)
{
    return (uint8_t)(20 + x + y);
}

static void assert_frame(const ZoomMapRequest *request, const PanelBounds *panel)
{
    assert(visible && !pending && panel_phase == !!(panel && panel->height));
    assert(scroll_x == (uint8_t)(request->x * 8) && scroll_y == (uint8_t)(request->y * 8));
    for (unsigned y = 0; y < ZOOM_FIELD_ROWS; ++y) {
        for (unsigned x = 0; x < ZOOM_FIELD_COLS; ++x) {
            const MapTile *tile = screen_tile(x, y);
            if (in_panel(panel, x, y)) {
                assert(tile->id == panel_marker(x, y) && tile->attr == VRAM_BANK);
                continue;
            }
            unsigned bank = !!(tile->attr & VRAM_BANK);
            uint8_t attr;
            ZoomTile index = expected_tile(request, x, y, &attr);
            assert((tile->attr & ~VRAM_BANK) == attr);
            assert(pattern_loaded[bank][tile->id]);
            assert(memcmp(bg_patterns[bank][tile->id], atlas_pattern(index), TILE_BYTES) == 0);
        }
    }
}

static void read_frame(VisibleFrame *out)
{
    assert(visible);
    for (unsigned y = 0; y < ZOOM_FIELD_ROWS; ++y) {
        for (unsigned x = 0; x < ZOOM_FIELD_COLS; ++x) {
            const MapTile *tile = screen_tile(x, y);
            VisibleTile *cell = &out->field[y][x];
            cell->map = *tile;
            memcpy(cell->pattern, bg_patterns[!!(tile->attr & VRAM_BANK)][tile->id], TILE_BYTES);
        }
    }
}

static void assert_unchanged(const VisibleFrame *previous)
{
    VisibleFrame current;
    read_frame(&current);
    assert(memcmp(&current, previous, sizeof current) == 0);
}

static unsigned ring_writes(void)
{
    unsigned count = 0;
    for (unsigned y = 0; y < MAP_SIDE; ++y) {
        for (unsigned x = 0; x < MAP_SIDE; ++x) count += span_writes[y][x];
    }
    return count;
}

static ZoomMapResult update(const ZoomMapRequest *request, const PanelBounds *panel)
{
    assert(!pending);
    memset(span_writes, 0, sizeof span_writes);
    return zoom_map_update(request, panel, !visible);
}

static void present(const ZoomMapRequest *request, const PanelBounds *panel)
{
    VisibleFrame previous;
    uint8_t previous_serial = serial;
    if (visible) read_frame(&previous);
    hal_zoom_view((uint8_t)(request->x * 8), (uint8_t)(request->y * 8), 128,
                  panel && panel->height, (uint8_t)(serial + 1));
    assert(serial == previous_serial);
    if (visible) assert_unchanged(&previous);
    latch_frame();
    assert(serial == (uint8_t)(previous_serial + 1));
    assert_frame(request, panel);
    /* Exercise interrupted and completed retirement between field updates. */
    for (unsigned i = 0; i < (serial % 2 ? 9u : 2u); ++i) zoom_map_retire();
}

static void hide(void)
{
    hal_zoom_transition();
    latch_frame();
    assert(!visible);
}

static void rebuild(const ZoomMapRequest *request)
{
    for (unsigned chunk = 0; chunk < 4; ++chunk) {
        assert(update(request, &no_panel) == (chunk == 3 ? ZOOM_MAP_READY : ZOOM_MAP_BUILDING));
        assert(ring_writes() == 4 * ZOOM_FIELD_COLS && !visible && !pending && !overlap_count);
    }
    present(request, &no_panel);
}

static void assert_entering(const ZoomMapRequest *old, const ZoomMapRequest *next)
{
    uint8_t expected[MAP_SIDE][MAP_SIDE] = {{0}};
    for (unsigned y = next->y; y < next->y + ZOOM_FIELD_ROWS; ++y) {
        for (unsigned x = next->x; x < next->x + ZOOM_FIELD_COLS; ++x) {
            if (x < old->x || x >= old->x + ZOOM_FIELD_COLS ||
                y < old->y || y >= old->y + ZOOM_FIELD_ROWS) {
                expected[ring_coordinate(y)][ring_coordinate(x)] = 1;
            }
        }
    }
    assert(memcmp(expected, span_writes, sizeof expected) == 0);
}

static void pan(ZoomMapRequest *request, unsigned x, unsigned y)
{
    ZoomMapRequest old = *request;
    VisibleFrame previous;
    read_frame(&previous);
    request->x = x;
    request->y = y;
    assert(update(request, &no_panel) == ZOOM_MAP_READY);
    assert_entering(&old, request);
    assert(!overlap_count);
    assert_unchanged(&previous);
    present(request, &no_panel);
}

static void wraps_and_reversals(void)
{
    ZoomMapRequest request = {12, 16, 1, 7, 0, 0, 0};
    static const uint8_t diagonal[][2] = {
        {27, 27}, {30, 30}, {31, 31}, {32, 32}, {35, 35}, {32, 32}, {31, 31},
        {30, 32}, {32, 30}, {33, 30}, {33, 32}
    };
    seed_roles(7);
    zoom_map_invalidate(role_cache);
    zoom_map_retire();
    assert(zoom_map_update(&request, &no_panel, 0) == ZOOM_MAP_NEEDS_TRANSITION);
    rebuild(&request);
    pan(&request, 13, 16);
    pan(&request, 13, 17);
    pan(&request, 12, 16);
    pan(&request, 12, 19);
    pan(&request, 15, 19);
    assert(update(&request, &no_panel) == ZOOM_MAP_READY && !ring_writes() && !overlap_count);
    request.y = diagonal[0][1];
    assert(update(&request, &no_panel) == ZOOM_MAP_NEEDS_TRANSITION && !ring_writes());
    request.x = diagonal[0][0];
    assert(update(&request, &no_panel) == ZOOM_MAP_NEEDS_TRANSITION && !ring_writes());
    hide();
    rebuild(&request);
    for (unsigned i = 1; i < sizeof diagonal / sizeof *diagonal; ++i) {
        pan(&request, diagonal[i][0], diagonal[i][1]);
    }
    assert(bank1_uploads > 0);
    hide();
}

static void latest_hidden_request(void)
{
    ZoomMapRequest request = {30, 149, 2, 56, 0, 0, 0};
    const ZoomMapRequest target = {ZOOM_DETAIL_MAX_X, ZOOM_DETAIL_MAX_Y, 3, 57, 0, 1, 0};
    const uint8_t before = serial;
    assert(update(&request, &no_panel) == ZOOM_MAP_BUILDING);
    assert(update(&request, &no_panel) == ZOOM_MAP_BUILDING);
    /* A new session can reuse the same camera origin. */
    ++request.session;
    seed_roles(31);
    assert(update(&request, &no_panel) == ZOOM_MAP_BUILDING);
    assert(span_writes[ring_coordinate(request.y)][ring_coordinate(request.x)] == 1);
    request = target;
    set_role(WORLD_W - 2, request.y / 3 + 1, MINE_FOXFIRE_BG_TILE, VRAM_BANK | ART_P_VIOLET);
    assert(update(&request, &no_panel) == ZOOM_MAP_BUILDING);
    assert(update(&request, &no_panel) == ZOOM_MAP_BUILDING);
    set_role(WORLD_W - 1, request.y / 3, MINE_FOXFIRE_BG_TILE, VRAM_BANK | ART_P_VIOLET);
    assert(update(&request, &no_panel) == ZOOM_MAP_BUILDING);
    assert(span_writes[ring_coordinate(request.y)][ring_coordinate(request.x)] == 1);
    for (unsigned chunk = 1; chunk < 4; ++chunk) {
        assert(update(&request, &no_panel) == (chunk == 3 ? ZOOM_MAP_READY : ZOOM_MAP_BUILDING));
    }
    assert(!visible && serial == before);
    present(&request, &no_panel);
    pan(&request, request.x - 1, request.y - 1);
    pan(&request, ZOOM_DETAIL_MAX_X, ZOOM_DETAIL_MAX_Y);

    /* Glint changes a row without a canonical world revision. */
    VisibleFrame previous;
    read_frame(&previous);
    request.foxfire = 0;
    assert(update(&request, &no_panel) == ZOOM_MAP_READY);
    assert(!ring_writes() && overlap_count);
    assert_unchanged(&previous);
    present(&request, &no_panel);

    ++request.session;
    seed_roles(61);
    assert(update(&request, &no_panel) == ZOOM_MAP_NEEDS_TRANSITION);
    assert(!ring_writes() && !overlap_count);
    hide();
    rebuild(&request);
    hide();
}

static void hidden_revision_rewinds(void)
{
    const ZoomMapRequest request = {14, 28, 4, 8, 0, 0, 0};
    assert(update(&request, &no_panel) == ZOOM_MAP_BUILDING);
    assert(update(&request, &no_panel) == ZOOM_MAP_BUILDING);
    set_role(8, 10, ART_ORE_HIGH_B, ART_P_COPPER | FLIP_X);
    assert(update(&request, &no_panel) == ZOOM_MAP_BUILDING);
    /* Rows 0 and 1 still cover the previous logical row. */
    assert(!span_writes[28][request.x] && !span_writes[29][request.x]);
    assert(span_writes[30][request.x] == 1 && ring_writes() == 4 * ZOOM_FIELD_COLS);
    assert(update(&request, &no_panel) == ZOOM_MAP_BUILDING);
    assert(update(&request, &no_panel) == ZOOM_MAP_BUILDING);
    assert(update(&request, &no_panel) == ZOOM_MAP_READY);
    assert(ring_writes() == 2 * ZOOM_FIELD_COLS);
    present(&request, &no_panel);
    hide();
}

static void projection_disjoint_spans(void)
{
    const ZoomCamera center = {20, 32}, left = {0, 32}, right = {40, 32};
    ZoomSpan span;
    zoom_entering_span(&center, &left, 5, &span);
    assert(span.first == 0 && span.count == ZOOM_FIELD_COLS);
    zoom_entering_span(&center, &right, 5, &span);
    assert(span.first == 0 && span.count == ZOOM_FIELD_COLS);
}

static void stage_panel(const ZoomMapRequest *request, const PanelBounds *panel)
{
    for (unsigned y = panel->y; y < panel->y + panel->height; ++y) {
        uint8_t ids[ZOOM_FIELD_COLS], attrs[ZOOM_FIELD_COLS];
        for (unsigned x = 0; x < panel->width; ++x) {
            ids[x] = panel_marker(panel->x + x, y);
            attrs[x] = VRAM_BANK;
        }
        hal_panel_row(ring_coordinate(request->x + panel->x), ring_coordinate(request->y + y),
                      panel->width, ids, attrs);
    }
}

static void dirty_tiles_and_panel_restore(void)
{
    const PanelBounds panel = {5, 5, 12, 6};
    ZoomMapRequest request = {26, 26, 4, 8, 0, 0, 0};
    VisibleFrame previous;
    const unsigned role_y = 11;
    set_role(9, role_y, ART_ROCK_A, ART_P_SLATE);
    set_role(11, role_y, ART_ROCK_A, ART_P_SHALE);
    rebuild(&request);

    /* An attribute-only update keeps its tile ID and pattern. */
    read_frame(&previous);
    set_role(9, role_y, ART_ROCK_A, ART_P_COPPER);
    assert(update(&request, &no_panel) == ZOOM_MAP_READY);
    assert(!ring_writes() && overlap_count == 9);
    for (unsigned i = 0; i < overlap_count; ++i) {
        const MapSpan *change = &overlap[i];
        const MapTile *old = &ring[change->y][change->x];
        assert(old->id == change->tiles[0].id && old->attr != change->tiles[0].attr);
    }
    assert_unchanged(&previous);
    present(&request, &no_panel);

    /* Both the panel and its backing cross the ring's right and lower edges. */
    stage_panel(&request, &panel);
    present(&request, &panel);
    ZoomMapRequest pan_request = request;
    ++pan_request.x;
    assert(update(&pan_request, &panel) == ZOOM_MAP_NEEDS_TRANSITION && !ring_writes());

    read_frame(&previous);
    set_role(9, role_y, ART_RAIL_SWITCH, ART_P_BRASS);
    set_role(11, role_y, ART_ORE_HIGH_B, ART_P_COPPER | FLIP_X);
    assert(update(&request, &panel) == ZOOM_MAP_READY && !ring_writes());
    assert(overlap_count && overlap_count <= 9);
    for (unsigned i = 0; i < overlap_count; ++i) {
        const MapSpan *change = &overlap[i];
        assert(!in_panel(&panel, offset_in_ring(change->x, scroll_x / 8),
                         offset_in_ring(change->y, scroll_y / 8)));
    }
    assert_unchanged(&previous);
    present(&request, &panel);

    read_frame(&previous);
    set_role(11, role_y, ART_FAST_TRACK_ARC_CAP, ART_P_BRASS);
    assert(update(&request, &panel) == ZOOM_MAP_READY && !overlap_count);
    zoom_map_restore_panel(&panel);
    assert(panel_count == panel.height);
    assert_unchanged(&previous);
    present(&request, &no_panel);
    hide();
}

static void full_queue_latches(void)
{
    const ZoomMapRequest request = {31, 30, 5, 9, 0, 0, 0};
    for (unsigned x = 10; x < 13; ++x) set_role(x, 11, ART_ROCK_A, ART_P_SHALE);
    rebuild(&request);
    VisibleFrame previous;
    read_frame(&previous);
    for (unsigned x = 10; x < 13; ++x) set_role(x, 11, ART_ROCK_A, ART_P_COPPER);
    assert(update(&request, &no_panel) == ZOOM_MAP_READY);
    /* Two columns of the clipped first cell, plus two whole 3×3 cells. */
    assert(!ring_writes() && overlap_count == HAL_ZOOM_OVERLAP_MAX);
    assert_unchanged(&previous);
    present(&request, &no_panel);
    hide();
}

static void queue_saturation_and_recovery(void)
{
    ZoomMapRequest request = {28, 30, 5, 9, 0, 0, 0};
    VisibleFrame previous;
    for (unsigned x = 9; x < 16; ++x) set_role(x, 11, ART_AIR, ART_P_SLATE);
    rebuild(&request);
    read_frame(&previous);

    for (unsigned x = 9; x < 16; ++x) set_role(x, 11, ART_RAIL_SWITCH, ART_P_BRASS);
    ++request.x;
    ++request.y;
    unsigned failures = rejected, aborts = discarded;
    assert(update(&request, &no_panel) == ZOOM_MAP_NEEDS_TRANSITION);
    assert(rejected == failures + 1 && discarded == aborts + 1);
    assert(queued_peak == HAL_ZOOM_OVERLAP_MAX && !overlap_count && !panel_count);
    assert(ring_writes() > 0);
    assert_unchanged(&previous);
    hal_zoom_transition();
    assert_unchanged(&previous);
    latch_frame();
    assert(!visible);
    rebuild(&request);
    pan(&request, request.x - 1, request.y + 1);
    hide();
}

static void active_dynamics(void)
{
    ZoomMapRequest request = {26, 132, 6, 46, 0, 0, 0};
    rebuild(&request);
    VisibleFrame previous;
    read_frame(&previous);
    ++request.lift_y;
    assert(update(&request, &no_panel) == ZOOM_MAP_READY);
    assert(!ring_writes() && overlap_count > 0 && overlap_count <= 9);
    assert_unchanged(&previous);
    present(&request, &no_panel);
    pan(&request, 26, 135);
    pan(&request, 29, 136);
    ZoomMapRequest old = request;
    read_frame(&previous);
    --request.lift_y;
    --request.x;
    assert(update(&request, &no_panel) == ZOOM_MAP_READY && overlap_count);
    assert_entering(&old, &request);
    assert_unchanged(&previous);
    present(&request, &no_panel);
    hide();

    request = (ZoomMapRequest){1, 5, 7, 5, 0, 0, 0};
    set_role(2, WORLD_SURFACE_Y, ART_SURFACE_FLOOR, ART_P_BRASS);
    set_role(3, WORLD_SURFACE_Y, ART_CRANE_POST, ART_P_BRASS);
    rebuild(&request);
    read_frame(&previous);
    request.settlement = 2;
    request.night = 1;
    ZoomMapResult result = update(&request, &no_panel);
    assert_unchanged(&previous);
    if (result == ZOOM_MAP_READY) {
        assert(overlap_count);
        present(&request, &no_panel);
    } else {
        assert(result == ZOOM_MAP_NEEDS_TRANSITION && !overlap_count);
        hide();
        rebuild(&request);
    }
    hide();
}

static unsigned assert_oam(const PanelBounds *panel)
{
    unsigned count = 0, lines[ZOOM_FIELD_HEIGHT] = {0};
    for (unsigned i = 0; i < ZOOM_OAM_CAPACITY; ++i) {
        const ZoomObject *entry = &oam[i];
        if (!entry->y) {
            assert(!entry->x && !entry->tile && !entry->attr);
            continue;
        }
        assert(i == count++ && entry->x > 0 && entry->x <= 167 && entry->y < 137);
        assert(entry->attr & VRAM_BANK);
        for (int y = (int)entry->y - 16; y < (int)entry->y - 8; ++y) {
            if (y < 0) continue;
            assert(y < ZOOM_OAM_FIELD_HEIGHT && ++lines[y] <= ZOOM_OAM_LINE_LIMIT);
            for (int x = (int)entry->x - 8; x < entry->x; ++x) {
                if (x >= 0 && x < ZOOM_FIELD_WIDTH) assert(!in_panel(panel, x / 8, y / 8));
            }
        }
    }
    return count;
}

static unsigned add_at(const ZoomMapRequest *request, int x, int y, uint8_t art, uint8_t attr)
{
    return zoom_sprite_add((int16_t)(request->x * 8 + x), (int16_t)(request->y * 8 + y), art, attr);
}

static const ZoomObjPiece *compact_piece(uint8_t art)
{
    const ZoomObjRole *full = &zoom_obj_stamps[zoom_obj_roles[art]];
    const ZoomObjRole *small = full->compact == ZOOM_OBJ_NO_ROLE ? full : &zoom_obj_stamps[full->compact];
    assert(small->count == 1);
    return &zoom_obj_pieces[small->first];
}

/* Position the one-piece cue by its visible footprint, independent of its
   authored pivot. Verify both the legacy orientation and the atlas flips. */
static unsigned add_compact(const ZoomMapRequest *request, int x, int y, uint8_t art,
                            uint8_t attr)
{
    const ZoomObjPiece *piece = compact_piece(art);
    uint8_t flipped = attr ^ zoom_obj_flip[art];
    int offset_x = flipped & FLIP_X ? 16 - piece->x : piece->x;
    int offset_y = flipped & FLIP_Y ? 16 - piece->y : piece->y;
    return add_at(request, x - offset_x, y - offset_y, art, attr);
}

static void assert_compact(unsigned i, int x, int y, uint8_t art, uint8_t attr)
{
    const ZoomObjPiece *piece = compact_piece(art);
    const ZoomObject *entry = &oam[i];
    unsigned palette = (piece->packed >> 11) & 7;
    uint8_t expected = ((attr ^ zoom_obj_flip[art]) & ~7) | palette | VRAM_BANK;
    if (piece->packed & ZOOM_TILE_FLIP_X) expected ^= FLIP_X;
    if (piece->packed & ZOOM_TILE_FLIP_Y) expected ^= FLIP_Y;
    assert(entry->x == x + 8 && entry->y == y + 16 && entry->attr == expected);
    assert(memcmp(obj_patterns[entry->tile], atlas_pattern(piece->packed & ZOOM_TILE_PATTERN_MASK),
                  TILE_BYTES) == 0);
}

static unsigned assert_full_at(int x, int y, uint8_t art, uint8_t attr)
{
    uint8_t flip = (attr ^ zoom_obj_flip[art]) & (FLIP_X | FLIP_Y);
    const ZoomObjPiece *compact = compact_piece(art);
    x -= flip & FLIP_X ? 16 - compact->x : compact->x;
    y -= flip & FLIP_Y ? 16 - compact->y : compact->y;

    const ZoomObjRole *full = &zoom_obj_stamps[zoom_obj_roles[art]];
    for (unsigned i = 0; i < full->count; ++i) {
        const ZoomObjPiece *piece = &zoom_obj_pieces[full->first + i];
        unsigned px = x + (flip & FLIP_X ? 16 - piece->x : piece->x) + 8;
        unsigned py = y + (flip & FLIP_Y ? 16 - piece->y : piece->y) + 16;
        uint8_t flags = flip | VRAM_BANK | ((piece->packed >> 11) & 7u);
        if (piece->packed & ZOOM_TILE_FLIP_X) flags ^= FLIP_X;
        if (piece->packed & ZOOM_TILE_FLIP_Y) flags ^= FLIP_Y;
        unsigned matches = 0;
        for (unsigned slot = 0; slot < ZOOM_OAM_CAPACITY && oam[slot].y; ++slot) {
            const ZoomObject *entry = &oam[slot];
            const uint8_t *pattern = atlas_pattern(piece->packed & ZOOM_TILE_PATTERN_MASK);
            matches += entry->x == px && entry->y == py && entry->attr == flags &&
                       memcmp(obj_patterns[entry->tile], pattern, TILE_BYTES) == 0;
        }
        assert(matches == 1);
    }
    return full->count;
}

static void object_pressure(void)
{
    const uint8_t cues[] = {
        ART_S_CART_LOAD_HIGH, ART_S_LIFT_CARGO, ART_S_ENEMY_R0, ART_S_OOZE0,
        ART_S_VINE0, ART_S_TURRET_FIRE_L, ART_S_ARC_PULSE0
    };
    const PanelBounds panel = {4, 4, 4, 3};
    ZoomMapRequest request = {34, 137, 8, 50, 0, 0, 0};
    rebuild(&request);

    zoom_sprites_begin(&request, &no_panel);
    assert(!add_at(&request, -24, 16, ART_S_CURSOR, ART_O_ICE));
    assert(!add_at(&request, 160, 16, ART_S_CURSOR, ART_O_ICE));
    assert(!add_at(&request, 8, -24, ART_S_CURSOR, ART_O_ICE));
    assert(!add_at(&request, 8, 128, ART_S_CURSOR, ART_O_ICE));
    assert(!add_at(&request, 8, 16, sizeof zoom_obj_roles, ART_O_ICE));
    unsigned unassigned = 0;
    while (unassigned < sizeof zoom_obj_roles && zoom_obj_roles[unassigned] != ZOOM_OBJ_NO_ROLE) {
        ++unassigned;
    }
    assert(unassigned < sizeof zoom_obj_roles);
    assert(!add_at(&request, 8, 16, unassigned, ART_O_ICE));
    unsigned corners = add_at(&request, 8, 16, ART_S_CURSOR, ART_O_ICE);
    assert(corners == 4);
    zoom_sprites_cursor_done();
    for (unsigned i = 0; i < sizeof cues; ++i) {
        assert(add_compact(&request, 32 + i * 16, 24, cues[i], ART_O_BRASS) == 1);
    }
    assert(add_compact(&request, 159, 24, ART_S_TURRET_FIRE_R, ART_O_MINT) == 1);
    assert(add_compact(&request, -7, -7, ART_S_CART_LOAD_HIGH, ART_O_BRASS) == 1);
    assert(!add_compact(&request, 0, 121, ART_S_TURRET_FIRE_R, ART_O_MINT));
    /* Check clipping and cue reservations before full-pose replacement. */
    zoom_sprites_present();
    assert(!oam[0].y);
    present(&request, &no_panel);
    assert(assert_oam(&no_panel) == corners + sizeof cues + 2);
    for (unsigned i = 0; i < sizeof cues; ++i)
        assert_compact(corners + i, 32 + i * 16, 24, cues[i], ART_O_BRASS);
    assert_compact(corners + sizeof cues, 159, 24, ART_S_TURRET_FIRE_R, ART_O_MINT);
    assert_compact(corners + sizeof cues + 1, -7, -7, ART_S_CART_LOAD_HIGH, ART_O_BRASS);
    ZoomObject previous[ZOOM_OAM_CAPACITY];
    memcpy(previous, oam, sizeof previous);
    zoom_sprites_begin(&request, &no_panel);
    for (unsigned y = 0; y < 4; ++y) {
        for (unsigned x = 0; x < ZOOM_OAM_LINE_LIMIT; ++x) {
            assert(add_compact(&request, 24 + x * 8, 32 + y * 16,
                               ART_S_CART_LOAD_HIGH, ART_O_BRASS) == 1);
        }
        assert(!add_compact(&request, 136, 32 + y * 16, ART_S_TURRET_FIRE_R, ART_O_MINT));
    }
    assert(!add_compact(&request, 0, 120, ART_S_ARC_PULSE0, ART_O_MINT));
    assert(!add_at(&request, 24, 112, ART_S_PLUME0, ART_O_BRASS));
    zoom_sprites_detail();
    zoom_sprites_present();
    assert(memcmp(previous, oam, sizeof previous) == 0);
    present(&request, &no_panel);
    assert(assert_oam(&no_panel) == ZOOM_OAM_CAPACITY);

    zoom_sprites_begin(&request, &panel);
    assert(!add_compact(&request, 32, 32, ART_S_TURRET_FIRE_R, ART_O_MINT));
    assert(!add_compact(&request, 25, 32, ART_S_TURRET_FIRE_R, ART_O_MINT));
    assert(add_compact(&request, 24, 32, ART_S_TURRET_FIRE_R, ART_O_MINT) == 1);
    assert(add_compact(&request, 64, 32, ART_S_CART_LOAD_HIGH, ART_O_BRASS | FLIP_Y) == 1);
    zoom_sprites_present();
    stage_panel(&request, &panel);
    present(&request, &panel);
    assert(assert_oam(&panel) == 2);
    assert_compact(0, 24, 32, ART_S_TURRET_FIRE_R, ART_O_MINT);
    assert_compact(1, 64, 32, ART_S_CART_LOAD_HIGH, ART_O_BRASS | FLIP_Y);
    hide();
}

static void reuse_detail_frame(void)
{
    static uint8_t tags[ZOOM_OAM_CAPACITY];
    const PanelBounds panel = {4, 4, 4, 3};
    const ZoomMapRequest request = { 17, 123, 6, 0, 0, 0, 0 };
    ZoomObject base[ZOOM_OAM_CAPACITY];
    rebuild(&request);
    zoom_sprites_cache_roles(tags);
    zoom_sprites_begin(&request, &no_panel);
    assert(add_at(&request, 32, 16, ART_S_CURSOR, ART_O_ICE) == 4);
    zoom_sprites_cursor_done();
    assert(add_compact(&request, 40, 32, ART_S_CART_LOAD_HIGH, ART_O_BRASS) == 1);
    assert(add_compact(&request, 88, 32, ART_S_TURRET_FIRE_R, ART_O_MINT) == 1);
    zoom_sprites_detail();
    zoom_sprites_present();
    present(&request, &no_panel);
    unsigned base_count = assert_oam(&no_panel);
    assert(base_count == 4 + assert_full_at(40, 32, ART_S_CART_LOAD_HIGH, ART_O_BRASS) +
                            assert_full_at(88, 32, ART_S_TURRET_FIRE_R, ART_O_MINT));
    memcpy(base, oam, sizeof base);

    zoom_sprites_reframe(&panel, 0, 0);
    stage_panel(&request, &panel);
    present(&request, &panel);
    assert(!oam[3].y);
    for (unsigned i = 4; i < base_count; ++i) {
        if (base[i].x > 32 && base[i].x < 72 && base[i].y > 40 && base[i].y < 64)
            assert(!oam[i].y);
        else assert(memcmp(&oam[i], &base[i], sizeof(ZoomObject)) == 0);
    }

    zoom_map_restore_panel(&panel);
    zoom_sprites_reframe(&no_panel, 24, 24);
    present(&request, &no_panel);
    for (unsigned i = 0; i < 4; ++i) {
        assert(oam[i].x == base[i].x + 24 && oam[i].y == base[i].y + 24);
        assert(oam[i].tile == base[i].tile && oam[i].attr == base[i].attr);
    }
    assert(memcmp(&oam[4], &base[4], sizeof base - 4 * sizeof(ZoomObject)) == 0);
    assert(assert_oam(&no_panel) == base_count);
    memcpy(base, oam, sizeof base);

    zoom_sprites_resume();
    assert(add_at(&request, 40, 8, ART_S_PLUME0, ART_O_SOOT));
    zoom_sprites_present();
    present(&request, &no_panel);
    zoom_sprites_resume();
    zoom_sprites_present();
    present(&request, &no_panel);
    assert(assert_oam(&no_panel) == base_count);
    assert(memcmp(oam, base, sizeof base) == 0);

    zoom_sprites_begin(&request, &no_panel);
    assert(add_at(&request, 56, 40, ART_S_CURSOR, ART_O_ICE) == 4);
    zoom_sprites_cursor_done();
    assert(add_compact(&request, 40, 32, ART_S_CART_LOAD_HIGH, ART_O_BRASS) == 1);
    assert(add_compact(&request, 88, 32, ART_S_TURRET_FIRE_R, ART_O_MINT) == 1);
    zoom_sprites_detail();
    zoom_sprites_present();
    present(&request, &no_panel);
    assert(assert_oam(&no_panel) == base_count);
    assert_full_at(40, 32, ART_S_CART_LOAD_HIGH, ART_O_BRASS);
    assert_full_at(88, 32, ART_S_TURRET_FIRE_R, ART_O_MINT);
    zoom_sprites_cache_roles(NULL);
    hide();
}

static void full_stamp_falls_back_under_scanline_pressure(void)
{
    const ZoomMapRequest request = {17, 123, 6, 0, 0, 0, 0};
    rebuild(&request);
    zoom_sprites_begin(&request, &no_panel);
    assert(add_at(&request, 8, 16, ART_S_CURSOR, ART_O_ICE) == 4);
    zoom_sprites_cursor_done();

    /* Four cages share the same scanlines. Two full cages and two compact
       cages exactly fill the eight slots reserved after the reticle. */
    for (unsigned i = 0; i < 4; ++i)
        assert(add_compact(&request, 24 + i * 32, 33, ART_S_LIFT_L, ART_O_BRASS) == 1);
    zoom_sprites_detail();
    zoom_sprites_present();
    present(&request, &no_panel);

    assert(assert_oam(&no_panel) == 6 + assert_full_at(24, 33, ART_S_LIFT_L, ART_O_BRASS) +
                                       assert_full_at(56, 33, ART_S_LIFT_L, ART_O_BRASS));
    assert_compact(6, 88, 33, ART_S_LIFT_L, ART_O_BRASS);
    assert_compact(7, 120, 33, ART_S_LIFT_L, ART_O_BRASS);
    hide();
}

static void arriving_threat_preserves_freight_detail(void)
{
    const ZoomMapRequest request = {17, 123, 6, 0, 0, 0, 0};
    rebuild(&request);
    for (unsigned threat = 0; threat < 2; ++threat) {
        zoom_sprites_begin(&request, &no_panel);
        assert(add_at(&request, 8, 16, ART_S_CURSOR, ART_O_ICE) == 4);
        zoom_sprites_cursor_done();
        if (threat) {
            assert(add_compact(&request, 128, 49, ART_S_ENEMY_R0, ART_O_CORAL) == 1);
        }
        assert(add_compact(&request, 32, 33, ART_S_LIFT_L, ART_O_BRASS) == 1);
        assert(add_compact(&request, 64, 57, ART_S_CART_LOAD_HIGH, ART_O_BRASS) == 1);
        assert(add_compact(&request, 96, 81, ART_S_WORKER_R0, ART_O_BRASS) == 1);
        assert(add_compact(&request, 120, 105, ART_S_WORKER_R0, ART_O_BRASS) == 1);
        unsigned uploads = bank1_uploads;
        zoom_sprites_detail();
        if (threat) assert(bank1_uploads == uploads);
        zoom_sprites_present();
        present(&request, &no_panel);

        assert(assert_oam(&no_panel) == 4 + threat +
                                           assert_full_at(32, 33, ART_S_LIFT_L, ART_O_BRASS) +
                                           assert_full_at(64, 57, ART_S_CART_LOAD_HIGH, ART_O_BRASS) +
                                           assert_full_at(96, 81, ART_S_WORKER_R0, ART_O_BRASS) +
                                           assert_full_at(120, 105, ART_S_WORKER_R0, ART_O_BRASS));
        if (threat) assert_compact(4, 128, 49, ART_S_ENEMY_R0, ART_O_CORAL);
    }
    hide();
}

static void surface_pan_keeps_coherent_view(void)
{
    ZoomMapRequest request = {21, 5, 12, 8, 0, 0, 0};
    const ZoomMapRequest next = {21, 3, 12, 8, 0, 0, 0};
    VisibleFrame previous;
    seed_roles(1);
    set_role(SHAFT_X, WORLD_SURFACE_Y, ART_CABLE_HEAD, ART_P_BRASS);
    zoom_map_invalidate(role_cache);
    rebuild(&request);
    read_frame(&previous);

    /* The foreground and reticle can publish before the ridge phase.
     * Pending ridge work never changes the displayed ring before its latch. */
    assert(update(&next, &no_panel) == ZOOM_MAP_READY);
    assert(!relief_count);
    assert_unchanged(&previous);
    relief_override = 2u;
    present(&next, &no_panel);
    read_frame(&previous);
    for (unsigned i = 0; i < 3; ++i) {
        assert(!zoom_map_refine_relief());
        assert_unchanged(&previous);
    }

    /* A reversal abandons the prepared rows and keeps the prior phase. */
    assert(update(&request, &no_panel) == ZOOM_MAP_READY);
    assert(!relief_count);
    present(&request, &no_panel);
    assert(!zoom_map_refine_relief());
    assert(update(&next, &no_panel) == ZOOM_MAP_READY);
    present(&next, &no_panel);
    read_frame(&previous);
    unsigned tries = 0;
    while (!zoom_map_refine_relief()) {
        assert(++tries < 10);
        assert(!relief_count);
        assert_unchanged(&previous);
    }
    assert(relief_count);
    assert_unchanged(&previous);
    relief_override = 0xffu;
    present(&next, &no_panel);
    hide();
}

int main(void)
{
    projection_disjoint_spans();
    wraps_and_reversals();
    latest_hidden_request();
    hidden_revision_rewinds();
    dirty_tiles_and_panel_restore();
    full_queue_latches();
    queue_saturation_and_recovery();
    active_dynamics();
    object_pressure();
    reuse_detail_frame();
    full_stamp_falls_back_under_scanline_pressure();
    arriving_threat_preserves_freight_detail();
    surface_pan_keeps_coherent_view();
    printf("zoom renderer fixture passed (%u latches, %u overlap cells, %u bank-1 uploads)\n",
           latched, queued_peak, bank1_uploads);
    return 0;
}
