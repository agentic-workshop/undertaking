#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "album.h"
#include "hours/fuel.h"
#include "hours/workers.h"

Album album;
extern uint8_t wages_owed;

static unsigned spent(void)
{
    return HRS.spare[6] + 256u*HRS.spare[7];
}

static void setup(void)
{
    memset(&house,0,sizeof house);
    sim_init(0x51a7);
    campaign_start(0x51a7);
    house.condition=WORKING;
    campaign_ready();
    campaign_open();
    R.cash=100;
    mine_sim.cash=28;
    R.site[HOME_PIT].timer=100;
    HRS.crew[HOME_PIT].bunker=2;
    hours_fuel_fetch(HOME_PIT);
    assert(hours_fuel_price()==2u);
}

static void bid(uint8_t pit,uint8_t ceiling)
{
    assert(campaign_act(ACT_PLEDGE,HH_BID(pit,ceiling))==OKAY);
}

static void lifecycle(void)
{
    setup();
    Realm before=R;
    SimState mine=mine_sim;
    assert(hours_bid_review(HH_BID(HOME_PIT,2))==OKAY);
    assert(!memcmp(&R,&before,sizeof R) && !memcmp(&mine_sim,&mine,sizeof mine));
    assert(hours_bid_review(HH_BID(PITS,2))==BAD_SITE);
    assert(hours_bid_review(HH_BID(RED_PIT,2))==BAD_SITE);
    assert(hours_bid_review(HH_BID(HOME_PIT,5))==BAD_SITE);

    bid(HOME_PIT,1);
    assert(HRS.quarter==1 && !R.turn && R.cash==100);
    hours_buy_coal();
    assert(!spent() && HRS.crew[HOME_PIT].bunker==2);
    assert(hours_bid_review(HH_BID(HOME_PIT,1))==ALREADY);
    bid(HOME_PIT,2);
    assert(HRS.quarter==2 && !R.turn && R.cash==100);
    assert(hours_bid_review(HH_BID(HOME_PIT,0))==OKAY);
    bid(HOME_PIT,0);
    assert(HRS.quarter==2 && !R.turn && R.cash==100);
    hours_buy_coal();
    assert(!spent() && HRS.crew[HOME_PIT].bunker==2);
    bid(HOME_PIT,2);
    assert(HRS.quarter==3 && !R.turn && R.cash==100);
    bid(HOME_PIT,4); /* Signature closes the shift, so the new bid is active first. */
    assert(!HRS.quarter && R.turn==1 && HRS.crew[HOME_PIT].rule==4);
    assert(HRS.spare[HOME_PIT]==1 && HRS.spare[HOME_PIT+3u]==2 && spent()==8);
    assert(HRS.crew[HOME_PIT].wages==2 && HRS.crew[HOME_PIT].bunker==4);
    assert(R.act_value==4 && !R.act_cost);
    printf("Signature boundary: cap $4 on fourth quarter. Shift 1 bought four at $2,"
           " burned two, paid $2 wages, and kept the signature receipt.\n");
}

enum Barrier {
    OPEN, ABOVE_TRIGGER, PRICE, HOUSE_CASH, PIT_CASH, PIT_DEBT, UNSTAFFED, EMPTY_FACE,
    BROKEN_DRILL, NO_ROUTE, BROKEN_BOILER, BROKEN_LIFT, BROKEN_CRANE, FILED_FAULT,
    IN_COMMAND, IN_RITE, NO_ORDER, BARRIERS
};

static void eligibility(uint8_t remote)
{
    static const char *const names[BARRIERS]={
        "eligible", "3 sacks", "price over cap", "$11 left after debit",
        "payroll short", "operating debt", "vacant rig", "empty seam", "failed rig",
        "unconnected rig", "failed boiler", "failed lift", "failed crane", "reported fault",
        "owner in command", "summit route", "no instruction"
    };
    uint8_t pit=remote ? RED_PIT : HOME_PIT;
    for (uint8_t mode=0;mode<BARRIERS;++mode) {
        setup();
        if (remote) {
            R.site[RED_PIT].owned=1;
            campaign_archive();
            PIT(RED_PIT)=PIT(HOME_PIT);
            HRS.crew[RED_PIT]=HRS.crew[HOME_PIT];
        }
        SimState *sim=remote ? &PIT(pit).sim : &mine_sim;
        uint8_t (*terrain)[WORLD_W]=remote ? PIT(pit).terrain : world_terrain_cells;
        uint8_t *face=&terrain[WORLD_FIRST_LEVEL_Y+1u][WORLD_START_DRILL_X];
        HoursCrew *crew=&HRS.crew[pit];
        crew->bunker=mode==ABOVE_TRIGGER ? 3u : 0u;
        R.cash=20;
        sim->cash=mode==PIT_CASH ? 1u : 2u;
        if (mode!=NO_ORDER) bid(pit,mode==PRICE ? 1u : 2u);
        switch (mode) {
        case HOUSE_CASH: --R.cash; break;
        case PIT_DEBT: sim->debt=1; break;
        case UNSTAFFED: crew->assigned[0]=0; break;
        case EMPTY_FACE: *face=0; break;
        case BROKEN_DRILL: sim->machines[2].hp=0; break;
        case NO_ROUTE: sim->machines[2].connected=0; break;
        case BROKEN_BOILER: sim->machines[0].hp=0; break;
        case BROKEN_LIFT: sim->lift.hp=0; break;
        case BROKEN_CRANE: sim->machines[1].hp=0; break;
        case FILED_FAULT: R.site[pit].fault=RAID; break;
        case IN_COMMAND: R.looking=1; break;
        case IN_RITE: R.route=1; break;
        default: break;
        }
        R.act_cost=7;
        R.act_good=5;
        R.act_value=3;
        uint16_t cash=R.cash, pit_cash=sim->cash, expenses=R.expenses, wages=sim->wages_paid;
        uint8_t bunker=crew->bunker, heat=sim->machines[0].timer;
        hours_buy_coal();
        uint8_t bought=mode==OPEN;
        assert(HRS.spare[pit]==bought && HRS.spare[pit+3u]==2u*bought);
        assert(R.cash+8u*bought==cash && R.expenses==expenses+8u*bought && spent()==8u*bought);
        assert(crew->bunker==bunker+4u*bought && !crew->usage);
        assert(sim->cash==pit_cash && sim->wages_paid==wages && sim->machines[0].timer==heat);
        assert(R.act_cost==7 && R.act_good==5 && R.act_value==3 && R.active==HOME_PIT);
        if (remote) assert(HRS.crew[HOME_PIT].bunker==2u && hours_fuel_stock()==2u);
        else if (bought) assert(hours_fuel_stock()==crew->bunker);
        printf("%s, %s, %s\n",remote ? "archived" : "selected",names[mode],bought ? "filled" : "skipped");
    }
}

static void shared_reserve(void)
{
    setup();
    R.site[RED_PIT].owned=1;
    campaign_archive();
    PIT(RED_PIT)=PIT(HOME_PIT);
    HRS.crew[RED_PIT]=HRS.crew[HOME_PIT];
    bid(HOME_PIT,2);
    bid(RED_PIT,2);
    R.cash=20;
    hours_buy_coal();
    assert(R.cash==12 && HRS.spare[HOME_PIT]==1 && !HRS.spare[RED_PIT] && spent()==8);
    assert(HRS.crew[HOME_PIT].bunker==6 && HRS.crew[RED_PIT].bunker==2);
    puts("Shared House cash: first of two eligible four-sack bids left exactly $12. Second skipped.");
}

static void restoration(void)
{
    setup();
    R.site[HOME_PIT].fault=STRIKE;
    R.cash=27;
    mine_sim.debt=wages_owed=4;
    mine_sim.cash=0;
    assert(campaign_act(ACT_RELIEVE,HOME_PIT)==SHORT_CASH);
    assert(R.cash==27 && !mine_sim.cash && mine_sim.debt==4 && wages_owed==4);
    assert(!HRS.quarter && !R.expenses && R.site[HOME_PIT].fault==STRIKE);
    R.cash=28;
    assert(campaign_act(ACT_RELIEVE,HOME_PIT)==OKAY);
    assert(!R.cash && R.expenses==28 && HRS.quarter==1 && R.act_cost==28);
    assert(mine_sim.cash==24 && !mine_sim.debt && !wages_owed && mine_sim.wages_paid==4);
    assert(!R.site[HOME_PIT].fault && !mine_sim.sold && !mine_sim.revenue);
    puts("Combined restoration: $27 refused atomically. Exact $28 paid $4 of wages and placed $24 in till.");
}

int main(void)
{
    lifecycle();
    eligibility(0);
    eligibility(1);
    shared_reserve();
    restoration();
    return 0;
}
