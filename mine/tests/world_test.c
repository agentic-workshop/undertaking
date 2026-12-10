#include "world.h"

#include <assert.h>
#include <stdio.h>
#include <string.h>

typedef struct {
    Terrain terrain[WORLD_H][WORLD_W];
    BuildingKind buildings[WORLD_H][WORLD_W], rails[WORLD_H][WORLD_W];
    uint8_t ore[WORLD_H][WORLD_W];
    bool lamps[WORLD_H][WORLD_W], lit[WORLD_H][WORLD_W];
    uint8_t shaft;
} WorldSnapshot;

static void snapshot(WorldSnapshot *result)
{
    uint8_t x, y;
    memset(result, 0, sizeof *result);
    for (y = 0; y < WORLD_H; ++y) {
        for (x = 0; x < WORLD_W; ++x) {
            result->terrain[y][x] = world_terrain(x, y);
            result->buildings[y][x] = world_building(x, y);
            result->rails[y][x] = world_rail_kind(x, y);
            result->ore[y][x] = world_ore_remaining(x, y);
            result->lamps[y][x] = world_has_lamp(x, y);
            result->lit[y][x] = world_is_lit(x, y);
        }
    }
    result->shaft = world_shaft_bottom();
}

static bool solid(Terrain terrain)
{
    return (terrain >= TERRAIN_ROCK && terrain <= TERRAIN_ORE3) ||
           terrain == TERRAIN_ORE_CLEAVABLE || terrain == TERRAIN_ORE_FOXFIRE;
}

static void check_start(void)
{
    uint8_t x, y;
    assert(world_shaft_bottom() == WORLD_FIRST_LEVEL_Y);
    assert(world_terrain(WORLD_W, WORLD_H) == TERRAIN_ROCK);
    assert(world_building(WORLD_W, WORLD_H) == B_NONE);
    assert(world_row_revision(WORLD_H) == 0u);
    assert(world_gallery_open(WORLD_FIRST_LEVEL_Y));
    assert(!world_gallery_open(WORLD_FIRST_LEVEL_Y + 1u));
    for (y = 0; y < WORLD_H; ++y) {
        for (x = 0; x < WORLD_W; ++x) {
            Terrain tile = world_terrain(x, y);
            bool starter = (y == WORLD_FIRST_LEVEL_Y || y + 1u == WORLD_FIRST_LEVEL_Y) &&
                           x >= WORLD_START_DRILL_X && x < SHAFT_X;
            if (x == SHAFT_X) {
                assert(tile == (y <= WORLD_FIRST_LEVEL_Y ? TERRAIN_SHAFT : TERRAIN_ROCK));
            } else if (y <= WORLD_SURFACE_Y || starter) {
                assert(tile == TERRAIN_AIR);
            } else if (y == WORLD_SURFACE_Y + 1u) {
                assert(tile == TERRAIN_SURFACE);
            } else {
                assert(solid(tile));
            }
            assert(world_is_gallery_pad(x, y) == (starter && y == WORLD_FIRST_LEVEL_Y));
        }
    }
    assert(world_building(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y) == B_DRILL);
    assert(world_rail_kind(8u, WORLD_FIRST_LEVEL_Y) == B_RAIL);
    assert(world_rail_kind(9u, WORLD_FIRST_LEVEL_Y) == B_RAIL);
    assert(world_building(WORLD_START_BOILER_X, WORLD_SURFACE_Y) == B_BOILER);
    assert(world_building(WORLD_START_CRANE_X, WORLD_SURFACE_Y) == B_CRANE);
    assert(world_has_lamp(8u, WORLD_FIRST_LEVEL_Y));
    assert(world_is_lit(SHAFT_X, WORLD_FIRST_LEVEL_Y));
    assert(world_is_lit(0u, WORLD_SURFACE_Y));
    assert(!world_is_lit(WORLD_W, WORLD_H));
    assert(world_ore_remaining(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y) == 48u);
    assert(world_drill_connected(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y));
    assert(world_ore_tier(WORLD_BACKUP_DRILL_X, WORLD_FIRST_LEVEL_Y) == 1u);
    assert(!world_drill_connected(WORLD_BACKUP_DRILL_X, WORLD_FIRST_LEVEL_Y));
}

static void check_ore_sites(void)
{
    static const uint8_t sale_value[] = {0u, 5u, 8u, 12u};
    uint32_t gross = 0u;
    uint8_t x, y;
    for (y = WORLD_FIRST_LEVEL_Y; y <= WORLD_LAST_LEVEL_Y; ++y) {
        bool west = false, east = false;
        for (x = WORLD_GALLERY_LEFT; x <= WORLD_GALLERY_RIGHT; ++x) {
            uint8_t amount = world_ore_remaining(x, y);
            uint8_t tier = world_ore_tier(x, y);
            if (!amount) {
                assert(tier == 0u);
                continue;
            }
            assert(x < SHAFT_X - 1u || x > SHAFT_X + 1u);
            assert(tier >= 1u && tier <= 3u);
            assert(solid(world_terrain(x, y + 1u)));
            if (x < SHAFT_X && tier == 1u) west = true;
            if (x > SHAFT_X) east = true;
            gross += amount * sale_value[tier];
        }
        assert(west && east);
    }
    assert(gross < UINT16_MAX - 44u);
}

static void test_geology(void)
{
    uint16_t seed = 65535u;
    unsigned sample;
    for (sample = 0; sample < 512u; ++sample) {
        world_init(seed);
        check_start();
        check_ore_sites();
        seed += 25173u;
    }
    world_init(2u);
    assert(world_ore_tier(12u, 56u) == 3u);
    world_init(427u);
    assert(world_ore_tier(7u, 24u) == 2u);
    world_init(0x51a7u);
    assert(world_ore_remaining(WORLD_BACKUP_DRILL_X, WORLD_FIRST_LEVEL_Y) == 45u);
}

static void test_reached_depths(void)
{
    uint8_t x, y;
    /* A fresh shaft per depth lets each face be checked independently. */
    for (y = WORLD_FIRST_LEVEL_Y; y <= WORLD_LAST_LEVEL_Y; ++y) {
        world_init(42u);
        while (world_shaft_bottom() < y)
            assert(world_place(SHAFT_X, world_shaft_bottom(), B_SINK, 0u) == P_OK);

        for (x = SHAFT_X - 1u; x >= WORLD_GALLERY_LEFT; --x) {
            if (world_is_gallery_pad(x, y)) continue;
            if (y == WORLD_FIRST_LEVEL_Y + 1u || y == WORLD_FIRST_LEVEL_Y + 2u) {
                assert(world_place_reason(x, y, B_TUNNEL, 0u) == P_TUNNEL_ROOF);
                break;
            }
            assert(world_tunnel_frontier(x, y));
            assert(world_place(x, y, B_TUNNEL, 0u) == P_OK);
            assert(world_is_gallery_pad(x, y));
            assert(world_terrain(x, y - 1u) == TERRAIN_AIR);
            assert(solid(world_terrain(x, y - 2u)) && solid(world_terrain(x, y + 1u)));
        }

        for (x = SHAFT_X + 1u; x <= WORLD_GALLERY_RIGHT; ++x) {
            assert(world_tunnel_frontier(x, y));
            assert(world_place(x, y, B_TUNNEL, 0u) == P_OK);
            assert(world_is_gallery_pad(x, y));
            assert(world_terrain(x, y - 1u) == TERRAIN_AIR);
            assert(solid(world_terrain(x, y - 2u)) && solid(world_terrain(x, y + 1u)));
        }
    }
}

static void test_seed_replay(void)
{
    static WorldSnapshot first, second, excavated;
    uint8_t revision = world_render_revision();
    world_init(42u);
    assert(world_render_revision() == (uint8_t)(revision + 1u));
    snapshot(&first);
    world_init(43u);
    snapshot(&second);
    assert(memcmp(first.terrain, second.terrain, sizeof first.terrain) != 0);
    assert(memcmp(first.ore, second.ore, sizeof first.ore) != 0);
    assert(memcmp(first.buildings, second.buildings, sizeof first.buildings) == 0);

    world_init(42u);
    assert(world_ore_take(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y, 48u) == 48u);
    assert(world_place(SHAFT_X - 1u, WORLD_SURFACE_Y, B_CRANE, 0u) == P_OK);
    assert(world_place(SHAFT_X, 8u, B_SINK, 0u) == P_OK);
    assert(world_place(SHAFT_X, 12u, B_SINK, 0u) == P_OK);
    assert(world_place(SHAFT_X, 16u, B_SINK, 0u) == P_OK);
    assert(world_place(11u, 17u, B_TUNNEL, 0u) == P_OK);
    assert(world_place(11u, 17u, B_LAMP, 0u) == P_OK);
    snapshot(&excavated);
    assert(memcmp(&first, &excavated, sizeof first) != 0);

    world_init(42u);
    snapshot(&second);
    assert(memcmp(&first, &second, sizeof first) == 0);
}

int main(void)
{
    test_geology();
    test_reached_depths();
    test_seed_replay();
    puts("world: arbitrary reached depths, seeded ore on either side, and fresh-start replay passed");
    return 0;
}
