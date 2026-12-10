#include "world.h"

#include <string.h>

enum { SURFACE_SLOT = WORLD_LEVEL_COUNT, NO_SLOT };

static Terrain terrain[WORLD_H][WORLD_W];
static BuildingKind buildings[NO_SLOT][WORLD_W];
static uint8_t ore[WORLD_LEVEL_COUNT][WORLD_W];
static uint8_t render_revision;

static bool in_bounds(uint8_t x, uint8_t y)
{
    return x < WORLD_W && y < WORLD_H;
}

static uint8_t site_slot(uint8_t y)
{
    if (y == WORLD_SURFACE_Y) {
        return SURFACE_SLOT;
    }
    if (y >= WORLD_H || y % WORLD_LEVEL_STRIDE != WORLD_FIRST_LEVEL_Y) {
        return NO_SLOT;
    }
    return y / WORLD_LEVEL_STRIDE;
}

static bool is_gallery(uint8_t x, uint8_t y)
{
    return x >= WORLD_GALLERY_LEFT && x <= WORLD_GALLERY_RIGHT &&
           x != SHAFT_X && site_slot(y) < WORLD_LEVEL_COUNT;
}

static uint8_t random_byte(uint16_t *state)
{
    *state = (uint16_t)(*state * 25173u + 13849u);
    return (uint8_t)(*state >> 8);
}

static void deposit(uint8_t x, uint8_t y, uint8_t slot, uint8_t tier, uint8_t amount)
{
    terrain[y + 1u][x] = TERRAIN_ORE1 + tier - 1u;
    ore[slot][x] = amount;
}

static void carve_cavity(uint8_t gallery_y, uint8_t left, uint16_t *state)
{
    uint8_t start = left + (random_byte(state) % 4u);
    uint8_t y = gallery_y + 4u + (random_byte(state) & 1u);
    uint8_t width = 2u + (random_byte(state) & 3u);
    uint8_t x;

    for (x = start; x < start + width; ++x) {
        terrain[y][x] = TERRAIN_AIR;
    }
    terrain[y - 1u][start + 1u] = TERRAIN_AIR;
}

static void create_gallery(uint8_t slot, uint16_t *state)
{
    uint8_t y = WORLD_FIRST_LEVEL_Y + slot * WORLD_LEVEL_STRIDE;
    uint8_t left_deposit = 3u + (random_byte(state) & 3u);
    uint8_t right_roll = random_byte(state);
    uint8_t richest = slot == WORLD_LEVEL_COUNT - 1u ? 3u : slot ? 2u : 1u;
    uint8_t right_deposit = richest == 3u ? 12u + right_roll % 7u : 14u + (right_roll & 3u);
    uint8_t x;

    for (x = WORLD_GALLERY_LEFT; x <= WORLD_GALLERY_RIGHT; ++x) {
        uint8_t mineral, tier;
        if (x == SHAFT_X) {
            continue;
        }
        terrain[y][x] = TERRAIN_AIR;
        terrain[y - 1u][x] = TERRAIN_AIR;
        /* Leave a short loading apron on either side of the shaft. */
        if (x == SHAFT_X - 1u || x == SHAFT_X + 1u) {
            continue;
        }
        mineral = random_byte(state);
        /* Anchor a common seam on the left and the best available grade on the right. */
        if (x == left_deposit || x == left_deposit - 1u) {
            tier = 1u;
        } else if (x == right_deposit) {
            tier = richest;
        } else if ((mineral & 7u) < 3u) {
            tier = slot && mineral >= 160u && mineral < 200u ? 2u : 1u;
        } else {
            continue;
        }
        deposit(x, y, slot, tier, 32u + slot * 24u + (mineral >> 4));
    }

    carve_cavity(y, 1u, state);
    carve_cavity(y, 11u, state);
}

void world_init(uint16_t seed)
{
    uint8_t y, slot;

    memset(terrain, TERRAIN_ROCK, sizeof terrain);
    memset(buildings, B_NONE, sizeof buildings);
    memset(ore, 0, sizeof ore);
    for (y = 0; y <= WORLD_SURFACE_Y; ++y) {
        memset(terrain[y], TERRAIN_AIR, sizeof terrain[y]);
    }
    memset(terrain[WORLD_SURFACE_Y + 1u], TERRAIN_SURFACE, WORLD_W);
    for (y = 0; y < WORLD_H; ++y) {
        terrain[y][SHAFT_X] = TERRAIN_SHAFT;
    }
    for (slot = 0; slot < WORLD_LEVEL_COUNT; ++slot) {
        create_gallery(slot, &seed);
    }

    deposit(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y, 0u, 1u, 48u);
    deposit(WORLD_BACKUP_DRILL_X, WORLD_FIRST_LEVEL_Y, 0u, 1u,
            32u + (random_byte(&seed) & 15u));
    buildings[0][SHAFT_X - 1u] = B_RAIL;
    buildings[0][SHAFT_X - 2u] = B_RAIL;
    buildings[0][WORLD_START_DRILL_X] = B_DRILL;
    buildings[SURFACE_SLOT][WORLD_START_BOILER_X] = B_BOILER;
    buildings[SURFACE_SLOT][WORLD_START_CRANE_X] = B_CRANE;
    ++render_revision;
}

Terrain world_terrain(uint8_t x, uint8_t y)
{
    return in_bounds(x, y) ? terrain[y][x] : TERRAIN_ROCK;
}

BuildingKind world_building(uint8_t x, uint8_t y)
{
    uint8_t slot = site_slot(y);
    return x < WORLD_W && slot < NO_SLOT ? buildings[slot][x] : B_NONE;
}

uint8_t world_render_revision(void)
{
    return render_revision;
}

uint8_t world_ore_remaining(uint8_t x, uint8_t y)
{
    return is_gallery(x, y) ? ore[site_slot(y)][x] : 0u;
}

uint8_t world_ore_tier(uint8_t x, uint8_t y)
{
    if (!world_ore_remaining(x, y)) {
        return 0u;
    }
    return terrain[y + 1u][x] - TERRAIN_ORE1 + 1u;
}

uint8_t world_ore_take(uint8_t x, uint8_t y, uint8_t amount)
{
    uint8_t remaining = world_ore_remaining(x, y);
    BuildingKind kind = world_building(x, y);

    if (!remaining || (kind != B_DRILL && kind != B_HEAVY_DRILL)) {
        return 0u;
    }
    if (amount > remaining) {
        amount = remaining;
    }
    remaining -= amount;
    ore[site_slot(y)][x] = remaining;
    if (!remaining) {
        terrain[y + 1u][x] = TERRAIN_ROCK;
        ++render_revision;
    }
    return amount;
}

bool world_rail_connected(uint8_t x, uint8_t y)
{
    if (!in_bounds(x, y)) {
        return false;
    }
    while (x != SHAFT_X) {
        BuildingKind kind = world_building(x, y);
        if (kind != B_RAIL && kind != B_FAST_CART) {
            return false;
        }
        if (x < SHAFT_X) {
            ++x;
        } else {
            --x;
        }
    }
    return true;
}

bool world_drill_connected(uint8_t x, uint8_t y)
{
    if (!is_gallery(x, y)) {
        return false;
    }
    if (x < SHAFT_X) {
        return world_rail_connected(x + 1u, y);
    }
    return world_rail_connected(x - 1u, y);
}

PlacementReason world_place(uint8_t x, uint8_t y, BuildingKind kind,
                            uint8_t tech_flags)
{
    PlacementReason reason = world_place_reason(x, y, kind, tech_flags);
    if (reason == P_OK) {
        uint8_t slot = site_slot(y);
        if (kind == B_ARC) {
            buildings[slot][world_arc_capacitor_x(x)] = B_ARC_CAPACITOR;
        }
        buildings[slot][x] = kind;
        ++render_revision;
    }
    return reason;
}
