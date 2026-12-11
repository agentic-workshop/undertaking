#include "art_assets.h"
#include "fake_gbdk.h"
#include "game.h"
#include "minerals.h"
#include "render.h"
#include "sim_internal.h"
#include "ui.h"

#include <assert.h>
#include <stdio.h>
#include <string.h>

enum { CLEAVABLE_SEED = 3, FOXFIRE_SEED = 58, VIOLET_SEED = 2, FIXTURE_CASH = 4000 };

static void expect_deposit(uint8_t x, uint8_t y, Terrain kind, uint8_t tier, uint8_t stock)
{
    assert(world_ore_kind(x, y) == kind);
    assert(world_terrain(x, y + 1u) == kind);
    assert(world_ore_tier(x, y) == tier);
    assert(world_ore_remaining(x, y) == stock);
}

static void fixtures(void)
{
    world_init(CLEAVABLE_SEED);
    expect_deposit(14u, 24u, TERRAIN_ORE_CLEAVABLE, 2u, 61u);
    expect_deposit(13u, 29u, TERRAIN_ORE_CLEAVABLE, 2u, 23u);
    expect_deposit(12u, 54u, TERRAIN_ORE_FOXFIRE, 3u, 34u);
    assert(world_ore_take(13u, 29u, 1u) == 0u);
    assert(world_ore_take(0u, 0u, 1u) == 0u);
    assert(world_ore_kind(WORLD_W, WORLD_H) == TERRAIN_ROCK);
    assert(world_ore_kind(12u, WORLD_FIRST_LEVEL_Y - 1u) == TERRAIN_ROCK);
    assert(world_ore_kind(12u, WORLD_LAST_LEVEL_Y + 1u) == TERRAIN_ROCK);
    assert(world_ore_kind(SHAFT_X, WORLD_LAST_LEVEL_Y) == TERRAIN_ROCK);
    assert(world_place(SHAFT_X, WORLD_FIRST_LEVEL_Y, B_SINK, 0u) == P_OK);
    assert(world_place(11u, 9u, B_TUNNEL, 0u) == P_OK);
    assert(world_place(12u, 9u, B_TUNNEL, 0u) == P_OK);
    assert(!world_ore_remaining(12u, 8u)); /* The upper seam was in the opening. */
    assert(world_ore_tier(12u, 9u) == 1u);
    world_init(29u);
    expect_deposit(14u, 52u, TERRAIN_ORE_FOXFIRE, 3u, 102u);
    world_init(55u);
    expect_deposit(14u, 20u, TERRAIN_ORE_CLEAVABLE, 2u, 46u);
    world_init(VIOLET_SEED);
    assert(world_ore_kind(12u, 56u) == TERRAIN_ORE3);
    world_init(FOXFIRE_SEED);
    expect_deposit(12u, 56u, TERRAIN_ORE_FOXFIRE, 3u, 113u);
    world_init(CLEAVABLE_SEED);
    expect_deposit(12u, 54u, TERRAIN_ORE_FOXFIRE, 3u, 34u);
    assert(!world_ore_remaining(18u, 53u)); /* Reset clears a prior seed's pockets. */
}

static void exhaustive_distribution(void)
{
    uint32_t seed, total_foxfire = 0, total_cleavable = 0, foxfire_seeds = 0;
    unsigned max_gross = 0, max_deposits = 0, max_foxfire_stock = 0;
    unsigned max_foxfire = 0, max_cleavable = 0;
    uint32_t max_seed = 0;
    for (seed = 0; seed <= UINT16_MAX; ++seed) {
        unsigned gross = 0, deposits = 0, foxfire = 0, cleavable = 0;
        uint8_t y, x;
        world_init((uint16_t)seed);
        for (y = WORLD_FIRST_LEVEL_Y; y <= WORLD_LAST_LEVEL_Y; ++y) {
            bool west = false, east = false;
            for (x = WORLD_GALLERY_LEFT; x <= WORLD_GALLERY_RIGHT; ++x) {
                uint8_t stock = world_ore_remaining(x, y);
                Terrain kind;
                if (!stock) continue;
                ++deposits;
                assert(stock <= 127u);
                assert(x < SHAFT_X - 1u || x > SHAFT_X + 1u);
                west |= x < SHAFT_X;
                east |= x > SHAFT_X;
                kind = world_ore_kind(x, y);
                if (kind == TERRAIN_ORE_FOXFIRE) {
                    assert(y >= 52u && x > SHAFT_X);
                    ++foxfire;
                    if (stock > max_foxfire_stock) max_foxfire_stock = stock;
                }
                if (kind == TERRAIN_ORE_CLEAVABLE) {
                    assert(y >= 20u && y <= 40u && x > SHAFT_X);
                    ++cleavable;
                }
                gross += stock * sim_ore_price(world_ore_tier(x, y));
            }
            assert(west && east);
            if (y <= WORLD_FIRST_LEVEL_Y + 2u) {
                uint8_t reserve = world_ore_remaining(WORLD_BACKUP_DRILL_X, y);
                assert(reserve >= 32u && reserve <= 47u);
                assert(world_ore_kind(WORLD_BACKUP_DRILL_X, y) == TERRAIN_ORE1);
            }
        }
        assert(cleavable >= 1u && cleavable <= 5u && foxfire <= 2u);
        assert(gross + SIM_START_CASH < UINT16_MAX);
        total_foxfire += foxfire;
        total_cleavable += cleavable;
        foxfire_seeds += foxfire != 0u;
        if (foxfire > max_foxfire) max_foxfire = foxfire;
        if (cleavable > max_cleavable) max_cleavable = cleavable;
        if (deposits > max_deposits) max_deposits = deposits;
        if (gross > max_gross) {
            max_gross = gross;
            max_seed = seed;
        }
    }
    assert(total_cleavable == 98304u && total_foxfire == 51216u && foxfire_seeds == 47105u);
    assert(max_cleavable == 5u && max_foxfire == 2u && max_deposits == 149u);
    assert(max_foxfire_stock == 127u && max_gross == 41238u && max_seed == 46124u);
    printf("mineral sweep: 65536 seeds, %lu copper and %lu foxfire deposits, gross max $%u at seed %lu\n",
           (unsigned long)total_cleavable, (unsigned long)total_foxfire, max_gross,
           (unsigned long)max_seed);
}

static void order(uint8_t x, uint8_t y, BuildingKind kind)
{
    uint16_t cash = sim_state()->cash;
    uint8_t quote = sim_build_price(x, y, kind);
    assert(quote && sim_build_reason(x, y, kind) == P_OK);
    assert(sim_build(x, y, kind) == P_OK);
    assert(sim_state()->cash == cash - quote);
}

static const SimMachine *commission(uint16_t seed, uint8_t x, uint8_t y)
{
    uint8_t column;
    uint16_t cash;
    sim_init(seed);
    mine_sim.cash = FIXTURE_CASH;
    while (world_shaft_bottom() < y) order(SHAFT_X, world_shaft_bottom(), B_SINK);
    order(1u, WORLD_SURFACE_Y, B_BOILER);
    for (column = SHAFT_X + 1u; column <= x; ++column) order(column, y, B_TUNNEL);
    for (column = SHAFT_X + 1u; column <= x; column += WORLD_LAMP_RADIUS) order(column, y, B_LAMP);
    for (column = SHAFT_X + 1u; column < x; ++column) order(column, y, B_RAIL);

    cash = sim_state()->cash;
    assert(sim_build(x, y, B_DRILL) == P_TIER);
    assert(sim_build(x, y, B_HEAVY_DRILL) == P_LOCKED);
    assert(sim_state()->cash == cash);
    assert(sim_research(SIM_EXTRACTION) == P_OK);
    assert(sim_state()->cash == cash - sim_research_cost(SIM_EXTRACTION));
    order(x, y, B_HEAVY_DRILL);
    return sim_machine_at(x, y);
}

static void first_cut(uint16_t seed, uint8_t x, uint8_t y, uint8_t rate, uint8_t yield)
{
    const SimMachine *drill = commission(seed, x, y);
    uint8_t original = world_ore_remaining(x, y);
    unsigned elapsed;
    assert(drill && drill->tier == world_ore_tier(x, y));
    for (elapsed = 1u; elapsed < rate; ++elapsed) {
        sim_tick_with_utilities(1u, 0u);
        assert(drill->phase == MINE_DRILL_RUNNING && drill->timer == elapsed);
        assert(world_ore_remaining(x, y) == original && !drill->ore);
    }
    sim_tick_with_utilities(0u, 0u);
    assert(drill->phase == MINE_DRILL_NO_POWER && drill->timer == rate - 1u);
    assert(world_ore_remaining(x, y) == original && !drill->ore);
    sim_tick_with_utilities(1u, 0u);
    assert(drill->timer == 0u && drill->ore == yield);
    assert(world_ore_remaining(x, y) == original - yield);
    printf("first cut: seed=%u pad=(%u,%u) powered_ticks=%u ore=%u\n", seed, x, y, rate, yield);
}

static void sell_seam(uint8_t x, uint8_t y, uint8_t tier)
{
    const SimMachine *drill = commission(CLEAVABLE_SEED, x, y);
    const SimState *state = sim_state();
    uint8_t initial = world_ore_remaining(x, y);
    unsigned elapsed, grade_sold = 0;
    bool cart = false, lift = false, crane = false, truck = false, partial = false;
    bool exhausted = false, buffer_cap = false;
    uint8_t floor_revision = world_row_revision(y + 1u);

    for (elapsed = 0; elapsed < 3200u && grade_sold < initial; ++elapsed) {
        unsigned sold = state->sold, revenue = state->revenue;
        unsigned ore_buffered, slot;
        uint8_t stock = world_ore_remaining(x, y), load = drill->ore;
        uint8_t timer = drill->timer, departing_tier = state->truck_tier;
        if (drill->hp < drill->max_hp) assert(sim_repair(x, y) == P_OK);
        if (state->lift.hp < state->lift.max_hp) assert(sim_repair(SHAFT_X, WORLD_SURFACE_Y) == P_OK);
        sim_tick();
        ore_buffered = state->lift.load + state->crane_load + state->truck_load;
        for (slot = 0; slot < state->machine_count; ++slot) ore_buffered += state->machines[slot].ore;
        for (slot = 0; slot < SIM_CART_COUNT; ++slot) {
            const SimCart *shipment = &state->carts[slot];
            ore_buffered += shipment->load;
            if (shipment->load && shipment->tier == tier) {
                assert(shipment->y == y && shipment->load <= SIM_CART_CAPACITY);
                cart = true;
                if (shipment->load < SIM_CART_CAPACITY && !world_ore_remaining(x, y)) partial = true;
            }
        }
        assert(state->extracted == state->sold + ore_buffered);
        assert(FIXTURE_CASH + state->revenue ==
               (unsigned)state->cash + state->fuel_paid + state->wages_paid + state->spent);
        lift |= state->lift.load && state->lift.tier == tier;
        crane |= state->crane_load && state->crane_tier == tier;
        truck |= state->truck_load && state->truck_tier == tier;
        if (state->sold != sold) {
            unsigned units = state->sold - sold;
            assert(state->truck_away == MINE_TRUCK_AWAY && !state->truck_load);
            assert(state->revenue - revenue == units * sim_ore_price(departing_tier));
            if (departing_tier == tier) grade_sold += units;
        }
        if (tier == 2u && stock >= 4u && load > 4u && load < 8u && timer == 13u &&
            world_ore_remaining(x, y) < stock) {
            assert(stock - world_ore_remaining(x, y) == 8u - load);
            buffer_cap = true;
        }
        if (stock && !world_ore_remaining(x, y)) exhausted = true;
    }
    assert(cart && lift && crane && truck && partial && exhausted);
    if (tier == 2u) assert(buffer_cap);
    assert(grade_sold == initial && drill->tier == tier && drill->ore == 0u);
    expect_deposit(x, y, TERRAIN_ROCK, 0u, 0u);
    assert(world_row_revision(y + 1u) == (uint8_t)(floor_revision + 1u));
    printf("depleted sale: depth=%u grade=%u units=%u gross=$%u ticks=%u\n",
           y, tier, grade_sold, grade_sold * sim_ore_price(tier), elapsed);
}

static void tap(uint8_t input)
{
    fake_gbdk.pad = input;
    game_frame();
    fake_gbdk.pad = 0;
    game_frame();
}

static void survey_and_pause(void)
{
    enum { X = 15u, Y = 57u, BANK_1 = 8u };
    const SimState *state;
    SimState paused;
    uint8_t marker, bank, stock;
    unsigned frame;

    fake_gbdk_reset();
    game_boot();
    tap(UI_A); /* Default 51A7 puts Foxfire directly below (15,56). */
    state = sim_state();
    while (ui.x < X) ui_input(UI_RIGHT);
    while (ui.y < Y) ui_input(UI_DOWN);
    render_frame();
    marker = fake_gbdk.bg_tiles[Y & 31u][X];
    bank = fake_gbdk.bg_attributes[Y & 31u][X] & BANK_1;
    stock = world_ore_remaining(X, Y - 1u);
    assert(stock == 115u && marker == MINE_FOXFIRE_BG_TILE && bank);
    assert(!memcmp(fake_gbdk.bg_data_bank_1[marker], &mine_bg_tiles[ART_ORE_FOXFIRE * 16u], 16u));
    while (state->tick < 1u) game_frame();
    assert(!memcmp(fake_gbdk.bg_data_bank_1[marker], &mine_bg_tiles[ART_ORE_FOXFIRE_GLINT * 16u], 16u));
    tap(UI_A);
    tap(UI_A);
    assert(ui_paused() && ui.interaction == MINE_INTERACTION_INSPECT);
    assert(ui_menu_rows() == 6u);
    assert(!strcmp(ui_menu_line(1), "X 15  DRILL ROW 56"));
    assert(!strcmp(ui_menu_line(2), "FOXFIRE"));
    assert(!strcmp(ui_menu_line(3), "GRADE 3 115 LEFT $12/ORE"));
    assert(!strcmp(ui_menu_line(4), "+8 STOCK / +2 TICKS"));
    paused = *state;
    for (frame = 0; frame < MINE_FRAMES_PER_TICK * 9u; ++frame) game_frame();
    assert(!memcmp(&paused, state, sizeof paused));
    assert(world_ore_remaining(X, Y - 1u) == stock);
    assert(!memcmp(fake_gbdk.bg_data_bank_1[marker], &mine_bg_tiles[ART_ORE_FOXFIRE_GLINT * 16u], 16u));
    tap(UI_B);
    while (ui_paused()) tap(UI_B);
    for (frame = 0; frame < MINE_FRAMES_PER_TICK; ++frame) game_frame();
    assert(state->tick == 2u);
    assert(!memcmp(fake_gbdk.bg_data_bank_1[marker], &mine_bg_tiles[ART_ORE_FOXFIRE * 16u], 16u));
}

int main(int argc, char **argv)
{
    if (argc == 2 && !strcmp(argv[1], "--sweep")) {
        exhaustive_distribution();
        return 0;
    }
    fixtures();
    first_cut(VIOLET_SEED, 12u, 56u, 14u, 3u);
    first_cut(FOXFIRE_SEED, 12u, 56u, 16u, 3u);
    first_cut(CLEAVABLE_SEED, 13u, 29u, 14u, 4u);
    sell_seam(13u, 29u, 2u);
    sell_seam(12u, 54u, 3u);
    survey_and_pause();
    puts("minerals: deterministic identities, cutting, custody, depletion and pause passed");
    return 0;
}
