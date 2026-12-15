/* Run against the same packed cells and placement rules used by the cartridge. */
#include <assert.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>

#include "campaign.h"
#include "hours/engineering.h"
#include "hours/geology.h"
#include "minerals.h"

static uint8_t drainage;

uint8_t hours_field_level(uint8_t tech)
{
    assert(tech == HX_DRAINAGE);
    return drainage;
}

/* Use the cartridge's v7 claim codec with an in-memory journal slot. */
enum { LIMIT=4080, VERSION=5, PRIOR=4, TRIAL_VERSION=6, WRITE_FAULT=LIMIT+2,
       MASK_BYTES=100, MAX_PADS=272, MAX_ORE=182 };
#define JOURNAL_VERSION 7
#define OFFICER_GROWTH ((STAFF-6u)*sizeof(Officer))
#define LEGACY_BYTES (offsetof(Realm,rail)-OFFICER_GROWTH)
#define V5_BYTES (offsetof(Realm,trial_rules)-OFFICER_GROWTH)
#define V6_BYTES (offsetof(Realm,hours)-OFFICER_GROWTH)
#define TAIL_BYTES (sizeof(Claim)-offsetof(Claim,surface))
#define FIXED_BYTES (sizeof(SimState)+TAIL_BYTES+MASK_BYTES)

Realm realm;
House house;
uint8_t trial_sane(void) { return 1u; }
void hours_init(uint8_t legacy) { (void)legacy; }
void house_repaired(void) { assert(0); }
void sim_defence_reset(SimMachine *machine) { (void)machine; assert(0); }

static uint8_t stored(const volatile uint8_t *out, const void *from, uint16_t bytes)
{
    const uint8_t *expected = from;
    while (bytes--) if (*out++ != *expected++) return 0;
    return 1;
}

#include "hours/save.inc"

extern uint8_t world_shaft_depth;
extern BuildingKind world_surface_buildings[WORLD_W];

static uint8_t occurrence[3][2][2][3];
static size_t coal_west[3], coal_east[3];
static uint16_t max_stock_cells, max_stored;

static void sink_to(uint8_t level)
{
    while (world_shaft_bottom() < level) {
        assert(world_place(SHAFT_X, world_shaft_bottom(), B_SINK, 0u) == P_OK);
    }
}

static void reject_cut(uint8_t x, uint8_t y, PlacementReason expected)
{
    uint8_t revision = world_render_revision();
    uint8_t cell = world_terrain_cells[y][x], roof = world_terrain_cells[y - 1u][x];
    uint16_t cash = mine_sim.cash, spent = mine_sim.spent;
    assert(world_tunnel_face(x, y));
    assert(!world_tunnel_frontier(x, y));
    assert(world_place_reason(x, y, B_TUNNEL, 0u) == expected);
    assert(world_place(x, y, B_TUNNEL, 0u) == expected);
    assert(sim_build(x, y, B_TUNNEL) == expected);
    assert(mine_sim.cash == cash && mine_sim.spent == spent);
    assert(world_render_revision() == revision);
    assert(world_terrain_cells[y][x] == cell);
    assert(world_terrain_cells[y - 1u][x] == roof);
}

static void verify_packed_geometry(void)
{
    uint16_t stock_cells = 0u;
    for (uint8_t y = WORLD_FIRST_LEVEL_Y; y <= WORLD_LAST_LEVEL_Y; ++y) {
        uint8_t row_stock = 0u;
        uint8_t row = y % WORLD_LEVEL_STRIDE;
        for (uint8_t x = WORLD_GALLERY_LEFT; x <= WORLD_GALLERY_RIGHT; ++x) {
            if (world_ore_remaining(x, y)) ++row_stock;
            if (!world_is_gallery_pad(x, y)) continue;
            assert(y <= world_shaft_bottom());
            assert(world_terrain_cells[y - 1u][x] == WORLD_CELL_HEADROOM);
            assert(world_terrain_cells[y - 2u][x] < WORLD_CELL_FLOOR);
        }
        assert(row_stock <= (row == WORLD_FIRST_LEVEL_Y ||
                             (y >= HOURS_FIRST_CAVERN_LEVEL &&
                              row == WORLD_FIRST_LEVEL_Y - WORLD_SHALLOW_OFFSET) ? 14u : 2u));
        stock_cells += row_stock;
    }
    assert(stock_cells <= MAX_ORE);
    if (stock_cells > max_stock_cells) max_stock_cells = stock_cells;
    for (uint8_t x = 0; x < WORLD_W; ++x) {
        for (uint8_t y = WORLD_LAST_LEVEL_Y + 2u; y < WORLD_H; ++y) {
            assert(world_terrain_cells[y][x] == 0u);
        }
    }
}

static void verify_opening(uint16_t seed)
{
    assert(world_ore_remaining(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y) == 48u);
    assert(world_ore_kind(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y) == TERRAIN_ORE1);
    assert(world_drill_connected(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y));
    for (uint8_t y = WORLD_FIRST_LEVEL_Y; y <= WORLD_FIRST_LEVEL_Y + 2u; ++y) {
        assert(world_ore_kind(WORLD_BACKUP_DRILL_X, y) == TERRAIN_ORE1);
        assert(!hours_coal(seed, WORLD_BACKUP_DRILL_X, y));
    }
    assert(world_place_reason(SHAFT_X + 1u, WORLD_FIRST_LEVEL_Y, B_TUNNEL, 0u) == P_OK);
    sink_to(HOURS_FIRST_COAL_LEVEL);
    assert(world_place(SHAFT_X - 1u, HOURS_FIRST_COAL_LEVEL, B_TUNNEL, 0u) == P_OK);
    assert(world_place(SHAFT_X - 2u, HOURS_FIRST_COAL_LEVEL, B_TUNNEL, 0u) == P_OK);
    assert(world_place(SHAFT_X - 1u, HOURS_FIRST_COAL_LEVEL, B_LAMP, 0u) == P_OK);
    assert(world_place(SHAFT_X - 1u, HOURS_FIRST_COAL_LEVEL, B_RAIL, 0u) == P_OK);
    assert(world_place(SHAFT_X - 2u, HOURS_FIRST_COAL_LEVEL, B_DRILL, 0u) == P_OK);
}

static void verify_coal(uint16_t seed)
{
    for (uint8_t band = 0; band < 3; ++band) {
        uint8_t y = HOURS_FIRST_COAL_LEVEL + band * WORLD_LEVEL_STRIDE;
        uint8_t found = 0u;
        for (uint8_t x = WORLD_GALLERY_LEFT; x <= WORLD_GALLERY_RIGHT; ++x) {
            uint8_t coal = hours_coal(seed, x, y);
            assert(coal == (world_ore_kind(x, y) == TERRAIN_ORE_COAL));
            if (!coal) continue;
            assert(x == SHAFT_X - 2u || x == SHAFT_X + 2u);
            if (x < SHAFT_X) ++coal_west[band];
            else ++coal_east[band];
            ++found;
        }
        assert(found == 1u);
    }
    assert(world_ore_tier(SHAFT_X - 2u, HOURS_FIRST_COAL_LEVEL) == 1u);
    uint8_t remaining = world_ore_remaining(SHAFT_X - 2u, HOURS_FIRST_COAL_LEVEL);
    uint8_t revision = world_row_revision(HOURS_FIRST_COAL_LEVEL + 1u);
    assert(world_ore_take(SHAFT_X - 2u, HOURS_FIRST_COAL_LEVEL, 127u) == remaining);
    assert(world_ore_remaining(SHAFT_X - 2u, HOURS_FIRST_COAL_LEVEL) == 0u);
    assert(world_ore_kind(SHAFT_X - 2u, HOURS_FIRST_COAL_LEVEL) == TERRAIN_ROCK);
    assert(world_row_revision(HOURS_FIRST_COAL_LEVEL + 1u) != revision);
}

static void verify_cavern(uint16_t seed, uint8_t band)
{
    uint16_t seam = hours_cavern_seam(seed, band);
    uint8_t y = seam >> 8u, x = (uint8_t)seam;
    uint8_t east = x > SHAFT_X;
    uint8_t near = east ? SHAFT_X + 1u : SHAFT_X - 1u;
    uint8_t far = east ? SHAFT_X - 1u : SHAFT_X + 1u;
    uint8_t hard_y = HOURS_FIRST_CAVERN_LEVEL + band * WORLD_LEVEL_STRIDE;
    uint8_t upper = y == hard_y;
    int step = east ? 1 : -1;
    uint8_t rooms = 0u;
    if (upper) hard_y += WORLD_SHALLOW_OFFSET;
    assert(!world_is_gallery_pad(x, y));
    sink_to(y);
    assert(world_is_gallery_pad(x, y));
    assert(world_terrain(x, y - 1u) == TERRAIN_CAVERN);
    assert(!world_drill_connected(x, y));
    if (!band) assert(world_ore_kind(x, y) == TERRAIN_ORE_CLEAVABLE);
    if (band == 2u) assert(world_ore_kind(x, y) == TERRAIN_ORE_FOXFIRE);
    for (int at = x; at >= (int)WORLD_GALLERY_LEFT && at <= (int)WORLD_GALLERY_RIGHT;
         at += step) {
        if (!world_is_gallery_pad((uint8_t)at, y)) break;
        ++rooms;
    }
    assert(rooms >= 2u && rooms <= 4u);
    occurrence[band][east][upper][rooms - 2u] = 1u;

    for (uint8_t at = near; at != x; at += step) {
        assert(world_place(at, y, B_TUNNEL, 0u) == P_OK);
        assert(world_place(at, y, B_LAMP, 0u) == P_OK);
        assert(world_place(at, y, B_RAIL, 0u) == P_OK);
    }
    assert(world_drill_connected(x, y));
    if (band != 1u) {
        uint8_t remaining = world_ore_remaining(x, y);
        assert(world_place(x, y, B_HEAVY_DRILL, TECH_HEAVY_DRILL) == P_OK);
        assert(world_ore_take(x, y, 1u) == 1u);
        assert(world_ore_remaining(x, y) == remaining - 1u);
    }

    assert(world_terrain(far, y) == TERRAIN_WATER);
    assert(world_terrain(far, y - 1u) == TERRAIN_WATER);
    drainage = 0u;
    reject_cut(far, y, P_WATER);
    drainage = 1u;
    uint16_t cash = mine_sim.cash, spent = mine_sim.spent;
    uint8_t price = sim_build_price(far, y, B_TUNNEL);
    assert(price);
    assert(sim_build(far, y, B_TUNNEL) == P_OK);
    assert(mine_sim.cash == cash - price && mine_sim.spent == spent + price);
    drainage = 0u;
    assert(world_is_gallery_pad(far, y));
    assert(world_terrain(far, y - 1u) == TERRAIN_AIR);

    sink_to(hard_y);
    assert(world_terrain(near, hard_y) == TERRAIN_HARD_ROCK);
    reject_cut(near, hard_y, P_HARD_ROCK);
    drainage = 5u;
    reject_cut(near, hard_y, P_HARD_ROCK);
    drainage = 0u;
    assert(world_place_reason(far, hard_y, B_TUNNEL, 0u) == P_OK);
}

static void verify_journal(uint16_t seed)
{
    Claim original = {0}, restored = {0};
    uint8_t journal[LIMIT] = {0};
    uint8_t kinds[WORLD_H][WORLD_W];

    original.sim.seed = seed;
    original.depth = world_shaft_bottom();
    memcpy(original.terrain, world_terrain_cells, sizeof original.terrain);
    memcpy(original.surface, world_surface_buildings, sizeof original.surface);
    for (uint8_t y = 0; y < WORLD_H; ++y) {
        for (uint8_t x = 0; x < WORLD_W; ++x) kinds[y][x] = world_terrain(x, y);
    }

    uint16_t offset = sizeof(Realm);
    assert(read_hours(journal, offset, JOURNAL_VERSION) == offset);
    uint16_t end = pack_hours(journal, offset, &original);
    assert(end < LIMIT);
    if (end - offset > max_stored) max_stored = end - offset;
    assert(unpack_hours(journal, offset, end, &restored) == end);
    assert(memcmp(&original, &restored, sizeof original) == 0);

    world_init(seed ^ 0xffffu);
    world_init(restored.sim.seed);
    /* campaign_fetch refreshes the seed, then overlays the packed claim state. */
    memcpy(world_terrain_cells, restored.terrain, sizeof restored.terrain);
    memcpy(world_surface_buildings, restored.surface, sizeof restored.surface);
    world_shaft_depth = restored.depth;
    assert(world_geology_seed == seed);
    for (uint8_t y = 0; y < WORLD_H; ++y) {
        for (uint8_t x = 0; x < WORLD_W; ++x) assert(world_terrain(x, y) == kinds[y][x]);
    }
    assert(world_ore_remaining(SHAFT_X - 2u, HOURS_FIRST_COAL_LEVEL) == 0u);
}

int main(void)
{
    uint8_t original[WORLD_H][WORLD_W];
    for (uint32_t n = 0; n <= UINT16_MAX; ++n) {
        uint16_t seed = (uint16_t)n;
        memset(&mine_sim, 0, sizeof mine_sim);
        mine_sim.cash = 400u;
        world_init(seed);
        if (!(n & 255u)) {
            memcpy(original, world_terrain_cells, sizeof original);
            world_init(seed ^ 0xffffu);
            world_init(seed);
            assert(memcmp(original, world_terrain_cells, sizeof original) == 0);
        }
        verify_packed_geometry();
        verify_opening(seed);
        verify_coal(seed);
        for (uint8_t band = 0; band < 3; ++band) verify_cavern(seed, band);
        sink_to(WORLD_LAST_LEVEL_Y);
        assert(world_place(SHAFT_X, WORLD_LAST_LEVEL_Y, B_SINK, 0u) == P_BEDROCK);
        verify_packed_geometry();
        if (!(n & 255u)) verify_journal(seed);
    }
    for (uint8_t band = 0; band < 3; ++band) {
        for (uint8_t side = 0; side < 2; ++side) {
            for (uint8_t high = 0; high < 2; ++high) {
                for (uint8_t rooms = 0; rooms < 3; ++rooms) assert(occurrence[band][side][high][rooms]);
            }
        }
    }
    printf("65536 deeds: starter and recovery ore, coal, three reachable caverns, "
           "dry bypasses, locked and drained water, permanent hard rock, and shaft limit\n");
    printf("Rejected hard and wet cuts left terrain, revision and till unchanged; "
           "drained cuts debited the quoted price once\n");
    printf("Coal west/east by level: %zu/%zu at 12, %zu/%zu at 28, %zu/%zu at 44\n",
           coal_west[0], coal_east[0], coal_west[1], coal_east[1], coal_west[2], coal_east[2]);
    printf("All 12 cavern side, height and size combinations observed in each band\n");
    printf("Max ore cells: %u/%u. V7 codec round trips: 256. "
           "Largest tested packed claim: %u bytes.\n",
           max_stock_cells, MAX_ORE, max_stored);
    return 0;
}
