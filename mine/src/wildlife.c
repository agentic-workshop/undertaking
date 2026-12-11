#include "wildlife.h"

#include "art_assets.h"
#include "settlement.h"
#include "ui.h"
#include "world_internal.h"

enum {
    TILE_PIXELS = 8,
    SKY_WIDTH = WORLD_W * TILE_PIXELS,
    SHAFT_PIXEL = SHAFT_X * TILE_PIXELS,
    MIRROR_X = 0x20,
    FLIGHT_PERIOD = 512,
    MAX_BAT_RUN = 2 * TILE_PIXELS * (SHAFT_X - WORLD_GALLERY_LEFT + 1u),
    BAT_WINDOW = MAX_BAT_RUN * 4 / 3
};

/* Keep the route chosen at launch through the return, even if a new drift
 * has been opened. Excavation only adds passage during a shift. */
static struct {
    uint16_t start, seed;
    uint8_t planned, row, reach, left;
} bat_route;

static void bird_flight(uint16_t seed, uint8_t cycle, uint16_t phase,
                        uint8_t scroll, WildlifeSprite *bird)
{
    uint8_t delay = 40u + ((seed >> 8u) & 31u) + ((cycle & 1u) << 4u);
    uint16_t travel = phase - delay;
    uint8_t left = (seed ^ cycle) & 1u;
    uint8_t pitch;

    if (scroll || travel >= SKY_WIDTH + TILE_PIXELS - 1u) return;
    pitch = ((travel >> 4u) + (uint8_t)(seed >> 8u)) & 3u;
    bird->x = left ? SKY_WIDTH - 1 - (int16_t)travel : (int16_t)travel - (TILE_PIXELS - 1);
    bird->y = pitch > 2u ? 1u : pitch;
    bird->tile = ART_S_ROOK0 + ((travel >> 3u) & 1u);
    bird->attrs = ART_O_SOOT | (left ? MIRROR_X : 0u);
    bird->active = 1u;
}

static void plan_bat(uint16_t start, uint16_t seed, uint8_t cycle)
{
    uint8_t left = ((seed >> 4u) ^ cycle) & 1u;
    uint8_t row = (cycle & 1u) ? world_shaft_bottom() - 1u : WORLD_FIRST_LEVEL_Y - 1u;
    uint8_t (*terrain)[WORLD_W] = &world_terrain_cells[row];
    const uint8_t *headroom;
    uint8_t x;

    /* A shaft-side opening gives a continuous route from the lower shaft
     * through the headroom, up to the first solid cell on that side. */
    while (row > WORLD_FIRST_LEVEL_Y - 1u &&
           (*terrain)[SHAFT_X - 1u] != WORLD_CELL_HEADROOM &&
           (*terrain)[SHAFT_X + 1u] != WORLD_CELL_HEADROOM) {
        --row;
        --terrain;
    }
    headroom = *terrain;
    x = left ? SHAFT_X - 1u : SHAFT_X + 1u;
    if (headroom[x] != WORLD_CELL_HEADROOM) left = !left;
    x = SHAFT_X;
    if (left) {
        while (x > WORLD_GALLERY_LEFT && headroom[x - 1u] == WORLD_CELL_HEADROOM) --x;
        bat_route.reach = (SHAFT_X - x) * TILE_PIXELS;
    } else {
        while (x < WORLD_GALLERY_RIGHT && headroom[x + 1u] == WORLD_CELL_HEADROOM) ++x;
        bat_route.reach = (x - SHAFT_X) * TILE_PIXELS;
    }
    bat_route.start = start;
    bat_route.seed = seed;
    bat_route.planned = 1u;
    bat_route.row = row;
    bat_route.left = left;
}

static void bat_flight(uint16_t seed, uint16_t frame, uint8_t cycle, uint16_t phase,
                       uint8_t scroll, WildlifeSprite *bat)
{
    uint16_t elapsed = phase - (136u + ((uint8_t)seed & 63u));
    uint16_t start, view_top;
    uint8_t travel, leg, round_trip, returning, wing, distance;
    int16_t y;

    if (elapsed >= BAT_WINDOW) {
        bat_route.planned = 0;
        return;
    }
    start = frame - elapsed;
    if (!bat_route.planned || bat_route.start != start || bat_route.seed != seed) {
        plan_bat(start, seed, cycle);
    }
    if (!bat_route.reach) return;

    travel = (uint8_t)elapsed - ((uint8_t)elapsed >> 2u);
    leg = bat_route.reach + TILE_PIXELS;
    round_trip = leg * 2u;
    if (travel >= round_trip) return;
    returning = travel >= leg;
    distance = returning ? round_trip - travel : travel;
    y = (bat_route.row + 1u) * TILE_PIXELS;
    if (distance > TILE_PIXELS) {
        /* The transparent top rows allow a one-pixel rise under the roof. */
        y -= TILE_PIXELS + ((distance >> 2u) & 1u);
    } else {
        y -= distance;
    }
    view_top = scroll * TILE_PIXELS;
    if (y + TILE_PIXELS <= (int16_t)view_top ||
        y >= (int16_t)(view_top + UI_VIEW_ROWS * TILE_PIXELS)) return;

    bat->x = SHAFT_PIXEL;
    if (distance > TILE_PIXELS) {
        uint8_t across = distance - TILE_PIXELS;
        bat->x = bat_route.left ? SHAFT_PIXEL - across : SHAFT_PIXEL + across;
    }
    bat->y = y;
    wing = (elapsed >> 2u) & 1u;
    if (distance < TILE_PIXELS) {
        bat->tile = SETTLEMENT_BAT_FAINT0 + wing;
        bat->attrs = SETTLEMENT_SKY_OBJ_PALETTE;
    } else {
        bat->tile = ART_S_BAT0 + wing;
        bat->attrs = ART_O_SOOT;
    }
    if (bat_route.left != returning) bat->attrs |= MIRROR_X;
    bat->active = 1u;
}

void wildlife_update(const SimState *sim, uint16_t frame, uint8_t scroll,
                     WildlifeSprites *out) MINE_BANKED
{
    uint8_t cycle = frame / FLIGHT_PERIOD;
    uint16_t phase = frame & (FLIGHT_PERIOD - 1u);

    out->bird.active = out->bat.active = 0;
    bird_flight(sim->seed, cycle, phase, scroll, &out->bird);
    bat_flight(sim->seed, frame, cycle, phase, scroll, &out->bat);
}
