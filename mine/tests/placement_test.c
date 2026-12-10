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

static void reject(uint8_t x, uint8_t y, BuildingKind kind, uint8_t tech,
                   PlacementReason expected)
{
    WorldSnapshot before, after;
    uint8_t revision = world_render_revision();
    snapshot(&before);
    assert(world_place_reason(x, y, kind, tech) == expected);
    assert(world_place(x, y, kind, tech) == expected);
    snapshot(&after);
    assert(memcmp(&before, &after, sizeof before) == 0);
    assert(world_render_revision() == revision);
}

static uint8_t first_right_deposit(uint8_t y, uint8_t tier)
{
    uint8_t x;
    for (x = SHAFT_X + 1u; x <= WORLD_GALLERY_RIGHT; ++x) {
        if (world_ore_tier(x, y) == tier) {
            return x;
        }
    }
    assert(0 && "missing right-hand deposit");
    return WORLD_W;
}

static void test_placement_guards(void)
{
    uint8_t level = WORLD_FIRST_LEVEL_Y;
    uint8_t deep = level + WORLD_LEVEL_STRIDE;
    uint8_t x, y;
    bool saw_cavity_pad = false;

    world_init(42u);
    assert(world_terrain(WORLD_W, level) == TERRAIN_ROCK);
    assert(world_terrain(0u, WORLD_H) == TERRAIN_ROCK);
    assert(world_building(WORLD_W, WORLD_SURFACE_Y) == B_NONE);
    assert(world_building(0u, WORLD_H) == B_NONE);
    assert(!world_rail_connected(WORLD_W, level));
    assert(!world_rail_connected(SHAFT_X, WORLD_H));
    assert(!world_drill_connected(0u, level));
    assert(!world_drill_connected(WORLD_GALLERY_RIGHT + 1u, level));
    assert(!world_drill_connected(SHAFT_X, level));
    assert(!world_drill_connected(8u, WORLD_SURFACE_Y));

    reject(WORLD_W, level, B_DRILL, 0u, P_BOUNDS);
    reject(0u, WORLD_H, B_BOILER, 0u, P_BOUNDS);
    reject(0u, WORLD_SURFACE_Y, B_NONE, 0u, P_KIND);
    reject(0u, WORLD_SURFACE_Y, B_COUNT, 0u, P_KIND);
    reject(0u, WORLD_SURFACE_Y, B_ARC_CAPACITOR, 0u, P_KIND);
    reject(WORLD_START_DRILL_X, level, B_HEAVY_DRILL, TECH_ARC, P_LOCKED);
    reject(7u, WORLD_SURFACE_Y, B_ARC, 0u, P_LOCKED);
    reject(9u, level, B_FAST_CART, 0u, P_LOCKED);
    reject(SHAFT_X, WORLD_SURFACE_Y, B_ARMOURED_LIFT, 0u, P_LOCKED);
    reject(SHAFT_X, level, B_RAIL, 0u, P_SHAFT);
    reject(SHAFT_X, level, B_ARMOURED_LIFT, TECH_ARMOURED_LIFT, P_SHAFT);
    reject(SHAFT_X - 1u, WORLD_SURFACE_Y, B_ARMOURED_LIFT, TECH_ARMOURED_LIFT, P_SHAFT);
    reject(WORLD_START_DRILL_X, level, B_DRILL, 0u, P_OCCUPIED);
    reject(9u, level, B_HEAVY_DRILL, TECH_HEAVY_DRILL, P_OCCUPIED);
    reject(9u, level, B_ARC, TECH_ARC, P_OCCUPIED);
    reject(WORLD_START_DRILL_X, level, B_FAST_CART, TECH_FAST_CART, P_OCCUPIED);
    reject(WORLD_TRUCK_X, WORLD_SURFACE_Y, B_BOILER, 0u, P_OCCUPIED);
    reject(1u, level, B_BOILER, 0u, P_SPACE);
    reject(1u, WORLD_SURFACE_Y - 1u, B_TURRET, 0u, P_SUPPORT);
    reject(1u, WORLD_SURFACE_Y, B_DRILL, 0u, P_ORE);
    reject(SHAFT_X + 1u, level, B_DRILL, 0u, P_ORE);
    reject(first_right_deposit(deep, 2u), deep, B_DRILL, 0u, P_TIER);
    reject(WORLD_BACKUP_DRILL_X, level, B_DRILL, 0u, P_ROUTE);
    reject(WORLD_BACKUP_DRILL_X + 1u, level, B_RAIL, 0u, P_ROUTE);
    reject(WORLD_BACKUP_DRILL_X, level, B_RAIL, 0u, P_RESERVED);
    reject(WORLD_BACKUP_DRILL_X, level, B_BOILER, 0u, P_RESERVED);
    reject(SHAFT_X + 1u, level, B_TURRET, 0u, P_RESERVED);
    reject(1u, WORLD_SURFACE_Y, B_CRANE, 0u, P_ROUTE);
    reject(SHAFT_X + 1u, level, B_CRANE, 0u, P_ROUTE);
    reject(4u, level, B_ARC, TECH_ARC, P_UPGRADE);
    reject(1u, WORLD_SURFACE_Y, B_FAST_CART, TECH_FAST_CART, P_UPGRADE);

    for (y = level + 2u; y < level + WORLD_LEVEL_STRIDE; ++y) {
        for (x = 0u; x < WORLD_W; ++x) {
            if (world_terrain(x, y) == TERRAIN_AIR &&
                world_terrain(x, y + 1u) == TERRAIN_ROCK) {
                reject(x, y, B_TURRET, 0u, P_SPACE);
                saw_cavity_pad = true;
            }
        }
    }
    assert(saw_cavity_pad);
}

static void test_arc_footprint(void)
{
    uint8_t level = WORLD_FIRST_LEVEL_Y;
    uint8_t deeper = level + WORLD_LEVEL_STRIDE;
    uint8_t revision;

    world_init(42u);
    reject(SHAFT_X, level, B_ARC, TECH_ARC, P_SHAFT);
    reject(SHAFT_X + 1u, level, B_ARC, TECH_ARC, P_RESERVED);
    reject(3u, WORLD_SURFACE_Y - 1u, B_ARC, TECH_ARC, P_SUPPORT);
    assert(world_place(0u, WORLD_SURFACE_Y, B_TURRET, 0u) == P_OK);
    reject(0u, WORLD_SURFACE_Y, B_ARC, TECH_ARC, P_BOUNDS);
    assert(world_place(4u, WORLD_SURFACE_Y, B_TURRET, 0u) == P_OK);
    reject(4u, WORLD_SURFACE_Y, B_ARC, TECH_ARC, P_SPACE);
    assert(world_place(WORLD_GALLERY_LEFT, deeper, B_TURRET, 0u) == P_OK);
    reject(WORLD_GALLERY_LEFT, deeper, B_ARC, TECH_ARC, P_SPACE);

    assert(world_place(4u, level, B_TURRET, 0u) == P_OK);
    assert(world_place(3u, level, B_BOILER, 0u) == P_OK);
    reject(4u, level, B_ARC, TECH_ARC, P_OCCUPIED);
    assert(world_building(4u, level) == B_TURRET);
    assert(world_building(3u, level) == B_BOILER);

    assert(world_place(13u, level, B_TURRET, 0u) == P_OK);
    assert(world_arc_capacitor_x(13u) == 14u);
    assert(world_building(14u, level) == B_NONE);
    revision = world_render_revision();
    assert(world_place_reason(13u, level, B_ARC, TECH_ARC) == P_OK);
    assert(world_render_revision() == revision);
    assert(world_building(13u, level) == B_TURRET);
    assert(world_building(14u, level) == B_NONE);
    assert(world_place(13u, level, B_ARC, TECH_ARC) == P_OK);
    assert(world_building(13u, level) == B_ARC);
    assert(world_building(14u, level) == B_ARC_CAPACITOR);
    assert(world_render_revision() == (uint8_t)(revision + 1u));
    reject(14u, level, B_TURRET, 0u, P_OCCUPIED);
    assert(world_place(SHAFT_X + 1u, level, B_RAIL, 0u) == P_OK);
    assert(world_place(WORLD_BACKUP_DRILL_X, level, B_DRILL, 0u) == P_OK);
}

static void test_recovery_and_upgrade(void)
{
    uint8_t level = WORLD_FIRST_LEVEL_Y;
    uint8_t deep = level + 3u * WORLD_LEVEL_STRIDE;
    uint8_t x, target, saved_ore, revision;

    world_init(42u);
    assert(world_place(SHAFT_X, WORLD_SURFACE_Y, B_ARMOURED_LIFT,
                       TECH_ARMOURED_LIFT) == P_OK);
    assert(world_terrain(SHAFT_X, WORLD_SURFACE_Y) == TERRAIN_SHAFT);
    assert(world_building(SHAFT_X, WORLD_SURFACE_Y) == B_ARMOURED_LIFT);
    reject(SHAFT_X, WORLD_SURFACE_Y, B_ARMOURED_LIFT, TECH_ARMOURED_LIFT, P_OCCUPIED);
    assert(world_place(SHAFT_X - 1u, WORLD_SURFACE_Y, B_CRANE, 0u) == P_OK);
    assert(world_place(3u, level, B_TURRET, 0u) == P_OK);
    assert(world_place(3u, level, B_ARC, TECH_ARC) == P_OK);
    assert(world_building(3u, level) == B_ARC);
    assert(world_building(2u, level) == B_ARC_CAPACITOR);
    assert(world_place(WORLD_TRUCK_X, level, B_TURRET, 0u) == P_OK);

    saved_ore = world_ore_remaining(WORLD_START_DRILL_X, level);
    revision = world_render_revision();
    assert(world_place(WORLD_START_DRILL_X, level, B_HEAVY_DRILL, TECH_HEAVY_DRILL) == P_OK);
    assert(world_ore_remaining(WORLD_START_DRILL_X, level) == saved_ore);
    assert(world_render_revision() == (uint8_t)(revision + 1u));
    revision = world_render_revision();
    assert(world_ore_take(WORLD_START_DRILL_X, level, 0u) == 0u);
    assert(world_ore_take(WORLD_START_DRILL_X, level, 1u) == 1u);
    assert(world_ore_remaining(WORLD_START_DRILL_X, level) == saved_ore - 1u);
    assert(world_render_revision() == revision);
    assert(world_ore_take(WORLD_START_DRILL_X, level, 255u) == saved_ore - 1u);
    assert(world_render_revision() == (uint8_t)(revision + 1u));
    assert(world_terrain(WORLD_START_DRILL_X, level + 1u) == TERRAIN_ROCK);
    assert(world_ore_tier(WORLD_START_DRILL_X, level) == 0u);
    assert(world_ore_take(WORLD_START_DRILL_X, level, 1u) == 0u);
    assert(world_ore_take(WORLD_BACKUP_DRILL_X, level, 1u) == 0u);
    assert(world_ore_take(WORLD_W, WORLD_H, 1u) == 0u);

    assert(world_place(9u, level, B_FAST_CART, TECH_FAST_CART) == P_OK);
    assert(world_rail_connected(8u, level));
    assert(world_drill_connected(WORLD_START_DRILL_X, level));
    assert(world_place(11u, level, B_RAIL, 0u) == P_OK);
    assert(world_drill_connected(WORLD_BACKUP_DRILL_X, level));
    assert(world_place(WORLD_BACKUP_DRILL_X, level, B_DRILL, 0u) == P_OK);
    assert(world_ore_take(WORLD_BACKUP_DRILL_X, level, 1u) == 1u);
    reject(WORLD_BACKUP_DRILL_X + 1u, level, B_RAIL, 0u, P_ROUTE);

    target = first_right_deposit(deep, 3u);
    reject(target, deep, B_HEAVY_DRILL, TECH_HEAVY_DRILL, P_ROUTE);
    for (x = SHAFT_X + 1u; x < target; ++x) {
        assert(world_place(x, deep, B_RAIL, 0u) == P_OK);
    }
    assert(world_place(target, deep, B_HEAVY_DRILL, TECH_HEAVY_DRILL) == P_OK);
    assert(world_ore_tier(target, deep) == 3u);
    saved_ore = world_ore_remaining(target, deep);
    assert(world_ore_take(target, deep, 5u) == 5u);
    assert(world_ore_remaining(target, deep) == saved_ore - 5u);
    assert(world_ore_tier(target, deep) == 3u);
}

int main(void)
{
    uint8_t reason;
    test_placement_guards();
    test_arc_footprint();
    test_recovery_and_upgrade();
    for (reason = P_OK; reason <= P_RESERVED; ++reason) {
        assert(world_reason_text(reason)[0] != '\0');
    }
    assert(strcmp(world_reason_text(255u), "INVALID") == 0);
    puts("placement: atomic rejections, recovery, routing and upgrades passed");
    return 0;
}
