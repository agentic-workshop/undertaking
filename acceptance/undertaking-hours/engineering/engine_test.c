#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "campaign.h"
#include "hours/engineering.h"
#include "hours/fuel.h"
#include "hours/hours.h"

Realm realm;
Claim claims[PITS];
extern uint8_t trial_slow_field;

/* Host fixtures for books and travel. Field machinery, resources, staff,
 * research and the opening sequence come from the cartridge sources. */
static uint8_t mapped_bank;

uint8_t campaign_bank(uint8_t bank, uint8_t mirror)
{
    assert(!mirror);
    uint8_t old = mapped_bank;
    mapped_bank = bank;
    return old;
}

uint8_t campaign_enough(uint16_t cost) { return R.cash >= cost; }
void campaign_pay(uint16_t cost) { R.cash -= cost; }
void campaign_record(uint8_t kind, uint8_t ref, uint8_t value)
{
    (void)kind;
    (void)ref;
    (void)value;
}

uint8_t campaign_sale(uint8_t amount) { return amount != 0; }
void campaign_tick(void) { }
void campaign_ready(void) { }

static void setup(uint16_t seed)
{
    memset(&R, 0, sizeof R);
    memset(claims, 0, sizeof claims);
    memset(&house, 0, sizeof house);
    mapped_bank = BOOK_BANK;
    sim_init(seed);
    trial_slow_field = 0;
    house.condition = WORKING;
    R.ready = 1;
    R.cash = 1000;
    R.site[HOME_PIT].owned = 1;
    mine_sim.cash = 1000;
    hours_field_sync();
    hours_fuel_init(HOME_PIT);
    hours_fuel_fetch(HOME_PIT);
}

static void patent(uint8_t tech, uint8_t rank)
{
    R.hours.science[tech] = rank;
    hours_apply_tech();
    assert(hours_field_level(tech) == rank);
}

static void projection(void)
{
    setup(0x51a7);
    R.site[RED_PIT].owned = 1;
    assert(hours_research(HX_HAULAGE) == OKAY);
    assert(hours_field_level(HX_HAULAGE) == 1);
    assert(mine_sim.tech == TECH_FAST_CART);
    assert(claims[RED_PIT].sim.tech == TECH_FAST_CART);
    assert(mapped_bank == BOOK_BANK);

    for (uint8_t tech = HX_HAULAGE; tech <= HX_VENTILATION; ++tech)
        R.hours.science[tech] = 1u + tech % 5u;
    R.hours.science[HX_LOGISTICS] = 5;
    mapped_bank = FIELD_BANK;
    hours_field_sync();
    assert(mapped_bank == FIELD_BANK);
    for (uint8_t tech = HX_HAULAGE; tech <= HX_VENTILATION; ++tech)
        assert(hours_field_level(tech) == 1u + tech % 5u);
    assert(hours_field_level(HX_LOGISTICS) == 0);
    assert(hours_field_level(255) == 0);
}

static void opening(uint8_t rank)
{
    setup(0x51a7);
    for (uint8_t tech = HX_HAULAGE; tech <= HX_VENTILATION; ++tech) patent(tech, rank);
    mine_sim.cash = SIM_START_CASH;
    house.condition = ON_THE_ROAD;
    house.away = 1;
    for (unsigned step = 0; step < H_FIRST_BREAK; ++step) house_first_shift();
    assert(house.condition == CABLE_SNAPPED && house.incident == 32);
    assert(mine_sim.cash == 42 && mine_sim.extracted == 2 && !mine_sim.sold);
    assert(mine_sim.lift.hp == 0 && house.drum == 52 && hours_fuel_stock() == HH_OPENING_COAL);
}

static SimCart *haulage_fixture(uint8_t distance, uint8_t fast_edges, uint8_t rank)
{
    uint8_t drill_x = SHAFT_X + distance + 1u;
    uint8_t row = WORLD_FIRST_LEVEL_Y;
    uint16_t seed = 0x51a7;
    do setup(seed++); while (!world_ore_remaining(drill_x, row));

    for (uint8_t x = SHAFT_X + 1u; x <= drill_x; ++x)
        assert(sim_build(x, row, B_TUNNEL) == P_OK);
    for (uint8_t x = SHAFT_X + 2u; x <= drill_x; x += 3u)
        assert(sim_build(x, row, B_LAMP) == P_OK);
    for (uint8_t x = SHAFT_X + 1u; x < drill_x; ++x)
        assert(sim_build(x, row, B_RAIL) == P_OK);
    assert(sim_build(drill_x, row, B_DRILL) == P_OK);

    patent(HX_HAULAGE, 1);
    for (uint8_t x = SHAFT_X + 1u; x <= SHAFT_X + fast_edges; ++x)
        assert(sim_build(x, row, B_FAST_CART) == P_OK);
    patent(HX_HAULAGE, rank);

    SimMachine *drill = &mine_sim.machines[mine_sim.machine_count - 1u];
    assert(drill->connected && drill->x == drill_x && drill->kind == B_DRILL);
    /* Preload one real batch. Dispatch, loading and delivery run unchanged. */
    drill->ore = world_ore_take(drill_x, row, SIM_CART_CAPACITY);
    assert(drill->ore == SIM_CART_CAPACITY);
    return &mine_sim.carts[0];
}

static unsigned wait_for_cart(SimCart *cart, uint8_t phase)
{
    unsigned elapsed = 0;
    while (cart->phase != phase && elapsed < 60u) {
        sim_freight_tick();
        ++elapsed;
    }
    assert(cart->phase == phase);
    return elapsed;
}

static unsigned timed_cart(uint8_t distance, uint8_t fast_edges, uint8_t rank,
                           unsigned *total)
{
    SimCart *cart = haulage_fixture(distance, fast_edges, rank);
    assert(wait_for_cart(cart, SIM_OUTBOUND) == 1);
    unsigned empty = wait_for_cart(cart, SIM_LOADING);
    assert(cart->x == SHAFT_X + distance && cart->load == 0);
    assert(wait_for_cart(cart, SIM_RETURNING) == 3);
    assert(cart->load == SIM_CART_CAPACITY);
    unsigned loaded = wait_for_cart(cart, SIM_UNLOADING);
    assert(cart->x == SHAFT_X && cart->load == SIM_CART_CAPACITY);

    mine_sim.powered = SIM_POWER_LIFT;
    assert(wait_for_cart(cart, SIM_IDLE));
    assert(mine_sim.lift.load == SIM_CART_CAPACITY && !cart->load);
    *total = empty + loaded;
    return loaded;
}

static void brakes_and_legacy_timer(void)
{
    SimCart *cart = haulage_fixture(6, 6, 5);
    sim_freight_tick();
    assert(cart->phase == SIM_OUTBOUND);
    sim_freight_tick();
    assert(cart->x == SHAFT_X);
    hours_freight_pause(cart, 12);
    hours_freight_pause(cart, 8);
    for (unsigned tick = 0; tick < 12; ++tick) sim_freight_tick();
    assert(cart->x == SHAFT_X);
    sim_freight_tick();
    assert(cart->x == SHAFT_X);
    sim_freight_tick();
    assert(cart->x == SHAFT_X + 1u);

    /* The old journal has an ordinary one-byte countdown in the same field. */
    cart->timer = 3;
    sim_freight_tick();
    sim_freight_tick();
    assert(cart->x == SHAFT_X + 1u);
    sim_freight_tick();
    assert(cart->x == SHAFT_X + 2u);
    sim_freight_tick();
    sim_freight_tick();
    assert(cart->x == SHAFT_X + 3u);
}

static void patent_in_transit(void)
{
    SimCart *cart = haulage_fixture(6, 0, 0);
    assert(wait_for_cart(cart, SIM_OUTBOUND) == 1);
    sim_freight_tick();
    assert(cart->x == SHAFT_X);
    patent(HX_HAULAGE, 5);
    sim_freight_tick();
    assert(cart->x == SHAFT_X);
    sim_freight_tick();
    assert(cart->x == SHAFT_X + 1u);
}

static unsigned timed_lift(uint8_t fitted)
{
    SimCart *cart = haulage_fixture(6, 0, 0);
    if (fitted) {
        patent(HX_ARMOUR, 1);
        assert(sim_build(SHAFT_X, WORLD_SURFACE_Y, B_ARMOURED_LIFT) == P_OK);
    }
    assert(wait_for_cart(cart, SIM_UNLOADING));
    mine_sim.powered = SIM_POWER_LIFT;
    unsigned elapsed = wait_for_cart(cart, SIM_IDLE);
    assert(mine_sim.lift.load == SIM_CART_CAPACITY);
    return elapsed;
}

static unsigned first_cut(uint8_t rank, uint8_t slow_clock)
{
    setup(0x51a7);
    patent(HX_EXTRACTION, rank);
    patent(HX_BOILERS, rank);
    trial_slow_field = slow_clock;
    for (unsigned tick = 1; tick <= 30; ++tick) {
        sim_tick_with_services(1, 1, 1);
        if (tick == 1) assert(mine_sim.machines[0].timer == 31u + 8u * rank);
        if (mine_sim.extracted) {
            assert(mine_sim.extracted == 2);
            return tick;
        }
    }
    assert(!"powered drill never cut");
    return 0;
}

static unsigned strike_lift(uint8_t rank, uint8_t fitted)
{
    setup(0x51a7);
    if (fitted) {
        patent(HX_ARMOUR, 1);
        assert(sim_build(SHAFT_X, WORLD_SURFACE_Y, B_ARMOURED_LIFT) == P_OK);
    }
    patent(HX_ARMOUR, rank);
    const uint8_t initial_hp = mine_sim.lift.hp;
    SimEnemy *enemy = &mine_sim.enemies[0];
    *enemy = (SimEnemy){SHAFT_X - 1u, WORLD_SURFACE_Y, SIM_THREAT_OOZE, 12, 0,
                       MINE_THREAT_ADVANCING, UINT8_MAX};
    sim_threat_tick();
    assert(enemy->phase == MINE_THREAT_ATTACKING);
    unsigned elapsed = 0;
    while (mine_sim.lift.hp == initial_hp && elapsed < 32u) {
        sim_threat_tick();
        ++elapsed;
    }
    assert(initial_hp - mine_sim.lift.hp == (fitted ? 3 : 4));
    unsigned next = 0;
    while (mine_sim.lift.hp == initial_hp - (fitted ? 3 : 4) && next < 32u) {
        sim_threat_tick();
        ++next;
    }
    assert(initial_hp - mine_sim.lift.hp == (fitted ? 6 : 8));
    assert(next == elapsed);
    return elapsed;
}

static uint8_t land_shot(uint8_t rank)
{
    setup(0x51a7);
    patent(HX_GUNNERY, rank);
    assert(sim_build(SHAFT_X - 1u, WORLD_FIRST_LEVEL_Y, B_TURRET) == P_OK);
    uint8_t index = mine_sim.machine_count - 1u;
    R.hours.crew[HOME_PIT].assigned[0] = 1u << index;
    R.hours.crew[HOME_PIT].hands = 1;
    hours_crew_fetch(HOME_PIT);
    SimEnemy *enemy = &mine_sim.enemies[0];
    *enemy = (SimEnemy){SHAFT_X, WORLD_FIRST_LEVEL_Y, SIM_THREAT_GIANT_OOZE, 19, 12,
                       MINE_THREAT_ENTERING, UINT8_MAX};
    for (unsigned tick = 1; tick <= 4; ++tick) sim_tick_with_services(1, 1, 1);
    assert(mine_sim.machines[index].phase == MINE_DEFENCE_IMPACT);
    return 19u - enemy->hp;
}

int main(void)
{
    static const uint8_t ordinary_expected[] = {24,22,20,18,17,16};
    static const uint8_t fast_expected[] = {12,11,10,9,9,8};
    projection();
    opening(0);
    opening(5);
    brakes_and_legacy_timer();
    patent_in_transit();
    assert(timed_lift(0) == 13);
    assert(timed_lift(1) == 9);
    puts("rank ordinary6-loaded fast6-loaded ordinary6-travel fast6-travel fast7-loaded mixed6-loaded drill trial-drill ooze-interval fitted-interval turret-damage");
    for (uint8_t rank = 0; rank <= HOURS_LEVELS; ++rank) {
        unsigned ordinary_total, fast_total, other_total;
        unsigned ordinary = timed_cart(6, 0, rank, &ordinary_total);
        unsigned fast = timed_cart(6, 6, rank, &fast_total);
        unsigned longer = timed_cart(7, 7, rank, &other_total);
        unsigned mixed = timed_cart(6, 3, rank, &other_total);
        unsigned quick_cut = first_cut(rank, 0), slow_cut = first_cut(rank, 1);
        unsigned lift = strike_lift(rank, 0), fitted = strike_lift(rank, 1);
        unsigned hit = land_shot(rank);
        assert(ordinary_total == (480u + 10u + rank - 1u) / (10u + rank));
        assert(fast_total == (480u + 20u + 2u * rank - 1u) / (20u + 2u * rank));
        assert(ordinary == ordinary_expected[rank] && fast == fast_expected[rank]);
        assert(fast < mixed && mixed < ordinary);
        assert(longer == 14u - rank);
        assert(quick_cut == 18u - rank && slow_cut == 27u - rank);
        assert(lift == 16u + 2u * rank && fitted == lift);
        assert(hit == 2u + rank);
        printf("%u %u %u %u %u %u %u %u %u %u %u %u\n", rank, ordinary, fast, ordinary_total,
               fast_total, longer, mixed, quick_cut, slow_cut, lift, fitted, hit);
    }
    puts("opening T32, live patent update, bank restoration, legacy timer and brake checks passed");
    puts("fitted lift picked up a loaded cart in 9 ticks vs 13 with an ordinary lift");
    return 0;
}
