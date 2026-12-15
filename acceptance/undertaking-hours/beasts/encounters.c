#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "campaign.h"
#include "hours/beasts.h"
#include "hours/engineering.h"
#include "hours/fuel.h"
#include "hours/workers.h"

/* Exercise the production field, freight, geology and pit archive with
 * independent service inputs. There is no campaign desk or LCD here. */
House house;
uint8_t hours_field_pay;
extern uint8_t wave_countdown;
static uint8_t patents[HX_TOTAL];
static uint8_t staffed_machine;

void house_collect(uint8_t gross) { (void)gross; }
void hours_crew_bootstrap(void) { hours_field_pay = HOURS_CREW_RATE; }
void hours_crew_archive(uint8_t pit) { (void)pit; }
void hours_crew_fetch(uint8_t pit) { (void)pit; }
uint8_t hours_worker(uint8_t index) { return staffed_machine == index + 1u; }
uint8_t hours_field_level(uint8_t tech) { return patents[tech]; }
uint8_t hours_drill_ticks(uint8_t rate) { return rate; }
uint8_t hours_tech_flags(void) { return 0u; }
void hours_fuel_archive(uint8_t pit) { (void)pit; }
void hours_fuel_fetch(uint8_t pit) { (void)pit; }
uint8_t hours_fuel_ignite(void) { return 32u; }
uint8_t hours_fuel_is_coal(uint8_t x, uint8_t y) { (void)x; (void)y; return 0; }
uint8_t hours_fuel_unload(uint8_t amount) { return amount; }
void hours_field_sync(void) { }

static void reset(void)
{
    memset(patents, 0, sizeof patents);
    staffed_machine = 0u;
    house.condition = WORKING;
    sim_init(0x51a7u);
    for (uint8_t i = 0; i < 45u; ++i) sim_threat_tick();
}

static SimEnemy *enemy_at(uint8_t slot, uint8_t kind, uint8_t x, uint8_t y,
                          uint8_t phase, uint8_t timer)
{
    SimEnemy *enemy = &mine_sim.enemies[slot];
    *enemy = (SimEnemy){.x = x, .y = y, .kind = kind, .hp = 12u,
                        .timer = timer, .phase = phase, .target = 2u};
    return enemy;
}

static void start_windup(SimEnemy *giant)
{
    sim_threat_tick();
    assert(hours_beast_windup(giant) == BEAST_LEFT);
    assert(giant->timer == BEAST_WINDUP_TICKS);
    assert(hours_beast_facing(giant) == BEAST_LEFT);
}

static void finish_windup(SimEnemy *giant)
{
    while (giant->timer > 1u) {
        sim_threat_tick();
        assert(hours_beast_windup(giant) == BEAST_LEFT);
    }
    sim_threat_tick();
    assert(hours_beast_windup(giant) == 0u);
}

static void fungus_encounter(void)
{
    const uint8_t row = WORLD_FIRST_LEVEL_Y;
    reset();
    SimEnemy *giant = enemy_at(0u, SIM_THREAT_GIANT_FUNGUS, 10u, row, MINE_THREAT_ADVANCING, 1u);
    SimEnemy *vine = enemy_at(1u, SIM_THREAT_VINE, 9u, row, MINE_THREAT_ENTERING, 9u);
    start_windup(giant);
    assert(vine->x == 9u);
    /* A separate pit resumes this exact telegraph and target cell. */
    campaign_archive();
    SimEnemy saved = *giant;
    memset(giant, 0, sizeof *giant);
    campaign_fetch(HOME_PIT);
    assert(memcmp(giant, &saved, sizeof saved) == 0);
    finish_windup(giant);
    assert(giant->x == 10u && vine->x == 8u && vine->y == row && vine->hp == 12u && vine->timer >= 7u);
    printf("fungus: wind-up restored at (%u,%u), vine (9,%u) to (%u,%u), %u delay\n",
           giant->x, giant->y, row, vine->x, vine->y, vine->timer);

    /* The drill fills (7,8), so the same shove from (9,8) fails. */
    reset();
    giant = enemy_at(0u, SIM_THREAT_GIANT_FUNGUS, 9u, row, MINE_THREAT_ADVANCING, 1u);
    vine = enemy_at(1u, SIM_THREAT_VINE, 8u, row, MINE_THREAT_ENTERING, 10u);
    start_windup(giant);
    finish_windup(giant);
    assert(giant->x == 9u && vine->x == 8u && vine->timer == 1u && vine->hp == 12u);
    printf("fungus blocked by drill: vine stays (%u,%u), %u HP\n", vine->x, vine->y, vine->hp);
}

static void ooze_encounter(void)
{
    const uint8_t row = WORLD_FIRST_LEVEL_Y;
    reset();
    world_set_pad_flags(6u, row, 0u);
    world_install_equipment(6u, row, B_DRILL);
    world_set_pad_flags(7u, row, WORLD_PAD_RAIL);
    mine_sim.machines[2].x = 6u;
    mine_sim.machines[2].connected = 1u;
    mine_sim.machines[1].powered = 1u;
    mine_sim.powered = SIM_POWER_LIFT | SIM_POWER_CRANE;

    SimEnemy *giant = enemy_at(0u, SIM_THREAT_GIANT_OOZE, 10u, row, MINE_THREAT_ADVANCING, 1u);
    SimCart *cart = &mine_sim.carts[0];
    *cart = (SimCart){.x = 9u, .y = row, .load = 5u, .tier = 2u,
                      .phase = MINE_FREIGHT_RETURNING, .timer = 0x85u, .target = 2u};
    start_windup(giant);
    assert(cart->x == 9u);
    finish_windup(giant);
    assert(giant->x == 10u && cart->x == 7u && cart->y == row && cart->target == 2u);
    assert(cart->phase == MINE_FREIGHT_RETURNING && cart->load == 5u && cart->tier == 2u);
    assert(!mine_sim.sold && !mine_sim.revenue && mine_sim.cash == SIM_START_CASH);
    printf("ooze: cart (9,%u) to (%u,%u), %u grade-%u units retained\n",
           row, cart->x, cart->y, cart->load, cart->tier);

    for (uint8_t i = 0; i < 8u; ++i) {
        sim_freight_tick();
        assert(cart->x == 7u && cart->load == 5u);
    }
    uint8_t ticks = 8u;
    while (!mine_sim.sold && ticks < 90u) {
        sim_freight_tick();
        ++ticks;
    }
    assert(mine_sim.sold == 5u && mine_sim.revenue == 40u && mine_sim.cash == SIM_START_CASH + 40u);
    assert(!cart->load && cart->phase == MINE_FREIGHT_IDLE);
    printf("freight resumes: %u ticks to sell %u units for %u\n", ticks, mine_sim.sold, mine_sim.revenue);
}

static void blocked_landings(void)
{
    const uint8_t row = WORLD_FIRST_LEVEL_Y;
    reset();
    SimEnemy *giant = enemy_at(0u, SIM_THREAT_GIANT_OOZE, 10u, row, MINE_THREAT_ADVANCING, 1u);
    SimEnemy *vine = enemy_at(1u, SIM_THREAT_VINE, 9u, row, MINE_THREAT_ENTERING, 12u);
    SimEnemy *fungus = enemy_at(2u, SIM_THREAT_FUNGUS, 8u, row, MINE_THREAT_ENTERING, 12u);
    start_windup(giant);
    finish_windup(giant);
    assert(vine->x == 9u && fungus->x == 8u);

    /* One cell above the deepest shaft cell, the lift and shaft bottom
     * independently deny a downward displacement. */
    reset();
    giant = enemy_at(0u, SIM_THREAT_GIANT_OOZE, SHAFT_X, row - 2u, MINE_THREAT_ADVANCING, 1u);
    vine = enemy_at(1u, SIM_THREAT_VINE, SHAFT_X, row - 1u, MINE_THREAT_ENTERING, 12u);
    mine_sim.lift.y = row;
    hours_beast_push(giant, BEAST_DOWN);
    assert(vine->y == row - 1u);
    mine_sim.lift.y = WORLD_SURFACE_Y;
    hours_beast_push(giant, BEAST_DOWN);
    assert(vine->y == row);
    ++giant->y;
    hours_beast_push(giant, BEAST_DOWN);
    assert(vine->y == row);

    /* A supported pad can end at a wall even while a target lies beyond. */
    reset();
    world_set_pad_flags(11u, row, 0u);
    giant = enemy_at(0u, SIM_THREAT_GIANT_FUNGUS, 10u, row, MINE_THREAT_ADVANCING, 1u);
    vine = enemy_at(1u, SIM_THREAT_VINE, 11u, row, MINE_THREAT_ENTERING, 12u);
    assert(!world_is_gallery_pad(12u, row));
    hours_beast_push(giant, BEAST_RIGHT);
    assert(vine->x == 11u);

    /* A cart with an active lift reservation is outside the push protocol. */
    SimCart *cart = &mine_sim.carts[0];
    *cart = (SimCart){.x = 10u, .y = row, .load = 4u, .tier = 1u,
                      .phase = MINE_FREIGHT_UNLOADING, .target = 2u};
    giant->x = 11u;
    hours_beast_push(giant, BEAST_LEFT);
    assert(cart->x == 10u && cart->load == 4u && cart->phase == MINE_FREIGHT_UNLOADING);
    puts("blocked landings: occupied cell, lift, shaft limit, rock wall and unloading cart");
}

static void gunnery_encounter(uint8_t staffed)
{
    const uint8_t row = WORLD_FIRST_LEVEL_Y;
    reset();
    SimEnemy *giant = enemy_at(0u, SIM_THREAT_GIANT_FUNGUS, 10u, row, MINE_THREAT_ADVANCING, 1u);
    SimEnemy *vine = enemy_at(1u, SIM_THREAT_VINE, 9u, row, MINE_THREAT_ENTERING, 30u);
    SimMachine *tower = &mine_sim.machines[3];
    *tower = (SimMachine){.x = 11u, .y = row, .kind = B_TURRET, .hp = 14u,
                          .timer = 1u, .powered = 1u,
                          .phase = MINE_DEFENCE_FIRING, .connected = 1u};
    ++mine_sim.machine_count;
    if (staffed) staffed_machine = 4u;
    patents[HX_GUNNERY] = 3u;
    start_windup(giant);
    sim_defence_tick(tower);
    if (staffed) {
        assert(tower->phase == MINE_DEFENCE_IMPACT && giant->hp == 7u);
        assert(hours_beast_windup(giant) == 0u && giant->phase == MINE_THREAT_ADVANCING);
    } else {
        assert(tower->phase == MINE_DEFENCE_DOWN && giant->hp == 12u);
        finish_windup(giant);
        assert(vine->x == 8u);
    }
    printf("tower staffed=%u: giant HP=%u, vine at (%u,%u)\n", staffed, giant->hp, vine->x, vine->y);
}

static void specialist_encounters(void)
{
    const uint8_t row = WORLD_FIRST_LEVEL_Y;
    reset();
    SimEnemy *mite = enemy_at(0u, SIM_THREAT_BELL_MITE, 8u, row, MINE_THREAT_ADVANCING, 1u);
    SimCart *cart = &mine_sim.carts[0];
    *cart = (SimCart){.x = 9u, .y = row, .load = 2u, .tier = 1u,
                      .phase = MINE_FREIGHT_RETURNING, .timer = 0x86u, .target = 2u};
    for (uint8_t i = 0; i < 6u; ++i) sim_threat_tick();
    assert(mite->phase == MINE_THREAT_RETREATING && cart->load == 2u);
    for (uint8_t i = 0; i < 12u; ++i) {
        sim_freight_tick();
        assert(cart->x == 9u && cart->load == 2u);
    }
    for (uint8_t i = 0; i < 4u; ++i) sim_freight_tick();
    assert(cart->x == SHAFT_X && cart->phase == MINE_FREIGHT_UNLOADING && cart->load == 2u);

    reset();
    SimEnemy *flint = enemy_at(0u, SIM_THREAT_FLINTBACK, 10u, row, MINE_THREAT_ENTERING, 1u);
    mine_sim.machines[3] = (SimMachine){.x = 9u, .y = row, .kind = B_TURRET, .hp = 14u};
    ++mine_sim.machine_count;
    patents[HX_ARMOUR] = 2u;
    sim_threat_tick();
    assert(flint->target == 3u);
    sim_threat_tick();
    assert(flint->phase == MINE_THREAT_ATTACKING && flint->timer == 15u);
    for (uint8_t i = 0; i < 14u; ++i) sim_threat_tick();
    assert(mine_sim.machines[3].hp == 14u);
    sim_threat_tick();
    assert(mine_sim.machines[3].hp == 11u);
    puts("mite: 12-tick cart delay; flintback: turret targeted, armour grants four extra ticks");
}

static void wave_roster(void)
{
    uint8_t kinds = 0u;
    reset();
    mine_sim.tick = 450u;
    for (uint8_t wave = 0u; wave < 10u; ++wave) {
        memset(mine_sim.enemies, 0, sizeof mine_sim.enemies);
        wave_countdown = 1u;
        sim_threat_tick();
        assert(mine_sim.wave == wave + 1u);
        uint8_t kind = mine_sim.enemies[0].kind;
        assert(kind >= SIM_THREAT_FUNGUS && kind <= SIM_THREAT_GIANT_OOZE);
        if (wave < 3u) assert(kind <= SIM_THREAT_OOZE);
        kinds |= 1u << kind;
    }
    assert(kinds == 0xfeu);
    wave_countdown = 1u;
    sim_threat_tick();
    assert(mine_sim.wave == 10u);
    assert(mine_sim.enemies[1].phase == MINE_THREAT_IDLE);
    mine_sim.enemies[0].y = WORLD_FIRST_LEVEL_Y - 1u;
    sim_threat_tick();
    assert(mine_sim.wave == 11u);
    mine_sim.enemies[1].y = WORLD_FIRST_LEVEL_Y - 2u;
    wave_countdown = 1u;
    sim_threat_tick();
    assert(mine_sim.wave == 12u);
    mine_sim.enemies[2].y = WORLD_FIRST_LEVEL_Y - 3u;
    wave_countdown = 1u;
    sim_threat_tick();
    assert(mine_sim.wave == 12u && SIM_ENEMY_CAPACITY == 3);
    puts("wave roster: all seven species, occupied entrance waits, three-slot cap");
}

static void uninterrupted_shifts(void)
{
    for (uint16_t seed = 0u; seed < 64u; ++seed) {
        uint8_t seen = 0u;
        reset();
        sim_init(seed);
        staffed_machine = 3u;
        mine_sim.cash = 500u;
        for (uint16_t tick = 0u; tick < 3000u; ++tick) {
            sim_tick_with_services(1u, 1u, 1u);
            for (uint8_t i = 0u; i < SIM_ENEMY_CAPACITY; ++i) {
                const SimEnemy *enemy = &mine_sim.enemies[i];
                if (!enemy->hp) continue;
                assert(enemy->x < WORLD_W && enemy->y >= WORLD_SURFACE_Y && enemy->y <= world_shaft_bottom());
                assert(enemy->y == WORLD_SURFACE_Y || enemy->x == SHAFT_X || world_is_gallery_pad(enemy->x, enemy->y));
                assert(enemy->kind >= SIM_THREAT_FUNGUS && enemy->kind <= SIM_THREAT_GIANT_OOZE);
                for (uint8_t j = i + 1u; j < SIM_ENEMY_CAPACITY; ++j) {
                    const SimEnemy *other = &mine_sim.enemies[j];
                    assert(!other->hp || enemy->x != other->x || enemy->y != other->y);
                }
                seen |= 1u << enemy->kind;
            }
        }
        assert(seen == 0xfeu && mine_sim.sold == 48u);
    }
    puts("64 uninterrupted 3,000-tick shifts: each saw all seven kinds, sold 48 units and kept live threats in separate cells");
}

int main(void)
{
    assert(sizeof(SimEnemy) == 7u);
    fungus_encounter();
    ooze_encounter();
    blocked_landings();
    gunnery_encounter(0u);
    gunnery_encounter(1u);
    specialist_encounters();
    wave_roster();
    uninterrupted_shifts();
    puts("PASS House of Hours combat and freight fixtures");
    return 0;
}
