#include "world.h"

#include <assert.h>
#include <stdio.h>
#include <string.h>

typedef struct {
    uint8_t terrain[WORLD_H][WORLD_W];
    uint8_t buildings[WORLD_H][WORLD_W];
    uint8_t track[WORLD_H][WORLD_W];
    uint8_t ore[WORLD_H][WORLD_W];
    bool lamps[WORLD_H][WORLD_W];
    bool lit[WORLD_H][WORLD_W];
    uint8_t revisions[WORLD_H];
    uint8_t shaft;
} WorldSnapshot;

static void snapshot(WorldSnapshot *result)
{
    uint8_t x, y;
    memset(result, 0, sizeof *result);
    for (y = 0; y < WORLD_H; ++y) {
        result->revisions[y] = world_row_revision(y);
        for (x = 0; x < WORLD_W; ++x) {
            result->terrain[y][x] = world_terrain(x, y);
            result->buildings[y][x] = world_building(x, y);
            result->track[y][x] = world_rail_kind(x, y);
            result->ore[y][x] = world_ore_remaining(x, y);
            result->lamps[y][x] = world_has_lamp(x, y);
            result->lit[y][x] = world_is_lit(x, y);
        }
    }
    result->shaft = world_shaft_bottom();
}

static void reject(uint8_t x, uint8_t y, BuildingKind kind, uint8_t tech,
                   PlacementReason expected)
{
    WorldSnapshot before, after;
    uint8_t revision = world_render_revision();
    snapshot(&before);
    PlacementReason actual = world_place_reason(x, y, kind, tech);
    if (actual != expected) {
        fprintf(stderr, "x=%u depth=%u kind=%u: expected %s, got %s\n",
                x, y, kind, world_reason_text(expected), world_reason_text(actual));
    }
    assert(actual == expected);
    assert(world_place(x, y, kind, tech) == expected);
    snapshot(&after);
    assert(memcmp(&before, &after, sizeof before) == 0);
    assert(world_render_revision() == revision);
}

static void sink_to(uint8_t y)
{
    while (world_shaft_bottom() < y) {
        assert(world_place(SHAFT_X, world_shaft_bottom(), B_SINK, 0u) == P_OK);
    }
}

static void open_drift_to(uint8_t target, uint8_t y)
{
    int direction = target < SHAFT_X ? -1 : 1;
    int x;
    for (x = (int)SHAFT_X + direction; x != (int)target + direction; x += direction) {
        if (!world_is_gallery_pad(x, y)) {
            assert(world_place(x, y, B_TUNNEL, 0u) == P_OK);
        }
    }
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
    uint8_t target;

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
    reject(9u, level, B_HEAVY_DRILL, TECH_HEAVY_DRILL, P_ORE);
    reject(9u, level, B_ARC, TECH_ARC, P_UPGRADE);
    reject(WORLD_START_DRILL_X, level, B_FAST_CART, TECH_FAST_CART, P_UPGRADE);
    reject(WORLD_TRUCK_X, WORLD_SURFACE_Y, B_BOILER, 0u, P_OCCUPIED);
    reject(1u, level, B_BOILER, 0u, P_SPACE);
    reject(1u, WORLD_SURFACE_Y - 1u, B_TURRET, 0u, P_SUPPORT);
    reject(1u, WORLD_SURFACE_Y, B_DRILL, 0u, P_ORE);
    reject(WORLD_BACKUP_DRILL_X, level, B_DRILL, 0u, P_SPACE);
    reject(WORLD_BACKUP_DRILL_X, level, B_TUNNEL, 0u, P_FRONTIER);
    open_drift_to(13u, level);
    reject(SHAFT_X + 1u, level, B_RAIL, 0u, P_DARK);
    assert(world_place(13u, level, B_LAMP, 0u) == P_OK);
    reject(SHAFT_X + 1u, level, B_DRILL, 0u, P_ORE);
    reject(WORLD_BACKUP_DRILL_X, level, B_DRILL, 0u, P_ROUTE);
    reject(WORLD_BACKUP_DRILL_X + 1u, level, B_RAIL, 0u, P_ROUTE);
    reject(WORLD_BACKUP_DRILL_X, level, B_RAIL, 0u, P_ROUTE);
    reject(WORLD_BACKUP_DRILL_X, level, B_BOILER, 0u, P_RESERVED);
    reject(SHAFT_X + 1u, level, B_TURRET, 0u, P_RESERVED);
    reject(1u, WORLD_SURFACE_Y, B_CRANE, 0u, P_ROUTE);
    reject(SHAFT_X + 1u, level, B_CRANE, 0u, P_ROUTE);
    open_drift_to(3u, level);
    assert(world_place(4u, level, B_LAMP, 0u) == P_OK);
    reject(4u, level, B_ARC, TECH_ARC, P_UPGRADE);
    reject(1u, WORLD_SURFACE_Y, B_FAST_CART, TECH_FAST_CART, P_UPGRADE);
    reject(WORLD_START_DRILL_X, level - 1u, B_TURRET, 0u, P_SUPPORT);

    target = first_right_deposit(deep, 2u);
    sink_to(deep);
    open_drift_to(target, deep);
    assert(world_place(target, deep, B_LAMP, 0u) == P_OK);
    reject(target, deep, B_DRILL, 0u, P_TIER);
}

static void test_arc_footprint(void)
{
    uint8_t level = WORLD_FIRST_LEVEL_Y;
    uint8_t deeper = level + WORLD_LEVEL_STRIDE;
    uint8_t revision;

    world_init(42u);
    open_drift_to(3u, level);
    assert(world_place(4u, level, B_LAMP, 0u) == P_OK);
    open_drift_to(16u, level);
    assert(world_place(13u, level, B_LAMP, 0u) == P_OK);
    reject(SHAFT_X, level, B_ARC, TECH_ARC, P_SHAFT);
    reject(SHAFT_X + 1u, level, B_ARC, TECH_ARC, P_RESERVED);
    reject(3u, WORLD_SURFACE_Y - 1u, B_ARC, TECH_ARC, P_SUPPORT);
    assert(world_place(0u, WORLD_SURFACE_Y, B_TURRET, 0u) == P_OK);
    reject(0u, WORLD_SURFACE_Y, B_ARC, TECH_ARC, P_BOUNDS);
    assert(world_place(4u, WORLD_SURFACE_Y, B_TURRET, 0u) == P_OK);
    reject(4u, WORLD_SURFACE_Y, B_ARC, TECH_ARC, P_SPACE);
    sink_to(deeper);
    open_drift_to(WORLD_GALLERY_LEFT, deeper);
    assert(world_place(WORLD_GALLERY_LEFT, deeper, B_LAMP, 0u) == P_OK);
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
    assert(world_place(15u, level, B_TURRET, 0u) == P_OK);
    reject(15u, level, B_ARC, TECH_ARC, P_DARK);
    assert(world_place(16u, level, B_LAMP, 0u) == P_OK);
    assert(world_place(15u, level, B_ARC, TECH_ARC) == P_OK);
    assert(world_building(16u, level) == B_ARC_CAPACITOR);
    assert(world_has_lamp(16u, level));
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
    open_drift_to(2u, level);
    assert(world_place(3u, level, B_LAMP, 0u) == P_OK);
    open_drift_to(WORLD_TRUCK_X, level);
    assert(world_place(13u, level, B_LAMP, 0u) == P_OK);
    assert(world_place(WORLD_TRUCK_X, level, B_LAMP, 0u) == P_OK);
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
    assert(world_place(WORLD_BACKUP_DRILL_X, level, B_LAMP, 0u) == P_OK);
    assert(world_building(WORLD_BACKUP_DRILL_X, level) == B_DRILL);
    reject(WORLD_BACKUP_DRILL_X, level, B_LAMP, 0u, P_OCCUPIED);
    assert(world_ore_take(WORLD_BACKUP_DRILL_X, level, 1u) == 1u);
    reject(WORLD_BACKUP_DRILL_X + 1u, level, B_RAIL, 0u, P_ROUTE);
    assert(world_place(WORLD_BACKUP_DRILL_X, level, B_RAIL, 0u) == P_OK);
    assert(world_building(WORLD_BACKUP_DRILL_X, level) == B_DRILL);
    assert(world_has_lamp(WORLD_BACKUP_DRILL_X, level));
    assert(world_place(WORLD_BACKUP_DRILL_X + 1u, level, B_RAIL, 0u) == P_OK);
    assert(world_rail_connected(WORLD_BACKUP_DRILL_X + 1u, level));

    target = first_right_deposit(deep, 3u);
    sink_to(deep);
    open_drift_to(target, deep);
    assert(world_place(13u < target ? 13u : target, deep, B_LAMP, 0u) == P_OK);
    if (!world_is_lit(target, deep)) {
        assert(world_place(target, deep, B_LAMP, 0u) == P_OK);
    }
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

static void set_west_plant(uint8_t level)
{
    assert(world_place(5u, level, B_BOILER, 0u) == P_OK);
    assert(world_place(4u, level, B_TURRET, 0u) == P_OK);
    assert(world_place(4u, level, B_ARC, TECH_ARC) == P_OK);
}

static void test_layered_rail(void)
{
    const uint8_t level = WORLD_FIRST_LEVEL_Y;
    for (uint8_t track_first = 0u; track_first < 2u; ++track_first) {
        world_init(0x51a7u);
        open_drift_to(2u, level);
        assert(world_place(4u, level, B_LAMP, 0u) == P_OK);
        if (!track_first) set_west_plant(level);
        for (uint8_t x = WORLD_START_DRILL_X; x >= 2u; --x) {
            assert(world_place(x, level, B_RAIL, 0u) == P_OK);
            assert(world_rail_connected(x, level));
        }
        assert(world_place(3u, level, B_FAST_CART, TECH_FAST_CART) == P_OK);
        if (track_first) set_west_plant(level);

        assert(world_place(2u, level, B_DRILL, 0u) == P_OK);
        assert(world_drill_connected(2u, level));
        assert(world_building(2u, level) == B_DRILL && world_rail_kind(2u, level) == B_RAIL);
        assert(world_building(3u, level) == B_ARC_CAPACITOR && world_rail_kind(3u, level) == B_FAST_CART);
        assert(world_building(4u, level) == B_ARC && world_rail_kind(4u, level) == B_RAIL);
        assert(world_building(5u, level) == B_BOILER && world_rail_kind(5u, level) == B_RAIL);
        assert(world_building(7u, level) == B_DRILL && world_rail_kind(7u, level) == B_RAIL);

        assert(world_place(4u, level, B_FAST_CART, TECH_FAST_CART) == P_OK);
        assert(world_building(4u, level) == B_ARC && world_rail_kind(4u, level) == B_FAST_CART);
        assert(world_has_lamp(4u, level) && world_is_lit(2u, level));
        assert(world_place(7u, level, B_HEAVY_DRILL, TECH_HEAVY_DRILL) == P_OK);
        assert(world_building(7u, level) == B_HEAVY_DRILL && world_rail_connected(7u, level));
        reject(7u, level, B_RAIL, 0u, P_OCCUPIED);
        reject(4u, level, B_FAST_CART, TECH_FAST_CART, P_OCCUPIED);
        reject(5u, level, B_DRILL, 0u, P_OCCUPIED);
        reject(3u, level, B_TURRET, 0u, P_OCCUPIED);
    }
    assert(world_rail_kind(WORLD_W, level) == B_NONE);
    assert(world_rail_kind(3u, WORLD_H) == B_NONE);
    assert(world_rail_kind(SHAFT_X, level) == B_NONE);
    assert(world_rail_kind(WORLD_START_BOILER_X, WORLD_SURFACE_Y) == B_NONE);
}

static void test_excavation(void)
{
    WorldSnapshot before, after;
    uint8_t x, y, level = WORLD_FIRST_LEVEL_Y;

    world_init(1u);
    assert(world_shaft_frontier(SHAFT_X, level));
    assert(world_shaft_frontier(SHAFT_X, level + 1u));
    assert(!world_shaft_frontier(SHAFT_X - 1u, level));
    reject(SHAFT_X - 1u, level, B_SINK, 0u, P_SHAFT);
    reject(SHAFT_X, level - 1u, B_SINK, 0u, P_FRONTIER);
    reject(SHAFT_X, level + 2u, B_SINK, 0u, P_FRONTIER);
    reject(SHAFT_X, level, B_TUNNEL, 0u, P_SHAFT);
    reject(SHAFT_X + 1u, level + 1u, B_TUNNEL, 0u, P_FRONTIER);
    reject(SHAFT_X + 1u, level, B_LAMP, 0u, P_SPACE);
    reject(SHAFT_X, level, B_LAMP, 0u, P_SHAFT);
    reject(WORLD_GALLERY_LEFT - 1u, level, B_TUNNEL, 0u, P_BOUNDS);
    reject(SHAFT_X - 1u, level, B_TUNNEL, 0u, P_OCCUPIED);
    reject(SHAFT_X + 1u, 20u, B_TUNNEL, 0u, P_FRONTIER);

    snapshot(&before);
    assert(world_place(SHAFT_X, level + 1u, B_SINK, 0u) == P_OK);
    snapshot(&after);
    assert(after.shaft == level + WORLD_SINK_STEP);
    for (y = 0u; y < WORLD_H; ++y) {
        bool changed = y >= level && y <= level + WORLD_SINK_STEP + 1u;
        assert((after.revisions[y] != before.revisions[y]) == changed);
        for (x = 0u; x < WORLD_W; ++x) {
            if (x == SHAFT_X && y > level && y <= after.shaft) {
                assert(after.terrain[y][x] == TERRAIN_SHAFT);
            } else {
                assert(after.terrain[y][x] == before.terrain[y][x]);
            }
        }
    }

    assert(world_tunnel_frontier(11u, level));
    assert(!world_tunnel_frontier(12u, level));
    snapshot(&before);
    assert(world_place(11u, level, B_TUNNEL, 0u) == P_OK);
    snapshot(&after);
    assert(!world_tunnel_frontier(11u, level));
    assert(world_tunnel_frontier(12u, level));
    for (y = 0u; y < WORLD_H; ++y) {
        for (x = 0u; x < WORLD_W; ++x) {
            if (x == 11u && (y == level - 1u || y == level)) {
                assert(after.terrain[y][x] == TERRAIN_AIR);
            } else {
                assert(after.terrain[y][x] == before.terrain[y][x]);
            }
        }
    }
    assert(memcmp(before.ore, after.ore, sizeof before.ore) == 0);
    reject(11u, level, B_RAIL, 0u, P_DARK);
    snapshot(&before);
    assert(world_place(11u, level, B_LAMP, 0u) == P_OK);
    snapshot(&after);
    for (y = 0u; y < WORLD_H; ++y) {
        bool changed = y == level || y == level - 1u;
        assert((after.revisions[y] != before.revisions[y]) == changed);
    }
    assert(memcmp(before.terrain, after.terrain, sizeof before.terrain) == 0);
    assert(memcmp(before.buildings, after.buildings, sizeof before.buildings) == 0);
    assert(world_place(11u, level, B_RAIL, 0u) == P_OK);
    assert(world_is_lit(11u, level) && world_has_lamp(11u, level));
    assert(world_building(11u, level) == B_RAIL);
    assert(!world_is_lit(12u, level));
    assert(world_place(12u, level, B_TUNNEL, 0u) == P_OK);
    assert(world_is_lit(12u, level));
    assert(world_place(13u, level, B_TUNNEL, 0u) == P_OK);
    assert(world_is_lit(13u, level));
    assert(world_place(14u, level, B_TUNNEL, 0u) == P_OK);
    reject(14u, level, B_TURRET, 0u, P_DARK);
    assert(world_place(14u, level, B_LAMP, 0u) == P_OK);
    assert(world_place(14u, level, B_TURRET, 0u) == P_OK);
    assert(world_has_lamp(14u, level));
    assert(world_building(14u, level) == B_TURRET);

    sink_to(WORLD_LAST_LEVEL_Y);
    reject(SHAFT_X, WORLD_LAST_LEVEL_Y, B_SINK, 0u, P_BEDROCK);
    reject(SHAFT_X, WORLD_LAST_LEVEL_Y + 1u, B_SINK, 0u, P_BEDROCK);
    assert(world_terrain(SHAFT_X, WORLD_LAST_LEVEL_Y + 1u) == TERRAIN_ROCK);
}

static void test_arbitrary_work_pads(void)
{
    world_init(427u);
    sink_to(24u);
    assert(world_tunnel_frontier(11u, 20u));
    assert(world_tunnel_frontier(11u, 24u));
    assert(!world_rail_connected(SHAFT_X, 20u));

    assert(world_place(11u, 21u, B_TUNNEL, 0u) == P_OK);
    assert(world_gallery_open(21u) && !world_gallery_open(24u));
    assert(world_tunnel_frontier(11u, 24u));
    assert(world_rail_connected(SHAFT_X, 21u));
    assert(world_place(11u, 21u, B_LAMP, 0u) == P_OK);
    assert(world_place(11u, 21u, B_RAIL, 0u) == P_OK);
    assert(world_place(9u, 22u, B_TUNNEL, 0u) == P_OK);
    assert(!world_is_lit(9u, 22u));
    assert(!world_has_lamp(11u, 24u));
    assert(world_building(11u, 24u) == B_NONE);
    assert(world_building(11u, 21u) == B_RAIL);
    assert(world_ore_take(7u, 24u, 1u) == 0u);
}

int main(void)
{
    uint8_t reason;
    test_placement_guards();
    test_arc_footprint();
    test_recovery_and_upgrade();
    test_layered_rail();
    test_excavation();
    test_arbitrary_work_pads();
    for (reason = P_OK; reason <= P_TUNNEL_FLOOR; ++reason) {
        assert(world_reason_text(reason)[0] != '\0');
    }
    assert(strcmp(world_reason_text(255u), "INVALID") == 0);
    puts("placement: frontier, working pads, lamp, routing, recovery and upgrade checks passed");
    return 0;
}
