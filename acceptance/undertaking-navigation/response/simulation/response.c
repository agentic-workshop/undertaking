#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "campaign.h"
#include "hours/engineering.h"
#include "hours/fuel.h"
#include "hours/response.h"
#include "hours/workers.h"
#include "sim_internal.h"
#include "world_internal.h"

enum { DRILL = 2, TURRET = 3, ENEMY = 0 };
static const uint8_t seed_x = WORLD_START_DRILL_X, seed_y = WORLD_FIRST_LEVEL_Y;
extern uint8_t payroll_timer;

/* This host fixture runs the field, the real crew posting mirror and the
 * patent cache directly. It does not run the surrounding House campaign. */
House house;
Realm realm;

uint8_t campaign_bank(uint8_t bank, uint8_t mirror)
{
    (void)bank;
    (void)mirror;
    return BOOK_BANK;
}
void campaign_tick(void) { assert(!"Fixture must tick the field directly"); }
void house_first_shift(void) { assert(!"Fixture must tick the field directly"); }
void house_collect(uint8_t gross) { (void)gross; }
void house_repaired(void) {}
uint8_t hours_fuel_ignite(void) { return 32; }
uint8_t hours_fuel_is_coal(uint8_t x, uint8_t y) { (void)x; (void)y; return 0; }
uint8_t hours_fuel_unload(uint8_t amount) { (void)amount; return 0; }

static SimMachine *drill(void)
{
    return &mine_sim.machines[DRILL];
}

static SimEnemy *creature(void)
{
    return &mine_sim.enemies[ENEMY];
}

static void posts(uint8_t mask)
{
    HoursCrew *crew = &realm.hours.crew[HOME_PIT];
    crew->hands = 1 + (mask == ((1u << DRILL) | (1u << TURRET)));
    crew->assigned[0] = mask;
    hours_crew_fetch(HOME_PIT);
}

static void start(uint8_t rank)
{
    memset(&realm, 0, sizeof realm);
    realm.hours.science[HX_DISCIPLINE] = rank;
    hours_field_sync();
    sim_init(0x51a7);
    mine_sim.cash = 100;
    assert(drill()->x == seed_x && drill()->y == seed_y);
    assert(hours_response_pose(DRILL) == HOURS_RESPONSE_WORK);
}

static void ticks(uint8_t count)
{
    while (count--) sim_tick_with_services(1, 1, 1);
}

static void contact(uint8_t hp, uint8_t attack_timer)
{
    *creature() = (SimEnemy){
        seed_x + 1u, seed_y, SIM_THREAT_FUNGUS, hp, attack_timer,
        MINE_THREAT_ATTACKING, DRILL
    };
}

static unsigned solo(uint8_t rank)
{
    unsigned next_shot = 3;
    uint8_t hp = 6;
    start(rank);
    drill()->timer = 17;
    payroll_timer = 4;
    contact(hp, 12);
    while (hp) {
        ticks(1);
        assert(drill()->timer == 17 && !mine_sim.extracted);
        if (mine_sim.tick == next_shot) {
            --hp;
            assert(hours_response_pose(DRILL) == HOURS_RESPONSE_FLASH);
            assert(hours_response_hit(ENEMY));
            next_shot += HOURS_CREW_STRIKE_TICKS(rank);
        } else {
            assert(hours_response_pose(DRILL) == HOURS_RESPONSE_READY);
            assert(!hours_response_hit(ENEMY));
        }
        assert(creature()->hp == hp);
        if (hp) assert(creature()->target == DRILL);
        if (mine_sim.tick == 12) assert(drill()->hp == 10 && creature()->timer == 12);
        assert(mine_sim.tick <= 63);
    }

    unsigned kill = mine_sim.tick;
    assert(drill()->hp && creature()->phase == MINE_THREAT_DESTROYED && creature()->timer == 6);
    ticks(1);
    assert(hours_response_pose(DRILL) == HOURS_RESPONSE_RETURN && !hours_response_hit(ENEMY));
    ticks(1);
    assert(hours_response_pose(DRILL) == HOURS_RESPONSE_RETURN && drill()->timer == 17);
    ticks(1);
    assert(hours_response_pose(DRILL) == HOURS_RESPONSE_WORK);
    assert(mine_sim.extracted == 2 && drill()->timer == 0 && mine_sim.wages_paid == HOURS_CREW_RATE);
    ticks(3);
    assert(creature()->phase == MINE_THREAT_IDLE && creature()->kind == SIM_THREAT_NONE);
    printf("Rank %u killed the fungus on tick %u, drill HP %u, resumed cutting on tick %u.\n",
           rank, kill, drill()->hp, kill + 3u);
    return kill;
}

static void ineligible(void)
{
    start(0);
    contact(6, 12);
    posts(0);
    ticks(5);
    assert(creature()->hp == 6 && hours_response_pose(DRILL) == HOURS_RESPONSE_WORK);

    start(0);
    contact(6, 12);
    mine_sim.cash = 0;
    mine_sim.debt = 48;
    payroll_timer = 0;
    ticks(5);
    assert(!mine_sim.labour_service && !mine_sim.wages_paid && creature()->hp == 6);

    start(0);
    contact(6, 12);
    for (unsigned i = 0; i < 5; ++i) sim_tick_with_services(1, 1, 0);
    assert(!mine_sim.labour_service && creature()->hp == 6);

    /* On the exact contested tick, the creature destroys the drill first. */
    start(0);
    drill()->hp = 2;
    contact(6, 3);
    ticks(3);
    assert(!drill()->hp && creature()->hp == 6 && !hours_response_hit(ENEMY));
    assert(hours_response_pose(DRILL) == HOURS_RESPONSE_WORK);

    start(0);
    contact(6, 12);
    ++creature()->y;
    ticks(5);
    assert(creature()->hp == 6 && hours_response_pose(DRILL) == HOURS_RESPONSE_WORK);
    assert(drill()->timer == 5);

    start(0);
    contact(6, 12);
    creature()->x = seed_x + 4u;
    creature()->phase = MINE_THREAT_ADVANCING;
    creature()->timer = 100;
    ticks(5);
    assert(creature()->hp == 6 && hours_response_pose(DRILL) == HOURS_RESPONSE_WORK);

    start(0);
    contact(6, 12);
    creature()->x = seed_x + 2u;
    creature()->phase = MINE_THREAT_ADVANCING;
    creature()->timer = 100;
    world_terrain_cells[seed_y][seed_x + 1u] = 0;
    ticks(5);
    assert(creature()->hp == 6 && hours_response_pose(DRILL) == HOURS_RESPONSE_WORK);
}

static void interruption(void)
{
    start(0);
    contact(6, 12);
    ticks(3);
    assert(creature()->hp == 5);
    posts(0);
    ticks(1);
    assert(hours_response_pose(DRILL) == HOURS_RESPONSE_WORK);
    posts(1u << DRILL);
    ticks(10);
    assert(creature()->hp == 5);
    ticks(1);
    assert(creature()->hp == 4);

    /* The boiler service can be down while the paid hand is still present. */
    start(0);
    contact(6, 12);
    for (unsigned i = 0; i < 3; ++i) sim_tick_with_services(0, 1, 1);
    assert(!mine_sim.steam_service && !drill()->powered && creature()->hp == 5);
    sim_init(0x51a7);
    assert(hours_response_pose(DRILL) == HOURS_RESPONSE_WORK && !hours_response_hit(ENEMY));
}

static unsigned turret_only(void)
{
    start(0);
    assert(sim_build(seed_x + 2u, seed_y, B_TURRET) == P_OK);
    posts(1u << TURRET);
    contact(6, 12);
    while (creature()->hp) {
        ticks(1);
        assert(mine_sim.tick <= 63 && !hours_response_hit(ENEMY));
    }
    printf("Powered turret killed the fungus on tick %u.\n", mine_sim.tick);
    return mine_sim.tick;
}

static void mixed(void)
{
    start(0);
    assert(sim_build(seed_x + 2u, seed_y, B_TURRET) == P_OK);
    posts((1u << DRILL) | (1u << TURRET));
    contact(1, 12);
    ticks(3);
    SimMachine *turret = &mine_sim.machines[TURRET];
    assert(creature()->phase == MINE_THREAT_DESTROYED && creature()->timer == 6);
    assert(hours_response_hit(ENEMY) && hours_response_pose(TURRET) == HOURS_RESPONSE_WORK);
    assert(turret->phase == MINE_DEFENCE_DOWN && !turret->connected && !turret->timer);
    ticks(6);
    assert(creature()->phase == MINE_THREAT_IDLE && creature()->kind == SIM_THREAT_NONE);

    start(0);
    assert(sim_build(seed_x + 2u, seed_y, B_TURRET) == P_OK);
    posts((1u << DRILL) | (1u << TURRET));
    contact(2, 12);
    /* Advance the powered turret's impact to the already due hand strike. */
    turret->phase = MINE_DEFENCE_FIRING;
    turret->connected = 1;
    turret->timer = 3;
    ticks(3);
    assert(creature()->phase == MINE_THREAT_DESTROYED && creature()->timer == 6);
    assert(turret->phase == MINE_DEFENCE_IMPACT);
    assert(!hours_response_hit(ENEMY) && hours_response_pose(DRILL) == HOURS_RESPONSE_RETURN);
}

static void two_hands(void)
{
    start(0);
    SimMachine *second = &mine_sim.machines[TURRET];
    *second = *drill();
    second->x = seed_x + 2u;
    ++mine_sim.machine_count;
    posts((1u << DRILL) | (1u << TURRET));
    contact(1, 12);
    ticks(1);
    assert(hours_response_pose(TURRET) == (HOURS_RESPONSE_READY | HOURS_RESPONSE_LEFT));
    ticks(2);
    assert(creature()->phase == MINE_THREAT_DESTROYED && creature()->timer == 6);
    assert(hours_response_pose(DRILL) == HOURS_RESPONSE_FLASH);
    assert(hours_response_pose(TURRET) == (HOURS_RESPONSE_RETURN | HOURS_RESPONSE_LEFT));

    world_terrain_cells[seed_y + 1u][seed_x] = 0;
    assert(sim_retire_drill(seed_x, seed_y) == P_OK);
    assert(drill()->x == seed_x + 2u && mine_sim.machine_count == TURRET);
    assert(hours_response_pose(DRILL) == (HOURS_RESPONSE_RETURN | HOURS_RESPONSE_LEFT));
    assert(hours_response_pose(TURRET) == HOURS_RESPONSE_WORK);
}

int main(void)
{
    unsigned untrained = solo(0), previous = untrained;
    for (uint8_t rank = 1; rank <= HOURS_LEVELS; ++rank) {
        unsigned kill = solo(rank);
        assert(kill < previous);
        previous = kill;
    }
    ineligible();
    interruption();
    assert(turret_only() < untrained);
    mixed();
    two_hands();
    puts("Posted-hand response checks passed.");
}
