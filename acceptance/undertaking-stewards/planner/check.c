#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define HOUSE_LETTERPRESS_MARKS
#include "type.h"
#include "face.h"
#include "hours/fuel.h"
#include "hours/geology.h"
#include "hours/leaders.h"
#include "hours/orders.h"
#include "hours/talents.h"
#include "hours/workers.h"

Album album;
static struct { uint8_t line[320], invalid; } v;
#include "letterpress.h"

/* The fixture changes model inputs at specific boundaries. Every order,
 * action, clock advance, placement and account update is production code. */
static void opening(uint8_t hands)
{
    memset(&house, 0, sizeof house);
    sim_init(0x51a7u);
    campaign_start(0x51a7u);
    campaign_ready();
    house.condition = WORKING;
    R.cash = 400;
    R.looking = 0;
    R.site[HOME_PIT].rank = 3;
    R.site[HOME_PIT].timer = 255;
    assert(hours_leader_order(ACT_RECRUIT, 0) == OKAY);
    assert(campaign_manage(ACT_ASSIGN, HOURS_ASSIGN(HOME_PIT, 1)) == OKAY);
    for (uint8_t n = HRS.crew[HOME_PIT].hands; n < hands; ++n)
        assert(hours_crew_order(ACT_CREW, HOURS_CREW_ARG(HOME_PIT, HOURS_CREW_HIRE)) == OKAY);
    assert(HRS.crew[HOME_PIT].hands == hands);
    R.cash = 400;
    R.expenses = 0;
}

static HoursPlanData *file_standing(uint8_t mode)
{
    assert(hours_plan_order(ACT_PLAN, HOURS_PLAN_ARG(HOME_PIT, mode | HP_STANDING)) == OKAY);
    assert(HRS.plan[HOME_PIT].result == HPO_SIGNED);
    return &HRS.plan[HOME_PIT];
}

static HoursPlanQuote quote(const HoursPlanData *order)
{
    HoursPlanQuote q;
    hours_plan_quote(HOME_PIT, order->mode, order->budget - order->spent, &q);
    return q;
}

static void ceiling(void)
{
    opening(2);
    HoursPlanData *p = file_standing(HP_YIELD);
    mine_sim.machines[0].hp = 0;
    R.site[HOME_PIT].fault = RAID;
    HoursPlanQuote q = quote(p);
    const uint8_t cost = q.cost;
    assert(q.result == HPO_PROGRESS && q.work == HOURS_PLAN_REPAIR && cost == 10);
    const uint16_t borrowed = R.borrowed;
    const uint16_t pit_cash = mine_sim.cash, pit_spent = mine_sim.spent;
    const uint8_t bunker = HRS.crew[HOME_PIT].bunker;

    /* Model the last purchasing decision after all earlier charges. */
    p->spent = p->budget - cost + 1;
    R.cash = 55;
    hours_plans();
    assert(p->result == HPO_BUDGET && hours_plan_pending(HOME_PIT));
    assert(R.cash == 55 && !mine_sim.machines[0].hp && !R.expenses);
    --p->spent;
    R.cash = HOURS_PLAN_HOUSE_FLOOR + cost - 1;
    hours_plans();
    assert(p->result == HPO_CASH && hours_plan_pending(HOME_PIT));
    assert(R.cash == 21 && !mine_sim.machines[0].hp && !R.expenses);

    ++R.cash;
    hours_plans();
    assert(R.cash == HOURS_PLAN_HOUSE_FLOOR && R.expenses == cost && R.borrowed == borrowed);
    assert(mine_sim.cash == pit_cash && mine_sim.spent == pit_spent);
    assert(mine_sim.machines[0].hp == mine_sim.machines[0].max_hp);
    assert(mine_sim.lift.hp == mine_sim.lift.max_hp && !R.site[HOME_PIT].fault);
    assert(p->spent == p->budget && p->result == HPO_EXHAUSTED && !hours_plan_pending(HOME_PIT));
    assert(HRS.crew[HOME_PIT].bunker == bunker && !HRS.crew[HOME_PIT].rule);
    mine_sim.lift.hp = 0;
    R.cash = 200;
    hours_plans();
    assert(R.cash == 200 && R.expenses == cost && !mine_sim.lift.hp);
    puts("PASS ceiling: stopped $1 short of repair price, held $12, repaired at exact cap, then stopped");
}

static void payroll(void)
{
    opening(2);
    const uint8_t bill = hours_crew_pay(HOME_PIT);
    const uint16_t prior_wages = mine_sim.wages_paid;
    assert(campaign_next() == OKAY);
    assert(mine_sim.wages_paid - prior_wages == bill);
    const uint16_t control_house = R.cash, control_pit = mine_sim.cash;
    const uint16_t sold = mine_sim.sold, expense = R.expenses;

    opening(2);
    HoursPlanData *p = file_standing(HP_YIELD);
    const HoursPlanQuote q = quote(p);
    assert(q.result == HPO_PROGRESS && q.work == B_TUNNEL);
    assert(campaign_next() == OKAY);
    assert(p->spent == q.cost && R.expenses == expense + q.cost && R.cash == control_house - q.cost);
    assert(mine_sim.wages_paid - prior_wages == bill && mine_sim.cash == control_pit && mine_sim.sold == sold);
    assert(HRS.crew[HOME_PIT].hands == 2 && !HRS.crew[HOME_PIT].rule);

    opening(2);
    p = file_standing(HP_YIELD);
    mine_sim.cash = bill - 1;
    assert(quote(p).result == HPO_RESERVE);
    assert(campaign_next() == OKAY);
    assert(!p->spent && p->result == HPO_RESERVE);
    assert(mine_sim.debt == 1 && R.site[HOME_PIT].fault == STRIKE);
    assert(R.cash == 400 && !R.expenses && !R.borrowed);
    puts("PASS payroll: equal mine wages in matched shift, separate House debit, arrears despite House funds");
}

static void east_plant(uint8_t kind)
{
    const uint16_t cash = mine_sim.cash;
    mine_sim.cash = 200;
    assert(sim_build(11, 8, B_TUNNEL) == P_OK);
    assert(sim_build(11, 8, B_LAMP) == P_OK);
    assert(sim_build(11, 8, B_RAIL) == P_OK);
    assert(sim_build(12, 8, B_TUNNEL) == P_OK);
    if (kind == B_TURRET) {
        /* Columns 11 and 12 are reserved for shallow recovery. */
        assert(sim_build(12, 8, B_RAIL) == P_OK);
        assert(sim_build(13, 8, B_TUNNEL) == P_OK);
        assert(sim_build(13, 8, kind) == P_OK);
    } else assert(sim_build(12, 8, kind) == P_OK);
    mine_sim.cash = cash;
}

static void offers(void)
{
    opening(1);
    HoursPlanData *p = file_standing(HP_YIELD);
    SimState before = mine_sim;
    hours_plans();
    assert(p->result == HPO_RUNNING && !p->spent);
    assert(HRS.crew[HOME_PIT].hands == 1 && hours_staffed(HOME_PIT, 2));
    assert(!memcmp(&before, &mine_sim, sizeof before));
    assert(hours_crew_order(ACT_CREW, HOURS_CREW_ARG(HOME_PIT, HOURS_CREW_RELIEVE + 2)) == OKAY);
    assert(quote(p).work == HOURS_PLAN_POST && !hours_staffed(HOME_PIT, 2));

    opening(2);
    east_plant(B_DRILL);
    assert(!hours_staffed(HOME_PIT, 3));
    p = file_standing(HP_YIELD);
    HoursPlanQuote q = quote(p);
    assert(q.result == HPO_PROGRESS && q.work == HOURS_PLAN_POST && !q.cost && q.x == 12 && q.y == 8);
    R.cash = HOURS_PLAN_HOUSE_FLOOR;
    hours_plans();
    assert(p->result == HPO_STAFFED && p->work == HOURS_PLAN_POST && !p->spent);
    assert(HRS.crew[HOME_PIT].hands == 2 && hours_staffed(HOME_PIT, 2) && hours_staffed(HOME_PIT, 3));
    assert(R.cash == HOURS_PLAN_HOUSE_FLOOR && !R.expenses && mine_sim.machine_count == 4);
    hours_plans();
    assert(p->result == HPO_RUNNING && !p->spent);

    opening(2);
    east_plant(B_TURRET);
    const SimMachine *occupied = sim_machine_at(13, 8);
    assert(occupied && occupied->kind == B_TURRET && world_ore_remaining(13, 8));
    assert(world_place_reason(13, 8, B_DRILL, mine_sim.tech) == P_OCCUPIED);
    SimMachine guard = *occupied;
    for (uint8_t y = WORLD_FIRST_LEVEL_Y; y <= WORLD_LAST_LEVEL_Y; ++y)
        for (uint8_t x = WORLD_GALLERY_LEFT; x <= WORLD_GALLERY_RIGHT; ++x)
            if ((y != 8 || (x != 7 && x != 13)) && world_ore_remaining(x, y))
                world_terrain_cells[y + 1u][x] = 0;
    p = file_standing(HP_YIELD);
    q = quote(p);
    assert(q.result != HPO_PROGRESS);
    hours_plans();
    assert(!memcmp(occupied, &guard, sizeof guard));
    assert(!p->spent && !R.expenses && HRS.crew[HOME_PIT].hands == 2);
    puts("PASS staffing: no spare means continue working, free post reuses roster, occupied site is preserved");
}

static void cold_coal(void)
{
    opening(2);
    HoursPlanData *p = file_standing(HP_FUEL);
    for (uint8_t step = 0; step < 12 && p->result != HPO_STAFFED; ++step) hours_plans();
    assert(p->result == HPO_STAFFED && p->work == B_DRILL);
    const uint8_t x = p->target_x, y = p->target_y, spent = p->spent;
    assert(hours_coal(mine_sim.seed, x, y) && hours_staffed(HOME_PIT, 3));
    const uint8_t ore = world_ore_remaining(x, y);
    assert(ore > 4);
    HRS.crew[HOME_PIT].bunker = 0;
    mine_sim.machines[0].timer = 0;
    hours_fuel_fetch(HOME_PIT);
    campaign_archive();
    R.site[RED_PIT].owned = 1;
    campaign_new_pit(RED_PIT);
    R.where = RED_PIT;
    assert(R.active == RED_PIT);
    const SimState active = mine_sim;
    R.cash = HOURS_PLAN_HOUSE_FLOOR;
    const uint16_t expense = R.expenses, debt = R.borrowed;
    const uint8_t orders = HRS.spare[HOME_PIT];
    hours_plans();
    assert(p->work == HOURS_PLAN_HEW && p->spent == spent);
    assert(HRS.crew[HOME_PIT].bunker == 4 && K[HOME_PIT].terrain[y + 1u][x] == ore - 4);
    assert(!HRS.crew[HOME_PIT].rule && HRS.spare[HOME_PIT] == orders);
    assert(HRS.crew[HOME_PIT].hands == 2 && R.cash == HOURS_PLAN_HOUSE_FLOOR);
    assert(R.expenses == expense && R.borrowed == debt);
    assert(R.active == RED_PIT && !memcmp(&active, &mine_sim, sizeof active));
    puts("PASS dormant hand-hewing: moved four coal to bunker at $12 without a purchase or borrowing");
}

static void authority(void)
{
    opening(2);
    HoursPlanData *p = file_standing(HP_YIELD);
    R.looking = 1;
    hours_plans();
    assert(!p->spent && p->result == HPO_SIGNED);
    R.looking = 0;
    hours_plans();
    assert(p->spent > 0);
    const uint8_t spent = p->spent;
    const SimState before = mine_sim;
    const uint16_t cash = R.cash;
    assert(hours_plan_order(ACT_PLAN, HOURS_PLAN_ARG(HOME_PIT, HP_NONE)) == OKAY);
    hours_plans();
    assert(p->result == HPO_REVOKED && !hours_plan_pending(HOME_PIT));
    assert(p->spent == spent && R.cash == cash && !memcmp(&before, &mine_sim, sizeof before));

    p = file_standing(HP_YIELD);
    assert(hours_leader_order(ACT_RECRUIT, 14) == OKAY);
    assert(campaign_manage(ACT_ASSIGN, HOURS_ASSIGN(HOME_PIT, 2)) == OKAY);
    const uint16_t reassigned = R.cash;
    hours_plans();
    assert(p->result == HPO_OFFICER && !p->spent && R.cash == reassigned);
    assert(campaign_manage(ACT_ASSIGN, HOURS_ASSIGN(HOME_PIT, 1)) == OKAY);
    hours_plans();
    assert(p->result == HPO_OFFICER && !p->spent && R.cash == reassigned);
    puts("PASS authority: live command pauses, withdrawal preserves work, replacing and returning steward does not revive order");
}

static void save_tags(void)
{
    opening(2);
    HoursPlanData *p = file_standing(HP_YIELD);
    assert(hours_sane());
    HoursPlanData good = *p;
    p->mode = HP_STANDING;
    assert(!hours_sane());
    p->mode = HP_STANDING | HP_COUNT;
    assert(!hours_sane());
    *p = good;
    p->spent = p->budget + 1;
    assert(!hours_sane());
    *p = good;
    p->work = HOURS_PLAN_POST + 1;
    assert(!hours_sane());
    *p = good;
    p->result = HPO_EXHAUSTED + 1;
    assert(!hours_sane());
    p->result = HPO_EXHAUSTED;
    assert(!hours_sane());
    p->spent = p->budget;
    assert(hours_sane());
    *p = good;
    p->mode = HP_YIELD;
    p->result = HPO_RUNNING;
    assert(!hours_sane());
    p->result = HPO_SIGNED;
    assert(hours_sane());
    *p = good;
    p->target_x = WORLD_W;
    assert(!hours_sane());
    *p = good;
    p->target_y = WORLD_H;
    assert(!hours_sane());
    *p = good;
    p->officer = HOURS_ARCHIVED_NAME;
    assert(!hours_sane());
    *p = good;
    HRS.crew[HOME_PIT].rule = HH_BID_MAX + 1;
    assert(!hours_sane());
    HRS.crew[HOME_PIT].rule = 0;
    assert(hours_sane());
    assert(hours_plan_order(ACT_PLAN, HOURS_PLAN_ARG(HOME_PIT, HP_STANDING)) == BAD_SITE);
    puts("PASS journal validator: rejects malformed modes, overspend, work/result tags, early exhaustion and historical live names");
}

int main(void)
{
    setvbuf(stdout, NULL, _IOLBF, 0);
    ceiling();
    payroll();
    offers();
    cold_coal();
    authority();
    save_tags();
    return 0;
}
