#include "geology.h"

#include "engineering.h"
#include "state.h"
#include "world_internal.h"

static uint8_t formation(uint16_t seed, uint8_t band)
{
    uint8_t low = (uint8_t)seed;
    uint8_t high = seed >> 8u;
    switch (band) {
    case 0u: return low ^ (high >> 3u | high << 5u);
    case 1u: return (low >> 3u | low << 5u) ^ high;
    default: return (low >> 5u | low << 3u) ^ (high >> 2u | high << 6u);
    }
}

static uint8_t cavern_start(uint8_t profile)
{
    return 3u + ((profile >> 3u) & 1u);
}

static uint8_t cavern_stop(uint8_t profile)
{
    return cavern_start(profile) + 2u + ((profile >> 4u) % 3u);
}

static Terrain rock_kind(uint16_t seed, uint8_t x, uint8_t y)
{
    uint8_t row, offset, profile, distance, east, cavern_east, cavern_row;
    if (x < WORLD_GALLERY_LEFT || x > WORLD_GALLERY_RIGHT || x == SHAFT_X ||
        !hours_rock_row(y)) return TERRAIN_ROCK;
    row = y - (HOURS_FIRST_CAVERN_LEVEL - 1u);
    offset = row & (WORLD_LEVEL_STRIDE - 1u);
    profile = formation(seed, row / WORLD_LEVEL_STRIDE);
    east = x > SHAFT_X;
    distance = east ? x - SHAFT_X : SHAFT_X - x;
    cavern_east = profile & 1u;
    cavern_row = ((offset ^ profile) & WORLD_SHALLOW_OFFSET) == 0u;
    if (cavern_row) {
        if (east != cavern_east && distance <= 1u + ((profile >> 6u) & 3u)) {
            return TERRAIN_WATER;
        }
        if (!(offset & 1u) && east == cavern_east &&
            distance >= cavern_start(profile) && distance < cavern_stop(profile)) {
            return TERRAIN_CAVERN;
        }
    } else if (east == cavern_east && distance <= 1u + ((profile >> 1u) & 1u)) {
        return TERRAIN_HARD_ROCK;
    }
    return TERRAIN_ROCK;
}

uint8_t hours_rock(uint16_t seed, uint8_t x, uint8_t y) MINE_BANKED
{
    return rock_kind(seed, x, y);
}

static uint8_t coal_column(uint16_t seed, uint8_t y)
{
    uint8_t profile;
    if (y < HOURS_FIRST_COAL_LEVEL || y > HOURS_LAST_COAL_LEVEL ||
        (y & (WORLD_LEVEL_STRIDE - 1u)) != HOURS_FIRST_COAL_LEVEL) return 0u;
    if (y == HOURS_FIRST_COAL_LEVEL) return SHAFT_X - 2u;
    profile = formation(seed, (y - HOURS_FIRST_COAL_LEVEL) / WORLD_LEVEL_STRIDE);
    return (profile & 2u) ? SHAFT_X + 2u : SHAFT_X - 2u;
}

uint8_t hours_coal_column(uint16_t seed, uint8_t y) MINE_BANKED
{
    return coal_column(seed, y);
}

uint8_t hours_coal(uint16_t seed, uint8_t x, uint8_t y) MINE_BANKED
{
    return x != 0u && x == coal_column(seed, y);
}

uint16_t hours_cavern_seam(uint16_t seed, uint8_t band) MINE_BANKED
{
    uint8_t profile = formation(seed, band);
    uint8_t y = HOURS_FIRST_CAVERN_LEVEL + band * WORLD_LEVEL_STRIDE +
                (profile & WORLD_SHALLOW_OFFSET);
    uint8_t distance = cavern_start(profile);
    uint8_t x = (profile & 1u) ? SHAFT_X + distance : SHAFT_X - distance;
    return ((uint16_t)y << 8u) | x;
}

/* Rooms appear as soon as the shaft reaches their elevation. Any earlier
 * shaft position is at least four rows away and cannot have cut these cells. */
void hours_open_cavern(uint16_t seed, uint8_t y) MINE_BANKED
{
    uint8_t row, offset, profile, distance, stop;
    if (y < HOURS_FIRST_CAVERN_LEVEL) return;
    row = y - HOURS_FIRST_CAVERN_LEVEL;
    offset = row & (WORLD_LEVEL_STRIDE - 1u);
    if (offset > WORLD_SHALLOW_OFFSET) return;
    profile = formation(seed, row / WORLD_LEVEL_STRIDE);
    if (offset != (profile & WORLD_SHALLOW_OFFSET)) return;
    stop = cavern_stop(profile);
    for (distance = cavern_start(profile); distance < stop; ++distance) {
        uint8_t x = (profile & 1u) ? SHAFT_X + distance : SHAFT_X - distance;
        world_terrain_cells[y - 1u][x] = WORLD_CELL_HEADROOM;
        world_terrain_cells[y][x] = WORLD_CELL_FLOOR;
    }
}

PlacementReason hours_cut_reason(uint16_t seed, uint8_t x, uint8_t y) MINE_BANKED
{
    Terrain floor = world_terrain_cells[y][x] ? TERRAIN_ROCK : rock_kind(seed, x, y);
    Terrain roof = world_terrain_cells[y - 1u][x] ? TERRAIN_ROCK : rock_kind(seed, x, y - 1u);
    if (floor == TERRAIN_HARD_ROCK || roof == TERRAIN_HARD_ROCK) return P_HARD_ROCK;
    if ((floor == TERRAIN_WATER || roof == TERRAIN_WATER) && !hours_field_level(HX_DRAINAGE)) {
        return P_WATER;
    }
    return P_OK;
}
