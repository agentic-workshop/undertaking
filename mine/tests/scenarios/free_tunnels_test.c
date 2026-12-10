#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "scenario_checks.h"
#include "sim_internal.h"

enum {
    WEST = SHAFT_X - 1u,
    EAST = SHAFT_X + 1u,
    UPPER = 17u,
    LOWER = 20u
};

typedef struct {
    Terrain terrain[WORLD_H][WORLD_W];
    BuildingKind buildings[WORLD_H][WORLD_W], rails[WORLD_H][WORLD_W];
    uint8_t ore[WORLD_H][WORLD_W];
    bool lamps[WORLD_H][WORLD_W];
    uint8_t revisions[WORLD_H];
    uint8_t revision;
} Site;

static void survey(Site *site)
{
    uint8_t x, y;
    memset(site, 0, sizeof *site);
    site->revision = world_render_revision();
    for (y = 0; y < WORLD_H; ++y) {
        site->revisions[y] = world_row_revision(y);
        for (x = 0; x < WORLD_W; ++x) {
            site->terrain[y][x] = world_terrain(x, y);
            site->buildings[y][x] = world_building(x, y);
            site->rails[y][x] = world_rail_kind(x, y);
            site->ore[y][x] = world_ore_remaining(x, y);
            site->lamps[y][x] = world_has_lamp(x, y);
        }
    }
}

static void refuse_cut(uint8_t x, uint8_t y, PlacementReason reason)
{
    static Site before, after;
    const SimState *state = sim_state();
    unsigned char shift[sizeof *state];
    memcpy(shift, state, sizeof shift);
    survey(&before);
    assert(sim_build_reason(x, y, B_TUNNEL) == reason);
    assert(sim_build(x, y, B_TUNNEL) == reason);
    assert(memcmp(shift, state, sizeof shift) == 0);
    survey(&after);
    assert(memcmp(&before, &after, sizeof before) == 0);
}

static void buy(uint8_t x, uint8_t y, BuildingKind kind)
{
    const SimState *state = sim_state();
    uint16_t cash = state->cash, spent = state->spent;
    uint8_t cost = sim_build_price(x, y, kind);
    assert(cost && sim_build_reason(x, y, kind) == P_OK);
    assert(state->cash == cash && state->spent == spent);
    assert(sim_build(x, y, kind) == P_OK);
    assert(state->cash == cash - cost && state->spent == spent + cost);
}

static void check_partition(uint8_t x)
{
    assert(world_terrain(x, UPPER - 1u) == TERRAIN_AIR);
    assert(world_is_gallery_pad(x, UPPER));
    Terrain partition = world_terrain(x, UPPER + 1u);
    assert((partition >= TERRAIN_ROCK && partition <= TERRAIN_ORE3) ||
           partition == TERRAIN_ORE_CLEAVABLE || partition == TERRAIN_ORE_FOXFIRE);
    assert(world_terrain(x, LOWER - 1u) == TERRAIN_AIR);
    assert(world_is_gallery_pad(x, LOWER));
}

static void opening_with_cargo(void)
{
    sim_init(0x51a7u);
    /* Fund both layouts in the fixture and leave the pilot operating normally. */
    mine_sim.cash = 1000u;
    while (!sim_state()->carts[0].load && sim_state()->tick < 90u) {
        sim_tick();
    }
    assert(sim_state()->carts[0].load);

    refuse_cut(EAST, WORLD_FIRST_LEVEL_Y - 1u, P_SPACE);
    refuse_cut(WEST - 5u, UPPER, P_FRONTIER);
    refuse_cut(EAST, UPPER, P_FRONTIER);
    while (world_shaft_bottom() < LOWER) buy(SHAFT_X, world_shaft_bottom(), B_SINK);
    assert(world_shaft_bottom() == LOWER);

    buy(WEST, UPPER, B_TUNNEL);
    buy(WEST, UPPER, B_LAMP);
    buy(WEST, UPPER, B_RAIL);
    refuse_cut(WEST, UPPER + 2u, P_TUNNEL_ROOF);
    buy(WEST, LOWER, B_TUNNEL);
    buy(WEST - 1u, UPPER, B_TUNNEL);
    buy(WEST - 1u, LOWER, B_TUNNEL);
    check_partition(WEST);
    check_partition(WEST - 1u);
    assert(world_rail_connected(WEST, UPPER));

    buy(EAST, LOWER, B_TUNNEL);
    buy(EAST, LOWER, B_LAMP);
    buy(EAST, LOWER, B_RAIL);
    refuse_cut(EAST, LOWER - 2u, P_TUNNEL_FLOOR);
    buy(EAST, UPPER, B_TUNNEL);
    buy(EAST + 1u, LOWER, B_TUNNEL);
    buy(EAST + 1u, UPPER, B_TUNNEL);
    check_partition(EAST);
    check_partition(EAST + 1u);
    assert(world_rail_connected(EAST, LOWER));
    assert(sim_state()->carts[0].load);
}

static void close_left_and_right(void)
{
    sim_init(0x51a7u);
    mine_sim.cash = 1000u;
    while (world_shaft_bottom() < LOWER) buy(SHAFT_X, world_shaft_bottom(), B_SINK);
    buy(WEST, UPPER, B_TUNNEL);
    buy(EAST, UPPER + 1u, B_TUNNEL);
    assert(world_is_gallery_pad(WEST, UPPER) && world_is_gallery_pad(EAST, UPPER + 1u));
    assert(!world_is_gallery_pad(EAST, UPPER) && !world_is_gallery_pad(WEST, UPPER + 1u));
    refuse_cut(EAST, UPPER, P_OCCUPIED);
    refuse_cut(WEST, UPPER + 1u, P_TUNNEL_ROOF);
    while (world_shaft_bottom() < WORLD_LAST_LEVEL_Y)
        buy(SHAFT_X, world_shaft_bottom(), B_SINK);
    buy(WEST, WORLD_LAST_LEVEL_Y, B_TUNNEL);
    buy(EAST, WORLD_LAST_LEVEL_Y, B_TUNNEL);
    refuse_cut(WEST, WORLD_LAST_LEVEL_Y + 1u, P_FRONTIER);
}

static void operate_new_depth(void)
{
    const SimState *state = sim_state();
    const uint8_t depth = WORLD_FIRST_LEVEL_Y + 1u;
    const uint8_t drill = EAST + 1u;
    uint16_t pilot_sold, pilot_revenue, first_cut = 0u;

    sim_init(0x51a7u);
    while (state->sold < 48u && state->tick < 600u) sim_tick();
    assert(state->sold == 48u && !world_ore_remaining(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y));
    pilot_sold = state->sold;
    pilot_revenue = state->revenue;
    buy(SHAFT_X, WORLD_FIRST_LEVEL_Y, B_SINK);
    buy(EAST, depth, B_TUNNEL);
    buy(drill, depth, B_TUNNEL);
    buy(EAST, depth, B_LAMP);
    buy(EAST, depth, B_RAIL);
    buy(drill, depth, B_DRILL);
    assert(world_drill_connected(drill, depth) && world_is_lit(drill, depth));
    assert(world_ore_tier(drill, depth) == 1u);
    check_material_and_accounts(state);

    while (state->sold == pilot_sold && state->tick < 900u) {
        sim_tick();
        check_material_and_accounts(state);
        if (!first_cut && state->extracted > pilot_sold) first_cut = state->tick;
    }
    assert(first_cut && first_cut < state->tick);
    assert(state->sold == pilot_sold + SIM_CART_CAPACITY);
    assert(state->revenue == pilot_revenue + 5u * SIM_CART_CAPACITY);
    checkpoint("production at reached depth 9", state);
}

int main(void)
{
    opening_with_cargo();
    close_left_and_right();
    operate_new_depth();
    puts("free tunnels: exact rock partition in both orders, independent sides, and atomic cargo-safe refusals");
    return 0;
}
