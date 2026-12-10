#include "world.h"

#include <assert.h>
#include <stdio.h>
#include <string.h>

typedef struct {
    uint8_t terrain[WORLD_H][WORLD_W];
    uint8_t buildings[WORLD_H][WORLD_W];
    uint8_t ore[WORLD_H][WORLD_W];
    bool lamps[WORLD_H][WORLD_W];
    bool lit[WORLD_H][WORLD_W];
    uint8_t levels[WORLD_LEVEL_COUNT];
    bool chosen[WORLD_LEVEL_COUNT];
    uint8_t shaft;
} WorldSnapshot;

static void snapshot(WorldSnapshot *result)
{
    uint8_t x, y, level;
    memset(result, 0, sizeof *result);
    for (y = 0; y < WORLD_H; ++y) {
        for (x = 0; x < WORLD_W; ++x) {
            result->terrain[y][x] = world_terrain(x, y);
            result->buildings[y][x] = world_building(x, y);
            result->ore[y][x] = world_ore_remaining(x, y);
            result->lamps[y][x] = world_has_lamp(x, y);
            result->lit[y][x] = world_is_lit(x, y);
        }
    }
    for (level = 0; level < WORLD_LEVEL_COUNT; ++level) {
        result->levels[level] = world_level_y(level);
        result->chosen[level] = world_level_chosen(level);
    }
    result->shaft = world_shaft_bottom();
}

static uint32_t check_seam(uint8_t band, uint8_t y, bool shallow)
{
    static const uint8_t highest_grade[] = {1u, 2u, 2u, 3u};
    static const uint8_t sale_value[] = {0u, 5u, 8u, 12u};
    unsigned left_deposits = 0u, right_deposits = 0u;
    uint8_t grades[4] = {0u};
    uint8_t minimum = 32u + band * 24u;
    uint32_t value = 0u;
    uint8_t x;
    if (shallow) minimum -= 12u;
    assert(world_level_index(y) == band);
    assert(world_is_service_row(y));
    assert(world_ore_remaining(SHAFT_X - 1u, y) == 0u);
    assert(world_ore_remaining(SHAFT_X + 1u, y) == 0u);

    for (x = WORLD_GALLERY_LEFT; x <= WORLD_GALLERY_RIGHT; ++x) {
        uint8_t amount = world_ore_remaining(x, y);
        uint8_t tier = world_ore_tier(x, y);
        bool open = band == 0u && x >= WORLD_START_DRILL_X && x < SHAFT_X;
        if (x == SHAFT_X) {
            assert(amount == 0u && tier == 0u);
            continue;
        }
        assert(world_terrain(x, y) == (open ? TERRAIN_AIR : TERRAIN_ROCK));
        assert(world_terrain(x, y - 1u) == (open ? TERRAIN_AIR : TERRAIN_ROCK));
        assert(world_is_lit(x, y) == open);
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
        value += amount * sale_value[tier];
        if (x < SHAFT_X) ++left_deposits;
        else ++right_deposits;
    }
    assert(left_deposits > 0u && right_deposits > 0u);
    assert(grades[1] >= 2u && grades[highest_grade[band]] > 0u);
    assert(grades[3] == (band == WORLD_LEVEL_COUNT - 1u));
    return value;
}

static void test_geology(void)
{
    uint16_t seed = 65535u;
    unsigned sample;

    for (sample = 0; sample < 512u; ++sample) {
        uint32_t max_playable_value = 0u;
        uint8_t band, x, y;
        world_init(seed);
        seed += 25173u;
        assert(world_shaft_bottom() == WORLD_FIRST_LEVEL_Y);
        assert(!world_terrain_row(WORLD_H));
        assert(!world_building_row(WORLD_H));
        assert(!world_building_row(20u));
        assert(world_building_row(WORLD_FIRST_LEVEL_Y)[WORLD_START_DRILL_X] == B_DRILL);
        assert(world_building_row(WORLD_SURFACE_Y)[WORLD_START_BOILER_X] == B_BOILER);
        assert(world_row_revision(WORLD_H) == 0u);
        assert(world_level_index(WORLD_H) == WORLD_LEVEL_COUNT);
        assert(world_level_y(WORLD_LEVEL_COUNT) == WORLD_H);
        assert(!world_level_chosen(WORLD_LEVEL_COUNT));
        for (y = 0; y < WORLD_H; ++y) {
            const Terrain *row = world_terrain_row(y);
            assert(row);
            for (x = 0; x < WORLD_W; ++x) {
                Terrain tile = world_terrain(x, y);
                assert(tile == row[x]);
                if (x == SHAFT_X) {
                    assert(tile == (y <= WORLD_FIRST_LEVEL_Y ? TERRAIN_SHAFT : TERRAIN_ROCK));
                } else if (y <= WORLD_SURFACE_Y) {
                    assert(tile == TERRAIN_AIR);
                } else if (y == WORLD_SURFACE_Y + 1u) {
                    assert(tile == TERRAIN_SURFACE);
                } else if ((y == 7u || y == 8u) && x >= 7u && x <= 9u) {
                    assert(tile == TERRAIN_AIR);
                } else {
                    assert(tile >= TERRAIN_ROCK && tile <= TERRAIN_ORE3);
                }
            }
        }

        for (band = 0; band < WORLD_LEVEL_COUNT; ++band) {
            uint32_t value, shallow_value;
            y = WORLD_FIRST_LEVEL_Y + band * WORLD_LEVEL_STRIDE;
            assert(world_level_y(band) == y);
            assert(world_level_chosen(band) == (band == 0u));
            value = check_seam(band, y, false);
            if (band != 0u) {
                uint8_t shallow = y - WORLD_SHALLOW_OFFSET;
                shallow_value = check_seam(band, shallow, true);
                if (shallow_value > value) value = shallow_value;
            }
            max_playable_value += value;
        }

        /* Only one candidate row in each deeper band can contribute sales. */
        assert(max_playable_value <= 14u * (48u * 5u + 71u * 8u + 95u * 8u + 119u * 12u));
        assert(world_building(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y) == B_DRILL);
        assert(world_building(8u, WORLD_FIRST_LEVEL_Y) == B_RAIL);
        assert(world_building(9u, WORLD_FIRST_LEVEL_Y) == B_RAIL);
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

    world_init(2u);
    assert(world_ore_tier(12u, 56u) == 3u);
    world_init(427u);
    assert(world_ore_tier(7u, 24u) == 2u);
    world_init(0x51a7u);
    assert(world_ore_remaining(WORLD_BACKUP_DRILL_X, WORLD_FIRST_LEVEL_Y) == 45u);
}

static void test_seed_replay(void)
{
    WorldSnapshot first, second, excavated;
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
    assert(world_place(11u, 20u, B_TUNNEL, 0u) == P_OK);
    assert(world_place(11u, 20u, B_LAMP, 0u) == P_OK);
    snapshot(&excavated);
    assert(memcmp(&first, &excavated, sizeof first) != 0);

    world_init(42u);
    snapshot(&second);
    assert(memcmp(&first, &second, sizeof first) == 0);
}

int main(void)
{
    test_geology();
    test_seed_replay();
    puts("world: sealed starter mine, two seeded horizons per deeper band and fresh-start replay passed");
    return 0;
}
