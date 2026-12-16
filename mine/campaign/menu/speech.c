#include "menu/speech.h"

#include <gb/gb.h>
#include <string.h>
#include "art_assets.h"
#include "hal.h"
#include "hours/response.h"
#include "menu/voices.h"
#include "sim_internal.h"
#include "world.h"
#include "speech.inc"

/* OBJ bank 1 patterns 0–63 belong to detail gameplay. Tiles 64–80
 * are outside the signed BG pattern allocation in either lens. */
enum {
    SPEECH_FIRST = 64u, SPEECH_PLANE = 8u, SPEECH_TAIL = 80u,
    SPEECH_ATTR = 8u | ART_O_BONE, SPEECH_FLIP_Y = 0x40u,
    SPEECH_CAPACITY = 40u, SPEECH_OVERVIEW_CAPACITY = 37u,
    FIELD_WIDTH = 160u, FIELD_HEIGHT = 128u, DIAL_LEFT = 136u, TILE_SIZE = 8u
};

/* This cache exists only with the live field in WRAM bank 1. Never retain
 * pointers to it across a trip to the House. */
__at (0xdca0) uint8_t speech_shown;
static __at (0xdca1) struct {
    uint8_t first, line, plane;
    uint8_t x, y, tail_x, tail_y, flip;
} caption;

typedef struct { int16_t x, y, width, height; } Box;

static void erase(void)
{
    OAM_item_t *object = shadow_OAM + caption.first;
    for (uint8_t i = 0; i < speech_shown; ++i, ++object) {
        /* A refreshed field may already have reclaimed the slot. */
        if ((object->prop & 0x0fu) == SPEECH_ATTR &&
            (uint8_t)(object->tile - SPEECH_FIRST) <= SPEECH_TAIL - SPEECH_FIRST)
            object->y = 0u;
    }
    speech_shown = 0u;
}

void speech_reset(void) MINE_BANKED
{
    caption.first = speech_shown = caption.line = caption.plane = 0u;
}

static uint8_t dial_clear(const Box *box, uint8_t scale)
{
    /* The dial and cash rail can move independently of the speech. Reserve
     * both raster positions. The status strip starts below the field. */
    if (box->x + box->width <= DIAL_LEFT) return 1u;
    uint8_t bottom = box->y + box->height;
    if (box->y < 28 && bottom > 4u) return 0u;
    if (scale == 1u) return bottom <= 104u;
    if (box->x + box->width > 152 && box->y < 80 && bottom > 48u) return 0u;
    return bottom <= 72u || (box->x + box->width <= 152 && box->y >= 96);
}

static uint8_t cell_at(uint16_t pixels, uint8_t scale)
{
    uint8_t tile = pixels >> 3u;
    return scale == 1u ? tile : tile / 3u;
}

static void blocked_columns(const SimState *sim, uint8_t *blocked, uint8_t first, uint8_t last)
{
    memset(blocked, 0, WORLD_W);
    uint8_t height = last - first;
    for (uint8_t i = 0u; i < sim->machine_count; ++i) {
        const SimMachine *m = &sim->machines[i];
        if ((uint8_t)(m->y - first) <= height) blocked[m->x] = 1u;
    }
    for (uint8_t i = 0u; i < SIM_CART_COUNT; ++i) {
        const SimCart *cart = &sim->carts[i];
        if (cart->y >= WORLD_FIRST_LEVEL_Y && (uint8_t)(cart->y - first) <= height)
            blocked[cart->x] = 1u;
    }
    if ((uint8_t)(sim->lift.y - first) <= height) blocked[SHAFT_X] = 1u;
    if (sim->truck_away == MINE_TRUCK_DOCKED && (uint8_t)(WORLD_SURFACE_Y - first) <= height)
        blocked[WORLD_TRUCK_X] = 1u;
}

static uint8_t clear_columns(const uint8_t *blocked, uint16_t left, uint8_t width, uint8_t scale)
{
    uint8_t first = cell_at(left, scale), last = cell_at(left + width - 1u, scale);
    if (last >= WORLD_W) last = WORLD_W - 1u;
    while (first <= last) if (blocked[first++]) return 0u;
    return 1u;
}

static uint8_t free_slot(uint8_t capacity)
{
    /* Append after the last game object. Overview wildlife retains its fixed
     * trailing slots, while detail publishes a single contiguous stage. */
    while (capacity && !shadow_OAM[capacity - 1u].y) --capacity;
    return capacity;
}

/* Collect the competing sprites once per height. Changing the horizontal
 * placement never changes a sprite's hardware scanline allocation. */
static uint8_t band(uint8_t first, uint8_t end, uint8_t scale, uint8_t x,
                    uint8_t y, uint8_t tail_y, uint8_t flip, uint8_t *blockers,
                    uint8_t *body_load, uint8_t *tail_load)
{
    uint8_t limit = scale == 1u ? 8u : 10u;
    uint8_t top = y + 8u, bottom = y + 24u;
    uint8_t tail_top = tail_y + 8u, tail_bottom = tail_y + 24u;
    uint8_t ink_top = tail_top + (flip ? 3u : 0u);
    uint8_t ink_bottom = ink_top + 13u;
    OAM_item_t *slot = shadow_OAM + first;
    for (uint8_t i = first; i < end; ++i, ++slot) {
        uint8_t line = slot->y;
        if (line > top && line < bottom) {
            if (*body_load == limit) return 0u;
            blockers[(*body_load)++] = slot->x;
        }
        if (line > tail_top && line < tail_bottom) {
            if (++*tail_load > limit) return 0u;
            if (line > ink_top && line < ink_bottom &&
                (uint8_t)(slot->x + 1u - x) < 12u) return 0u;
        }
    }
    return 1u;
}

static uint8_t unobstructed(uint8_t x, uint8_t width, const uint8_t *blockers,
                            uint8_t first, uint8_t end)
{
    uint8_t right = x + width + 8u;
    while (first < end) {
        uint8_t other = blockers[first++];
        if (other > x && other < right) return 0u;
    }
    return 1u;
}

static void place(uint8_t first, uint8_t tiles)
{
    OAM_item_t *object = shadow_OAM + first;
    uint8_t left = caption.x + 8u, top = caption.y + 16u;
    uint8_t pattern = SPEECH_FIRST + caption.plane;
    for (uint8_t i = 0u; i < tiles; ++i, ++object, left += TILE_SIZE) {
        object->x = left;
        object->y = top;
        object->tile = pattern++;
        object->prop = SPEECH_ATTR;
    }
    object->x = caption.tail_x + 5u;
    object->y = caption.tail_y + 16u;
    object->tile = SPEECH_TAIL;
    object->prop = SPEECH_ATTR | caption.flip;
    caption.first = first;
    speech_shown = tiles + 1u;
}

void speech_ambient(void) MINE_BANKED
{
    /* Reuse the last legal placement when only wildlife was rebuilt. */
    if (!speech_shown) return;
    uint8_t tiles = speech_shown - 1u;
    erase();
    uint8_t end = free_slot(SPEECH_CAPACITY);
    if (end + tiles + 1u > SPEECH_CAPACITY) return;
    uint8_t blockers[10], body_load = tiles, tail_load = 1u;
    if (!band(0u, end, 3u, caption.tail_x, caption.y, caption.tail_y,
              caption.flip, blockers, &body_load, &tail_load) ||
        !unobstructed(caption.x, tiles * TILE_SIZE, blockers, tiles, body_load)) return;
    place(end, tiles);
}

static uint8_t worker_x(const SimState *sim, uint8_t scale)
{
    const SimMachine *m = &sim->machines[VOICE.station];
    uint8_t drill = m->kind == B_DRILL || m->kind == B_HEAVY_DRILL;
    uint8_t mirror = m->x > SHAFT_X;
    if (!drill && m->connected && m->hp) {
        uint8_t target = m->phase == MINE_DEFENCE_IMPACT ?
            m->connected >> SIM_DEFENCE_CONTACT_SHIFT : sim->enemies[m->connected - 1u].x;
        if (target != m->x) mirror = target < m->x;
    }
    uint8_t response = drill ? hours_response_pose(VOICE.station) : 0u;
    uint8_t phase = response & HOURS_RESPONSE_PHASE;
    if (scale == 1u) {
        uint8_t x = phase ? 5u + (phase == HOURS_RESPONSE_RETURN) : 7u;
        return mirror ? 7u - x : x;
    }
    if (phase) {
        uint8_t x = 2u + (phase == HOURS_RESPONSE_RETURN);
        if (!!(response & HOURS_RESPONSE_LEFT) != mirror) x = 7u - x;
        x += 16u;
        return mirror ? 23u - x : x;
    }
    uint8_t x = drill ? 20u : 3u;
    return mirror ? 23u - x : x;
}

static void upload(uint16_t offset, uint8_t tiles)
{
    const uint8_t *ink = &speech_tiles[offset * 5u];
    uint8_t pixels[SPEECH_PLANE * 16u];
    uint8_t *row = pixels;
    for (uint8_t i = 0u; i < tiles; ++i) {
        uint8_t first = !i, last = i == tiles - 1u;
        uint8_t edge = (first ? 0x80u : 0u) | (last ? 1u : 0u);
        *row++ = (uint8_t)~edge;
        *row++ = 0u;
        for (uint8_t y = 0u; y < 5u; ++y) {
            *row++ = 0xffu;
            *row++ = (uint8_t)~(*ink++ | edge);
        }
        uint8_t accent = (first ? 0x40u : 0u) | (last ? 2u : 0u);
        *row++ = (uint8_t)~accent;
        *row++ = (uint8_t)~edge;
        *row++ = (uint8_t)~edge;
        *row++ = 0u;
    }
    caption.plane ^= SPEECH_PLANE;
    hal_zoom_obj_pattern(1u, SPEECH_FIRST + caption.plane, tiles, pixels);
}

void speech_draw(uint8_t scale, uint8_t camera_x, uint8_t camera_y) MINE_BANKED
{
    if (speech_shown) erase();
    if (!scale) return;
    uint8_t line = VOICE.line;
    if (!line || line >= sizeof speech_offsets / sizeof speech_offsets[0]) return;
    const SimState *sim = &mine_sim;
    if (VOICE.station >= sim->machine_count) return;
    int16_t view_x = (uint16_t)camera_x * TILE_SIZE, view_y = (uint16_t)camera_y * TILE_SIZE;
    uint8_t cell = scale * TILE_SIZE;
    int16_t x = (uint16_t)VOICE.x * cell - view_x + worker_x(sim, scale);
    int16_t y = (uint16_t)VOICE.y * cell - view_y;
    if (x < 1 || x >= FIELD_WIDTH - 1 || y < 0 || y + cell > FIELD_HEIGHT) return;
    uint16_t offset = speech_offsets[line - 1u];
    uint8_t tiles = speech_offsets[line] - offset;
    uint8_t capacity = scale == 1u ? SPEECH_OVERVIEW_CAPACITY : SPEECH_CAPACITY;
    uint8_t first = free_slot(capacity);
    if (first + tiles + 1u > capacity) return;
    uint8_t width = tiles * TILE_SIZE;
    int16_t center = x - (width >> 1u);
    if (center < 1) center = 1;
    if (center + width >= FIELD_WIDTH) center = FIELD_WIDTH - width - 1;
    Box body = {center, 0, width, TILE_SIZE};
    Box tail = {x - 2, 0, 5, 5};
    uint8_t below;
    for (below = 0; below < 2u; ++below) {
        int16_t tail_y = below ? y + cell - 2 : y - (scale == 1u ? 6 : 4);
        body.y = below ? tail_y + TILE_SIZE : tail_y - TILE_SIZE;
        tail.y = below ? tail_y + 3 : tail_y;
        if (body.y < 0 || body.y + TILE_SIZE > FIELD_HEIGHT || tail_y < 0 ||
            tail_y + TILE_SIZE > FIELD_HEIGHT) continue;
        if (!dial_clear(&tail, scale)) continue;
        uint8_t blockers[10], body_load = tiles, tail_load = 1u;
        uint8_t flip = below ? SPEECH_FLIP_Y : 0u;
        if (!band(0u, first, scale, x, body.y, tail_y, flip,
                  blockers, &body_load, &tail_load)) continue;
        uint8_t blocked[WORLD_W];
        uint16_t top = view_y + body.y;
        blocked_columns(sim, blocked, cell_at(top, scale), cell_at(top + 7u, scale));
        static const int8_t shifts[] = {0, -8, 8, -16, 16};
        for (uint8_t i = 0u; i < sizeof shifts; ++i) {
            body.x = center + shifts[i];
            if (body.x < 1 || body.x + width >= FIELD_WIDTH ||
                x < body.x + 2 || x >= body.x + width - 2) continue;
            if (!dial_clear(&body, scale) || !unobstructed(body.x, width, blockers, tiles, body_load) ||
                !clear_columns(blocked, view_x + body.x, width, scale)) continue;
            if (line != caption.line) {
                upload(offset, tiles);
                if (!caption.line) hal_zoom_obj_pattern(1u, SPEECH_TAIL, 1u, speech_tail);
                caption.line = line;
            }
            caption.x = body.x;
            caption.y = body.y;
            caption.tail_x = x;
            caption.tail_y = tail_y;
            caption.flip = flip;
            place(first, tiles);
            return;
        }
    }
}
