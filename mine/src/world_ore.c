#include "minerals.h"
#include "world_internal.h"

#ifdef MINE_HOURS
#include "hours/geology.h"
#endif

enum { LEGACY_ROWS = 7, NO_LEGACY_ROW = LEGACY_ROWS };

/* The packed terrain stores stock. Only the original seams need per-cell types. */
#ifdef MINE_HOURS
static Terrain legacy_kinds[LEGACY_ROWS][WORLD_GALLERY_RIGHT - WORLD_GALLERY_LEFT - 2u];
uint16_t world_geology_seed;

static uint8_t legacy_column(uint8_t x)
{
    /* The three columns next to and including the shaft have no legacy ore. */
    return x - (x < SHAFT_X ? WORLD_GALLERY_LEFT : WORLD_GALLERY_LEFT + 3u);
}
#else
static Terrain legacy_kinds[LEGACY_ROWS][WORLD_GALLERY_RIGHT - WORLD_GALLERY_LEFT + 1u];
#define legacy_column(x) ((x) - WORLD_GALLERY_LEFT)
#endif
static uint8_t cleavable_y, foxfire_y;

static uint8_t draw_byte(uint16_t *state)
{
    *state = (uint16_t)(*state * 25173u + 13849u);
    return (uint8_t)(*state >> 8u);
}

static uint8_t legacy_row(uint8_t y)
{
    uint8_t band = y / WORLD_LEVEL_STRIDE;
    uint8_t offset = y % WORLD_LEVEL_STRIDE;
    if (offset == WORLD_FIRST_LEVEL_Y) return band * 2u;
    if (band && offset == WORLD_FIRST_LEVEL_Y - WORLD_SHALLOW_OFFSET) return band * 2u - 1u;
    return NO_LEGACY_ROW;
}

static void legacy_deposit(uint8_t row, uint8_t x, uint8_t y, Terrain kind, uint8_t stock)
{
    legacy_kinds[row][legacy_column(x)] = kind;
    world_terrain_cells[y + 1u][x] = stock;
}

static Terrain east_kind(uint8_t y)
{
    if (y == cleavable_y) return TERRAIN_ORE_CLEAVABLE;
    if (y == foxfire_y) return TERRAIN_ORE_FOXFIRE;
    if (y >= 52u) return TERRAIN_ORE3;
    return y >= 20u ? TERRAIN_ORE2 : TERRAIN_ORE1;
}

static uint8_t create_legacy_seam(uint8_t band, uint8_t shallow, uint16_t *state)
{
    uint8_t y = WORLD_FIRST_LEVEL_Y + band * WORLD_LEVEL_STRIDE;
    uint8_t row = band * 2u;
    uint8_t left = 3u + (draw_byte(state) & 3u);
    uint8_t east_roll = draw_byte(state);
    uint8_t minimum = 32u + band * 24u;
    uint8_t east = 14u + (east_roll & 3u);
    Terrain richest = TERRAIN_ORE1;
    uint8_t foxfire = 0;
    uint8_t x;

    if (shallow) {
        y -= WORLD_SHALLOW_OFFSET;
        --row;
        minimum -= 12u;
    }
    if (band == WORLD_LEVEL_COUNT - 1u) {
        foxfire = east_roll >= 192u;
        richest = foxfire ? TERRAIN_ORE_FOXFIRE : TERRAIN_ORE3;
        if (!shallow) east = 12u + east_roll % 7u;
    } else if (band) {
        richest = east_roll >= 224u ? TERRAIN_ORE_CLEAVABLE : TERRAIN_ORE2;
    }
    for (x = WORLD_GALLERY_LEFT; x <= WORLD_GALLERY_RIGHT; ++x) {
        uint8_t roll, stock;
        Terrain kind;
        if (x >= SHAFT_X - 1u && x <= SHAFT_X + 1u) continue;
        roll = draw_byte(state);
        stock = minimum + (roll >> 4u);
        if (x == left || x == left - 1u) {
            kind = TERRAIN_ORE1;
        } else if (x == east) {
            kind = richest;
            if (foxfire) stock += MINE_FOXFIRE_STOCK_BONUS;
        } else if ((roll & 7u) < 3u) {
            kind = band && roll >= 160u && roll < 200u ? TERRAIN_ORE2 : TERRAIN_ORE1;
        } else {
            continue;
        }
        legacy_deposit(row, x, y, kind, stock);
    }
    return foxfire;
}

void world_init_ore(uint16_t seed)
{
    uint16_t shallow_seed = seed ^ 0x5b4du;
    uint16_t pocket_seed = seed ^ 0x7913u;
    uint8_t selector = draw_byte(&pocket_seed);
    uint8_t band, y, foxfire = 0;

#ifdef MINE_HOURS
    world_geology_seed = seed;
#endif
    for (band = 0; band < WORLD_LEVEL_COUNT; ++band) {
        uint8_t draw;
        foxfire |= create_legacy_seam(band, 0u, &seed);
        /* Retain the original six draws once used for cavities. */
        for (draw = 0u; draw < 6u; ++draw) (void)draw_byte(&seed);
        if (band) foxfire |= create_legacy_seam(band, 1u, &shallow_seed);
    }
    legacy_deposit(0u, WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y, TERRAIN_ORE1, 48u);
    legacy_deposit(0u, WORLD_BACKUP_DRILL_X, WORLD_FIRST_LEVEL_Y, TERRAIN_ORE1,
                   32u + (draw_byte(&seed) & 15u));

#ifdef MINE_HOURS
    /* The nearest floor of each outer chamber is worth reaching with a heavy drill. */
    uint16_t seam = hours_cavern_seam(world_geology_seed, 0u);
    y = seam >> 8u;
    legacy_deposit(legacy_row(y), (uint8_t)seam, y, TERRAIN_ORE_CLEAVABLE, 60u);
    seam = hours_cavern_seam(world_geology_seed, 2u);
    y = seam >> 8u;
    legacy_deposit(legacy_row(y), (uint8_t)seam, y, TERRAIN_ORE_FOXFIRE, 104u);
#endif
    cleavable_y = 25u + selector % 11u;
    foxfire_y = !foxfire && selector >= 128u ? 53u + selector % 3u : 0u;
    for (y = WORLD_FIRST_LEVEL_Y + 1u; y < WORLD_LAST_LEVEL_Y; ++y) {
        uint8_t west, east, stock, x;
#ifdef MINE_HOURS
        uint8_t coal = 0u;
#endif
        if (legacy_row(y) != NO_LEGACY_ROW) continue;
        west = draw_byte(&pocket_seed);
        east = draw_byte(&pocket_seed);
        stock = 16u + (y >> 4u);
        x = WORLD_GALLERY_LEFT + west % 7u;
#ifdef MINE_HOURS
        if ((y & (WORLD_LEVEL_STRIDE - 1u)) == HOURS_FIRST_COAL_LEVEL) {
            coal = hours_coal_column(world_geology_seed, y);
            if (coal && coal < SHAFT_X) x = coal;
        }
#endif
        world_terrain_cells[y + 1u][x] = stock + (west & 7u);
        if (y <= WORLD_FIRST_LEVEL_Y + 2u) {
            x = WORLD_BACKUP_DRILL_X;
            stock = 32u + (east & 15u);
        } else {
            x = SHAFT_X + 2u + east % 7u;
#ifdef MINE_HOURS
            if (coal > SHAFT_X) x = coal;
#endif
            stock += east & 7u;
            if (y == foxfire_y) stock += MINE_FOXFIRE_STOCK_BONUS;
        }
        world_terrain_cells[y + 1u][x] = stock;
    }
}

Terrain world_solid_terrain(uint8_t x, uint8_t y)
{
    uint8_t pad = y - 1u;
    uint8_t row = legacy_row(pad);
#ifdef MINE_HOURS
    if (row == NO_LEGACY_ROW && (pad & (WORLD_LEVEL_STRIDE - 1u)) == HOURS_FIRST_COAL_LEVEL &&
        hours_coal(world_geology_seed, x, pad)) return TERRAIN_ORE_COAL;
#endif
    if (row != NO_LEGACY_ROW) return legacy_kinds[row][legacy_column(x)];
    return x < SHAFT_X ? TERRAIN_ORE1 : east_kind(pad);
}

uint8_t world_ore_remaining(uint8_t x, uint8_t y)
{
    uint8_t cell;
    if (x < WORLD_GALLERY_LEFT || x > WORLD_GALLERY_RIGHT ||
        y < WORLD_FIRST_LEVEL_Y || y > WORLD_LAST_LEVEL_Y) return 0;
    cell = world_terrain_cells[y + 1u][x];
    return cell < WORLD_CELL_FLOOR ? cell : 0;
}

Terrain world_ore_kind(uint8_t x, uint8_t y)
{
    return world_ore_remaining(x, y) ? world_solid_terrain(x, y + 1u) : TERRAIN_ROCK;
}

uint8_t world_ore_tier(uint8_t x, uint8_t y)
{
    switch (world_ore_kind(x, y)) {
#ifdef MINE_HOURS
    case TERRAIN_ORE_COAL:
#endif
    case TERRAIN_ORE1: return 1u;
    case TERRAIN_ORE2:
    case TERRAIN_ORE_CLEAVABLE: return 2u;
    case TERRAIN_ORE3:
    case TERRAIN_ORE_FOXFIRE: return 3u;
    default: return 0u;
    }
}

uint8_t world_ore_take(uint8_t x, uint8_t y, uint8_t amount)
{
    uint8_t remaining = world_ore_remaining(x, y);
    BuildingKind kind;
    if (!remaining) return 0;
    kind = world_building(x, y);
    if (kind != B_DRILL && kind != B_HEAVY_DRILL) return 0;
    if (amount > remaining) amount = remaining;
    remaining -= amount;
    world_terrain_cells[y + 1u][x] = remaining;
    if (!remaining) {
        world_revise_rows(y + 1u, y + 1u);
        world_revise_render();
    }
    return amount;
}
