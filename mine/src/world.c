#include "world.h"

#include <string.h>

enum { SURFACE_SLOT = WORLD_LEVEL_COUNT, NO_SLOT };
enum { LIGHT_REACH = 1u, LIGHT_FIXTURE = 2u };

/* Linker-visible world state for read-only cartridge observations. */
Terrain world_terrain_cells[WORLD_H][WORLD_W];
BuildingKind world_building_cells[NO_SLOT][WORLD_W];
uint8_t world_ore_cells[WORLD_LEVEL_COUNT][WORLD_W];
uint8_t world_alternate_ore_cells[WORLD_LEVEL_COUNT - 1u][WORLD_W];
uint8_t world_chosen_levels[WORLD_LEVEL_COUNT];
uint8_t world_light_cells[WORLD_LEVEL_COUNT][WORLD_W];
uint8_t world_shaft_depth;
static uint8_t render_revision, row_revisions[WORLD_H];

static bool in_bounds(uint8_t x, uint8_t y)
{
    return x < WORLD_W && y < WORLD_H;
}

static uint8_t nominal_level_y(uint8_t level)
{
    return WORLD_FIRST_LEVEL_Y + level * WORLD_LEVEL_STRIDE;
}

uint8_t world_level_y(uint8_t level)
{
    if (level >= WORLD_LEVEL_COUNT) {
        return WORLD_H;
    }
    return world_chosen_levels[level] ? world_chosen_levels[level] : nominal_level_y(level);
}

bool world_level_chosen(uint8_t level)
{
    return level < WORLD_LEVEL_COUNT && world_chosen_levels[level] != 0u;
}

uint8_t world_level_index(uint8_t y)
{
    uint8_t band = y / WORLD_LEVEL_STRIDE;
    uint8_t offset = y % WORLD_LEVEL_STRIDE;
    if (y >= WORLD_H) {
        return WORLD_LEVEL_COUNT;
    }
    if (offset == WORLD_FIRST_LEVEL_Y ||
        (band != 0u && offset == WORLD_FIRST_LEVEL_Y - WORLD_SHALLOW_OFFSET)) {
        return band;
    }
    return WORLD_LEVEL_COUNT;
}

bool world_is_service_row(uint8_t y)
{
    uint8_t slot = world_level_index(y);
    return slot < WORLD_LEVEL_COUNT &&
           (!world_chosen_levels[slot] || world_chosen_levels[slot] == y);
}

static uint8_t site_slot(uint8_t y)
{
    uint8_t slot;
    if (y == WORLD_SURFACE_Y) {
        return SURFACE_SLOT;
    }
    slot = world_level_index(y);
    return slot < WORLD_LEVEL_COUNT && world_chosen_levels[slot] == y ? slot : NO_SLOT;
}

static bool gallery_column(uint8_t x)
{
    return x >= WORLD_GALLERY_LEFT && x <= WORLD_GALLERY_RIGHT && x != SHAFT_X;
}

static uint8_t inward(uint8_t x)
{
    return x < SHAFT_X ? x + 1u : x - 1u;
}

uint8_t world_shaft_bottom(void)
{
    return world_shaft_depth;
}

bool world_shaft_frontier(uint8_t x, uint8_t y)
{
    return x == SHAFT_X && (y == world_shaft_depth || y == world_shaft_depth + 1u);
}

bool world_tunnel_frontier(uint8_t x, uint8_t y)
{
    Terrain adjacent;
    if (!gallery_column(x) || !world_is_service_row(y) || world_terrain_cells[y][x] != TERRAIN_ROCK) {
        return false;
    }
    adjacent = world_terrain_cells[y][inward(x)];
    return adjacent == TERRAIN_AIR || adjacent == TERRAIN_SHAFT;
}

static void revise_rows(uint8_t first, uint8_t last)
{
    uint8_t y;
    for (y = first; y <= last; ++y) {
        ++row_revisions[y];
    }
}

static uint8_t random_byte(uint16_t *state)
{
    *state = (uint16_t)(*state * 25173u + 13849u);
    return (uint8_t)(*state >> 8);
}

static uint8_t *ore_row(uint8_t y, uint8_t slot)
{
    if (y == nominal_level_y(slot)) {
        return world_ore_cells[slot];
    }
    return world_alternate_ore_cells[slot - 1u];
}

static void deposit(uint8_t x, uint8_t y, uint8_t *amounts, uint8_t tier, uint8_t amount)
{
    world_terrain_cells[y + 1u][x] = TERRAIN_ORE1 + tier - 1u;
    amounts[x] = amount;
}

static void create_seams(uint8_t y, uint8_t slot, uint16_t *state)
{
    bool shallow = y != nominal_level_y(slot);
    uint8_t left_deposit = 3u + (random_byte(state) & 3u);
    uint8_t right_roll = random_byte(state);
    uint8_t richest = slot == WORLD_LEVEL_COUNT - 1u ? 3u : slot ? 2u : 1u;
    uint8_t right_deposit = richest == 3u && !shallow ? 12u + right_roll % 7u
                                                     : 14u + (right_roll & 3u);
    uint8_t minimum = 32u + slot * 24u;
    uint8_t *amounts = ore_row(y, slot);
    uint8_t x;

    /* The shallower landing saves sinking and lift travel, and has smaller deposits. */
    if (shallow) {
        minimum -= 12u;
    }
    for (x = WORLD_GALLERY_LEFT; x <= WORLD_GALLERY_RIGHT; ++x) {
        uint8_t mineral, tier;
        /* Keep space for a loading apron on each side of the shaft. */
        if (x >= SHAFT_X - 1u && x <= SHAFT_X + 1u) {
            continue;
        }
        mineral = random_byte(state);
        if (x == left_deposit || x == left_deposit - 1u) {
            tier = 1u;
        } else if (x == right_deposit) {
            tier = richest;
        } else if ((mineral & 7u) < 3u) {
            tier = slot && mineral >= 160u && mineral < 200u ? 2u : 1u;
        } else {
            continue;
        }
        deposit(x, y, amounts, tier, minimum + (mineral >> 4u));
    }
}

static void open_drift_cell(uint8_t x, uint8_t y)
{
    world_terrain_cells[y - 1u][x] = TERRAIN_AIR;
    world_terrain_cells[y][x] = TERRAIN_AIR;
}

static void install_lamp(uint8_t x, uint8_t slot)
{
    uint8_t near, far, column;
    if (x < SHAFT_X) {
        near = x - WORLD_LAMP_RADIUS;
        far = x + WORLD_LAMP_RADIUS;
        if (near < WORLD_GALLERY_LEFT) {
            near = WORLD_GALLERY_LEFT;
        }
        if (far >= SHAFT_X) {
            far = SHAFT_X - 1u;
        }
    } else {
        near = x - WORLD_LAMP_RADIUS;
        if (near <= SHAFT_X) {
            near = SHAFT_X + 1u;
        }
        far = x + WORLD_LAMP_RADIUS;
        if (far > WORLD_GALLERY_RIGHT) {
            far = WORLD_GALLERY_RIGHT;
        }
    }
    world_light_cells[slot][x] |= LIGHT_FIXTURE;
    for (column = near; column <= far; ++column) {
        world_light_cells[slot][column] |= LIGHT_REACH;
    }
}

void world_init(uint16_t seed)
{
    uint16_t shallow_seed = seed ^ 0x5b4du;
    uint8_t x, y, slot;

    memset(world_terrain_cells, TERRAIN_ROCK, sizeof world_terrain_cells);
    memset(world_building_cells, B_NONE, sizeof world_building_cells);
    memset(world_ore_cells, 0, sizeof world_ore_cells);
    memset(world_alternate_ore_cells, 0, sizeof world_alternate_ore_cells);
    memset(world_chosen_levels, 0, sizeof world_chosen_levels);
    memset(world_light_cells, 0, sizeof world_light_cells);
    for (y = 0; y <= WORLD_SURFACE_Y; ++y) {
        memset(world_terrain_cells[y], TERRAIN_AIR, sizeof world_terrain_cells[y]);
    }
    memset(world_terrain_cells[WORLD_SURFACE_Y + 1u], TERRAIN_SURFACE, WORLD_W);
    world_shaft_depth = WORLD_FIRST_LEVEL_Y;
    for (y = 0; y <= world_shaft_depth; ++y) {
        world_terrain_cells[y][SHAFT_X] = TERRAIN_SHAFT;
    }
    for (slot = 0; slot < WORLD_LEVEL_COUNT; ++slot) {
        uint8_t draw;
        y = nominal_level_y(slot);
        create_seams(y, slot, &seed);
        /* Preserve established seed results where cavity generation used six draws. */
        for (draw = 0u; draw < 6u; ++draw) {
            (void)random_byte(&seed);
        }
        if (slot != 0u) {
            create_seams(y - WORLD_SHALLOW_OFFSET, slot, &shallow_seed);
        }
    }

    world_chosen_levels[0] = WORLD_FIRST_LEVEL_Y;
    for (x = WORLD_START_DRILL_X; x < SHAFT_X; ++x) {
        open_drift_cell(x, WORLD_FIRST_LEVEL_Y);
    }
    deposit(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y, world_ore_cells[0], 1u, 48u);
    deposit(WORLD_BACKUP_DRILL_X, WORLD_FIRST_LEVEL_Y, world_ore_cells[0], 1u,
            32u + (random_byte(&seed) & 15u));
    world_building_cells[0][SHAFT_X - 1u] = B_RAIL;
    world_building_cells[0][SHAFT_X - 2u] = B_RAIL;
    world_building_cells[0][WORLD_START_DRILL_X] = B_DRILL;
    world_building_cells[SURFACE_SLOT][WORLD_START_BOILER_X] = B_BOILER;
    world_building_cells[SURFACE_SLOT][WORLD_START_CRANE_X] = B_CRANE;
    install_lamp(SHAFT_X - 2u, 0u);
    revise_rows(0u, WORLD_H - 1u);
    ++render_revision;
}

Terrain world_terrain(uint8_t x, uint8_t y)
{
    return in_bounds(x, y) ? world_terrain_cells[y][x] : TERRAIN_ROCK;
}

const Terrain *world_terrain_row(uint8_t y)
{
    return y < WORLD_H ? world_terrain_cells[y] : NULL;
}

BuildingKind world_building(uint8_t x, uint8_t y)
{
    uint8_t slot = site_slot(y);
    return x < WORLD_W && slot < NO_SLOT ? world_building_cells[slot][x] : B_NONE;
}

const BuildingKind *world_building_row(uint8_t y)
{
    uint8_t slot = site_slot(y);
    return slot < NO_SLOT ? world_building_cells[slot] : NULL;
}

uint8_t world_render_revision(void)
{
    return render_revision;
}

uint8_t world_row_revision(uint8_t y)
{
    return y < WORLD_H ? row_revisions[y] : 0u;
}

bool world_has_lamp(uint8_t x, uint8_t y)
{
    uint8_t slot = site_slot(y);
    return x < WORLD_W && slot < WORLD_LEVEL_COUNT &&
           (world_light_cells[slot][x] & LIGHT_FIXTURE) != 0u;
}

bool world_is_lit(uint8_t x, uint8_t y)
{
    uint8_t slot;
    if (!in_bounds(x, y)) {
        return false;
    }
    if (y <= WORLD_SURFACE_Y || world_terrain_cells[y][x] == TERRAIN_SHAFT) {
        return true;
    }
    if (world_terrain_cells[y][x] != TERRAIN_AIR) {
        return false;
    }
    slot = site_slot(y);
    return slot < WORLD_LEVEL_COUNT && (world_light_cells[slot][x] & LIGHT_REACH) != 0u;
}

uint8_t world_ore_remaining(uint8_t x, uint8_t y)
{
    uint8_t slot = world_level_index(y);
    return gallery_column(x) && slot < WORLD_LEVEL_COUNT ? ore_row(y, slot)[x] : 0u;
}

uint8_t world_ore_tier(uint8_t x, uint8_t y)
{
    if (!world_ore_remaining(x, y)) {
        return 0u;
    }
    return world_terrain_cells[y + 1u][x] - TERRAIN_ORE1 + 1u;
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
    ore_row(y, world_level_index(y))[x] = remaining;
    if (!remaining) {
        world_terrain_cells[y + 1u][x] = TERRAIN_ROCK;
        revise_rows(y + 1u, y + 1u);
        ++render_revision;
    }
    return amount;
}

bool world_rail_connected(uint8_t x, uint8_t y)
{
    uint8_t slot = site_slot(y);
    if (x >= WORLD_W || slot >= WORLD_LEVEL_COUNT || world_terrain_cells[y][SHAFT_X] != TERRAIN_SHAFT) {
        return false;
    }
    for (; x != SHAFT_X; x = inward(x)) {
        BuildingKind kind = world_building_cells[slot][x];
        if (kind != B_RAIL && kind != B_FAST_CART) {
            return false;
        }
    }
    return true;
}

bool world_drill_connected(uint8_t x, uint8_t y)
{
    return in_bounds(x, y) && gallery_column(x) && world_terrain_cells[y][x] == TERRAIN_AIR &&
           world_rail_connected(inward(x), y);
}

static void sink_shaft(void)
{
    uint8_t y, previous = world_shaft_depth;
    world_shaft_depth += WORLD_SINK_STEP;
    for (y = previous + 1u; y <= world_shaft_depth; ++y) {
        world_terrain_cells[y][SHAFT_X] = TERRAIN_SHAFT;
    }
    revise_rows(previous, world_shaft_depth + 1u);
}

static void cut_tunnel(uint8_t x, uint8_t y, uint8_t slot)
{
    if (!world_chosen_levels[slot]) {
        uint8_t other = nominal_level_y(slot);
        if (y == other) {
            other -= WORLD_SHALLOW_OFFSET;
        }
        world_chosen_levels[slot] = y;
        revise_rows(other - 1u, other + 1u);
    }
    open_drift_cell(x, y);
    revise_rows(y - 1u, y + 1u);
}

PlacementReason world_place(uint8_t x, uint8_t y, BuildingKind kind, uint8_t tech_flags)
{
    uint8_t slot;
    PlacementReason reason = world_place_reason(x, y, kind, tech_flags);
    if (reason != P_OK) {
        return reason;
    }

    switch (kind) {
    case B_SINK:
        sink_shaft();
        break;
    case B_TUNNEL:
        cut_tunnel(x, y, world_level_index(y));
        break;
    case B_LAMP:
        install_lamp(x, site_slot(y));
        revise_rows(y - 1u, y);
        break;
    default:
        slot = site_slot(y);
        if (kind == B_ARC) {
            world_building_cells[slot][world_arc_capacitor_x(x)] = B_ARC_CAPACITOR;
        }
        world_building_cells[slot][x] = kind;
        revise_rows(y, y);
        break;
    }
    ++render_revision;
    return P_OK;
}
