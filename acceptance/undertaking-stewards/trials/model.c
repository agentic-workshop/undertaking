#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define HOUSE_LETTERPRESS_MARKS
#include "type.h"
#include "face.h"
#include "hours/fuel.h"
#include "hours/orders.h"
#include "hours/talents.h"
#include "hours/workers.h"

Album album;
static struct { uint8_t line[320], invalid; } v;
#include "letterpress.h"

/* Replace LCD callbacks with stubs. Shifts, orders and mine operations all
 * run through the production C model linked by model.sh. */
void ui_init(void) {}
void page_beep(uint8_t n) { (void)n; }
void page_motion(void) {}
void page_point(void) {}
void page_render(uint8_t n) { (void)n; }
void hal_vsync(void) {}
uint8_t hal_pad(void) { return 0; }

enum { STANDING = 8, SHIFTS = 90 };

static unsigned checksum(const uint8_t *data, size_t size, uint8_t shape_only)
{
    uint32_t value = 2166136261u;
    for (size_t i = 0; i < size; ++i) {
        uint8_t byte = data[i];
        if (shape_only && byte < 128u) byte = 0;
        value = (value ^ byte) * 16777619u;
    }
    return (unsigned)value;
}

static void prepare(uint16_t seed, uint8_t pit, uint8_t hands, uint8_t bid,
                    uint16_t opening_cash)
{
    memset(&house, 0, sizeof house);
    sim_init(seed);
    campaign_start(seed);
    campaign_ready();
    house.condition = WORKING;
    R.looking = 0;
    R.cash = opening_cash;
    assert(hours_leader_order(ACT_RECRUIT, 0) == OKAY);
    if (pit != HOME_PIT) {
        campaign_archive();
        R.site[pit].owned = 1;
        campaign_new_pit(pit);
    }
    R.where = pit;
    assert(campaign_manage(ACT_ASSIGN, HOURS_ASSIGN(pit, 1)) == OKAY);
    for (uint8_t hand = HRS.crew[pit].hands; hand < hands; ++hand)
        assert(hours_crew_order(ACT_CREW, HOURS_CREW_ARG(pit, HOURS_CREW_HIRE)) == OKAY);
    if (bid) assert(hours_bid_order((bid << 2) | pit) == OKAY);
    /* Read the dormant pit from the real archive during shifts. Mine
     * companies are exercised even when the owner is at another location. */
    if (pit != HOME_PIT) {
        campaign_archive();
        campaign_fetch(HOME_PIT);
    }
    R.where = CITY;
}

static void observe(uint16_t seed, uint8_t pit, uint8_t mode, uint8_t hands,
                    uint8_t bid, uint8_t wage, uint16_t opening_cash)
{
    const uint8_t *terrain = pit == R.active ? &world_terrain_cells[0][0] :
                                            &K[pit].terrain[0][0];
    const SimState *sim = pit == R.active ? &mine_sim : &K[pit].sim;
    const uint8_t depth = pit == R.active ? world_shaft_bottom() : K[pit].depth;
    const HoursPlanData *p = &HRS.plan[pit];
    const HoursCrew *crew = &HRS.crew[pit];
    printf("%04x\t%u\t%u\t%u\t%u\t%u\t%u\t%u\t%u\t%u\t%u\t%u\t"
           "%u\t%u\t%u\t%u\t%u\t%u\t%u\t%u\t%u\t%u\t%u\t%u\t"
           "%u\t%u\t%u\t%08x\t%08x\n",
           seed, pit, mode, hands, bid, wage, opening_cash, R.turn, R.cash,
           sim->cash, sim->sold, sim->revenue, sim->wages_paid, sim->debt,
           R.site[pit].fault, p->result, p->work, p->budget, p->spent, p->target_x,
           p->target_y, crew->bunker, crew->hands, crew->assigned[0] |
           ((unsigned)crew->assigned[1] << 8) | ((unsigned)crew->assigned[2] << 16),
           sim->machine_count, sim->lift.hp, depth,
           checksum(terrain, WORLD_W * WORLD_H, 1),
           checksum(terrain, WORLD_W * WORLD_H, 0));
}

static void scenario(uint16_t seed, uint8_t pit, uint8_t mode, uint8_t hands,
                     uint8_t bid, uint8_t wage, uint16_t opening_cash)
{
    prepare(seed, pit, hands, bid, opening_cash);
    if (mode) assert(hours_plan_order(ACT_PLAN, HOURS_PLAN_ARG(pit, mode)) == OKAY);
    const uint8_t roster = HRS.crew[pit].hands;
    const uint8_t budget = HRS.plan[pit].budget;
    observe(seed, pit, mode, hands, bid, wage, opening_cash);
    for (uint8_t i = 0; i < SHIFTS; ++i) {
        const uint8_t previous_spent = HRS.plan[pit].spent;
        const uint16_t previous_turn = R.turn;
        const uint16_t house_before = R.cash;
        assert((wage ? campaign_manage(ACT_WORK, 0) : campaign_next()) == OKAY);
        assert(R.active == HOME_PIT && previous_turn + 1u == R.turn);
        const uint8_t spent = HRS.plan[pit].spent;
        assert(previous_spent <= spent && spent <= budget);
        assert(HRS.crew[pit].hands == roster && HRS.crew[pit].rule == bid);
        if (spent > previous_spent && !wage)
            assert(house_before >= spent - previous_spent + 12u);
        observe(seed, pit, mode, hands, bid, wage, opening_cash);
    }
}

int main(int argc, char **argv)
{
    const uint8_t baseline = argc > 1 && !strcmp(argv[1], "baseline");
    assert(argc == 1 || (argc == 2 && baseline));
    const uint16_t deeds[] = {0x51a7u, 0x1629u, 0xc31du};
    puts("seed\tpit\tmode\thands\tbid\tpaid_job\tstarting_funds\tshift\thouse\tpit_cash\t"
         "sold\trevenue\twages\tdebt\tfault\tresult\twork\tbudget\tspent\tx\ty\t"
         "bunker\tactual_hands\tposts\tmachines\tlift\tdepth\tshape\tterrain");
    for (size_t deed = 0; deed < sizeof deeds / sizeof deeds[0]; ++deed) {
        for (uint8_t pit = 0; pit < PITS; ++pit) {
            for (uint8_t mode = HP_NONE; mode < HP_COUNT; ++mode) {
                for (uint8_t profile = 0; profile < 5; ++profile) {
                    const uint8_t hands[] = {1, 2, 2, 4, 2};
                    const uint8_t bids[] = {4, 0, 4, 4, 4};
                    const uint16_t funds[] = {80, 80, 80, 80, 28};
                    const uint8_t wage = profile == 4;
                    scenario(deeds[deed], pit, mode, hands[profile], bids[profile], wage,
                             funds[profile]);
                    if (!baseline && mode)
                        scenario(deeds[deed], pit, mode | STANDING, hands[profile], bids[profile],
                                 wage, funds[profile]);
                }
            }
        }
    }
    return 0;
}
