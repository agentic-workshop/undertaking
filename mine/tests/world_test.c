#include "world.h"

#include <assert.h>
#include <stdio.h>
#include <string.h>

typedef struct {
    uint8_t terrain[WORLD_H][WORLD_W];
    uint8_t buildings[WORLD_H][WORLD_W];
    uint8_t ore[WORLD_H][WORLD_W];
} WorldSnapshot;

static void snapshot(WorldSnapshot *result)
{
    uint8_t x, y;
    for (y = 0; y < WORLD_H; ++y) {
        for (x = 0; x < WORLD_W; ++x) {
            result->terrain[y][x] = world_terrain(x, y);
            result->buildings[y][x] = world_building(x, y);
            result->ore[y][x] = world_ore_remaining(x, y);
        }
    }
}

static void test_geology(void)
{
    static const uint8_t highest_grade[] = {1u, 2u, 2u, 3u};
    static const uint8_t sale_value[] = {0u, 5u, 8u, 12u};
    uint32_t grade_totals[4] = {0u};
    uint16_t seed = 65535u;
    unsigned sample;

    for (sample = 0; sample < 512u; ++sample) {
        uint32_t gross_ore_value = 0u;
        uint8_t band, x, y;
        world_init(seed);
        seed += 25173u;
        for (y = 0; y < WORLD_H; ++y) {
            assert(world_terrain(SHAFT_X, y) == TERRAIN_SHAFT);
        }
        for (x = 0; x < WORLD_W; ++x) {
            if (x == SHAFT_X) {
                continue;
            }
            for (y = 0; y <= WORLD_SURFACE_Y; ++y) {
                assert(world_terrain(x, y) == TERRAIN_AIR);
            }
            assert(world_terrain(x, WORLD_SURFACE_Y + 1u) == TERRAIN_SURFACE);
        }

        for (band = 0; band < WORLD_LEVEL_COUNT; ++band) {
            unsigned left_deposits = 0u, right_deposits = 0u;
            uint8_t grades[4] = {0u};
            uint8_t minimum = 32u + band * 24u;
            y = WORLD_FIRST_LEVEL_Y + band * WORLD_LEVEL_STRIDE;
            assert(world_terrain(WORLD_GALLERY_LEFT - 1u, y) == TERRAIN_ROCK);
            assert(world_terrain(WORLD_GALLERY_RIGHT + 1u, y) == TERRAIN_ROCK);
            assert(world_terrain(WORLD_GALLERY_LEFT - 1u, y - 1u) == TERRAIN_ROCK);
            assert(world_terrain(WORLD_GALLERY_RIGHT + 1u, y - 1u) == TERRAIN_ROCK);
            assert(world_place_reason(WORLD_GALLERY_LEFT, y - 1u, B_TURRET, 0u) == P_SUPPORT);
            assert(world_ore_remaining(SHAFT_X - 1u, y) == 0u);
            assert(world_ore_remaining(SHAFT_X + 1u, y) == 0u);

            for (x = WORLD_GALLERY_LEFT; x <= WORLD_GALLERY_RIGHT; ++x) {
                uint8_t amount = world_ore_remaining(x, y);
                uint8_t tier = world_ore_tier(x, y);
                if (x == SHAFT_X) {
                    assert(amount == 0u && tier == 0u);
                    continue;
                }
                assert(world_terrain(x, y) == TERRAIN_AIR);
                assert(world_terrain(x, y - 1u) == TERRAIN_AIR);
                assert(world_ore_remaining(x, y - 1u) == 0u);
                if (amount == 0u) {
                    assert(tier == 0u);
                    assert(world_terrain(x, y + 1u) == TERRAIN_ROCK);
                    continue;
                }
                assert(tier >= 1u && tier <= highest_grade[band]);
                assert(world_terrain(x, y + 1u) == TERRAIN_ORE1 + tier - 1u);
                assert(amount >= minimum && amount <= minimum + 16u);
                ++grades[tier];
                if (band > 0u) ++grade_totals[tier];
                gross_ore_value += amount * sale_value[tier];
                if (x < SHAFT_X) {
                    ++left_deposits;
                } else {
                    ++right_deposits;
                }
            }
            assert(left_deposits > 0u && right_deposits > 0u);
            assert(grades[1] >= 2u && grades[highest_grade[band]] > 0u);
            assert(grades[3] == (band == WORLD_LEVEL_COUNT - 1u));
        }

        /* Four bands, 14 possible deposits each, at their maximum grade and amount. */
        assert(gross_ore_value <= 14u * (48u * 5u + 71u * 8u + 95u * 8u + 119u * 12u));
        assert(world_building(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y) == B_DRILL);
        assert(world_building(8u, WORLD_FIRST_LEVEL_Y) == B_RAIL);
        assert(world_building(9u, WORLD_FIRST_LEVEL_Y) == B_RAIL);
        assert(world_building(WORLD_START_BOILER_X, WORLD_SURFACE_Y) == B_BOILER);
        assert(world_building(WORLD_START_CRANE_X, WORLD_SURFACE_Y) == B_CRANE);
        assert(world_ore_remaining(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y) == 48u);
        assert(world_drill_connected(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y));
        assert(world_ore_tier(WORLD_BACKUP_DRILL_X, WORLD_FIRST_LEVEL_Y) == 1u);
    }
    assert(grade_totals[1] > grade_totals[2] && grade_totals[2] > grade_totals[3]);

    world_init(2u);
    assert(world_ore_tier(12u, 56u) == 3u);
    world_init(427u);
    assert(world_ore_tier(7u, 24u) == 2u);
    world_init(0x51a7u);
    assert(world_ore_remaining(WORLD_BACKUP_DRILL_X, WORLD_FIRST_LEVEL_Y) == 45u);
}

static void test_seed_replay(void)
{
    WorldSnapshot first, second;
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
    world_init(42u);
    snapshot(&second);
    assert(memcmp(&first, &second, sizeof first) == 0);
}

int main(void)
{
    test_geology();
    test_seed_replay();
    puts("world: seeded geology, accessible deposits and fresh-start replay passed");
    return 0;
}
