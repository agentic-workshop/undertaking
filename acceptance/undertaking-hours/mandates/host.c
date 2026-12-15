#include <assert.h>
#include <stdio.h>
#include <string.h>

#define HOUSE_LETTERPRESS_MARKS
#include "type.h"
#include "face.h"
#include "hours/fuel.h"
#include "hours/geology.h"
#include "hours/orders.h"
#include "hours/talents.h"
#include "hours/workers.h"

static struct { uint8_t line[320], invalid; } v;
#include "letterpress.h"

/* Replace LCD I/O only. Actual campaign, construction, crews, rock,
 * fuel, mail, research, and archiving all come from the game. */
void ui_init(void) {}
void page_beep(uint8_t n) { (void)n; }
void page_motion(void) {}
void page_point(void) {}
void page_render(uint8_t n) { (void)n; }
void hal_vsync(void) {}
uint8_t hal_pad(void) { return 0; }

static void opening_for(uint16_t seed)
{
    memset(&house,0,sizeof house);
    sim_init(seed);
    campaign_start(seed);
    campaign_ready();
    house.condition=WORKING;
    R.cash=400;
    R.looking=0;
    R.site[HOME_PIT].rank=3;
    R.site[HOME_PIT].timer=255;
    HRS.crew[HOME_PIT].hands=2;
    assert(hours_leader_order(ACT_RECRUIT,0)==OKAY);
    R.cash=400;
    R.expenses=0;
    assert(campaign_act(ACT_ASSIGN,HOURS_ASSIGN(HOME_PIT,1))==OKAY);
    assert(R.site[HOME_PIT].officer==1);
}

static void opening(void)
{
    opening_for(0x51a7u);
}

static HoursPlanQuote quote(uint8_t mode,uint8_t cap)
{
    HoursPlanQuote q;
    hours_plan_quote(R.active,mode,cap,&q);
    return q;
}

static void trace(const char *label,const HoursPlanQuote *q)
{
    printf("%s work %u (%u,%u) to (%u,%u), $%u of $%u, result %u\n",
           label,q->work,q->x,q->y,q->target_x,q->target_y,q->cost,q->total,q->result);
    fflush(stdout);
}

static void check_build(const HoursPlanQuote *q)
{
    if (q->work==HOURS_PLAN_REPAIR) {
        assert(sim_repair_cost(q->x,q->y)>0u);
    } else {
        assert(world_place_reason(q->x,q->y,q->work,mine_sim.tech)==P_OK);
    }
}

static void local(void)
{
    opening();
    HoursPlanQuote q=quote(HP_THRIFT,48u);
    assert(q.result==HPO_PROGRESS && q.total>=q.cost);
    trace("Opening thrift",&q);
    check_build(&q);
    uint16_t cash=R.cash,till=mine_sim.cash,spent=mine_sim.spent;
    assert(campaign_act(ACT_WARRANT,HOME_PIT)==CLOSED);
    assert(campaign_act(ACT_LOCAL_BUILD,HOME_PIT)==OKAY);
    assert(R.act_cost==q.cost && R.cash==cash-q.cost && R.expenses==q.cost);
    assert(mine_sim.cash==till && mine_sim.spent==spent);
    assert(HRS.plan[0].work==q.work && HRS.plan[0].target_x==q.target_x);
    assert(HRS.quarter==3 && !R.turn);
}

static void erase_stock(void)
{
    for (uint8_t y=WORLD_FIRST_LEVEL_Y;y<=WORLD_LAST_LEVEL_Y;++y)
        for (uint8_t x=WORLD_GALLERY_LEFT;x<=WORLD_GALLERY_RIGHT;++x)
            if (world_ore_remaining(x,y)) world_terrain_cells[y+1u][x]=0;
}

static void disturbed(void)
{
    opening();
    HoursPlanQuote first=quote(HP_THRIFT,hours_plan_cap(HP_THRIFT));
    assert(first.result==HPO_PROGRESS);
    assert(hours_plan_order(ACT_PLAN,HOURS_PLAN_ARG(0,HP_THRIFT))==OKAY);
    hours_plans();
    assert(HRS.plan[0].spent==first.cost);
    /* The claim now has a paid cut to the former lead, whose seam is
     * deliberately exhausted alongside the founding drill. */
    world_terrain_cells[first.target_y+1u][first.target_x]=0;
    world_terrain_cells[WORLD_FIRST_LEVEL_Y+1u][WORLD_START_DRILL_X]=0;
    R.site[0].fault=DRY;
    HRS.crew[0].hands=1;
    HoursPlanQuote next=quote(HP_THRIFT,hours_plan_cap(HP_THRIFT)-HRS.plan[0].spent);
    trace("Disturbed thrift",&next);
    assert(next.result==HPO_PROGRESS);
    assert(next.target_x!=first.target_x || next.target_y!=first.target_y);
    for (uint8_t i=0;i<16u && hours_plan_pending(0);++i) hours_plans();
    assert(HRS.plan[0].result==HPO_DONE && HRS.crew[0].hands==1);
    const SimMachine *rig=sim_machine_at(HRS.plan[0].target_x,HRS.plan[0].target_y);
    assert(rig && rig->connected && hours_staffed(0,rig-mine_sim.machines));
    assert(!hours_staffed(0,2) && !R.site[0].fault);
    puts("Thrift resurvey changed face and moved its single hand after haulage cleared.");
}

static void second_survey(void)
{
    opening();
    HRS.science[HX_SURVEY]=2;
    HRS.leader[0].xp=24;
    HRS.leader[0].rank=1;
    HoursPlanQuote before=quote(HP_FUEL,hours_plan_cap(HP_FUEL));
    assert(hours_equip(HOURS_KIT_ARG(0,HS_SECOND_SURVEY))==OKAY);
    HoursPlanQuote after=quote(HP_FUEL,hours_plan_cap(HP_FUEL));
    assert(after.result==HPO_PROGRESS && after.work==B_SINK && before.work==B_SINK);
    assert(after.x==before.x && after.y==before.y && after.cost+2u==before.cost);
    trace("Second Survey's discounted fuel route",&after);
}

static void blocked_gallery(void)
{
    opening();
    mine_sim.cash=300;
    assert(sim_build(SHAFT_X,world_shaft_bottom(),B_SINK)==P_OK);
    assert(sim_build(SHAFT_X+1u,WORLD_FIRST_LEVEL_Y+2u,B_TUNNEL)==P_OK);
    uint8_t ore=world_ore_remaining(WORLD_BACKUP_DRILL_X,WORLD_FIRST_LEVEL_Y);
    erase_stock();
    world_terrain_cells[WORLD_FIRST_LEVEL_Y+1u][WORLD_BACKUP_DRILL_X]=ore;
    assert(ore && world_place_reason(SHAFT_X+1u,WORLD_FIRST_LEVEL_Y,B_TUNNEL,0u)==P_TUNNEL_FLOOR);
    HoursPlanQuote q=quote(HP_THRIFT,48u);
    assert(!q.work && q.result==HPO_ROUTE);
    assert(campaign_act(ACT_LOCAL_BUILD,0)==NOT_READY && R.cash==400u && !R.expenses);
    puts("An actual neighboring gallery blocks access; no tunnel or payment is authorised.");
}

static void strata(void)
{
    uint8_t water=0,hard=0;
    for (uint8_t deed=0;deed<16u && !(water && hard);++deed) {
        opening_for(0x51a7u+271u*deed);
        HRS.science[HX_EXTRACTION]=1;
        hours_apply_tech();
        mine_sim.cash=300;
        while (world_shaft_bottom()<28u)
            assert(sim_build(SHAFT_X,world_shaft_bottom(),B_SINK)==P_OK);
        uint8_t cells[WORLD_H][WORLD_W];
        memcpy(cells,world_terrain_cells,sizeof cells);
        for (uint8_t y=19u;y<=26u && !(water && hard);++y) {
            for (uint8_t x=WORLD_GALLERY_LEFT;x<=WORLD_GALLERY_RIGHT;++x) {
                uint8_t ore=world_ore_remaining(x,y);
                if (!ore) continue;
                erase_stock();
                world_terrain_cells[y+1u][x]=ore;
                HoursPlanQuote q=quote(HP_YIELD,100u);
                if (!water && q.result==HPO_WATER) {
                    HRS.science[HX_DRAINAGE]=1;
                    hours_apply_tech();
                    q=quote(HP_YIELD,100u);
                    if (q.result==HPO_PROGRESS) {
                        assert(q.target_x==x && q.target_y==y);
                        check_build(&q);
                        trace("Drainage unlocks aquifer route",&q);
                        water=1;
                    }
                    HRS.science[HX_DRAINAGE]=0;
                    hours_apply_tech();
                } else if (!hard && q.result==HPO_STONE) {
                    HRS.science[HX_DRAINAGE]=5;
                    hours_apply_tech();
                    assert(quote(HP_YIELD,100u).result==HPO_STONE);
                    HRS.science[HX_DRAINAGE]=0;
                    hours_apply_tech();
                    hard=1;
                }
                memcpy(world_terrain_cells,cells,sizeof cells);
            }
        }
    }
    assert(water && hard);
    puts("Drainage unlocks a stocked wet cut. Rank V does not open hard rock.");
}

static void limits(void)
{
    opening();
    uint16_t cash=R.cash;
    SimState before=mine_sim;
    HoursPlanQuote q=quote(HP_THRIFT,1);
    assert(q.result==HPO_BUDGET);
    R.cash=HOURS_PLAN_HOUSE_FLOOR;
    q=quote(HP_THRIFT,48);
    assert(q.result==HPO_CASH);
    assert(campaign_act(ACT_LOCAL_BUILD,HOME_PIT)==SHORT_CASH);
    assert(!memcmp(&before,&mine_sim,sizeof before) && !HRS.plan[0].spent);
    R.cash=cash;
    mine_sim.cash=SHIFT_RESERVE-1u;
    assert(quote(HP_THRIFT,48).result==HPO_RESERVE);
    mine_sim.cash=SHIFT_RESERVE;
    mine_sim.debt=1;
    assert(quote(HP_THRIFT,48).result==HPO_DEBT);
    mine_sim.debt=0;
    HRS.crew[0].hands=1;
    assert(quote(HP_THRIFT,48).result==HPO_CREW);
    HRS.crew[0].hands=2;
    HRS.crew[0].bunker=0;
    assert(quote(HP_THRIFT,48).result==HPO_FUEL);
    assert(quote(HP_FUEL,80).result==HPO_PROGRESS);
    HRS.crew[0].bunker=HH_OPENING_COAL;
    mine_sim.machine_count=SIM_MACHINE_CAPACITY;
    assert(quote(HP_THRIFT,48).result==HPO_LIMIT);
    mine_sim.machine_count=3;
    erase_stock();
    assert(quote(HP_THRIFT,48).result==HPO_EMPTY);
    assert(quote(HP_FUEL,80).result==HPO_EMPTY);
    assert(R.cash==cash && R.expenses==0);
    puts("All refusal states preserve accounts and installations.");
}

static void reassign(void)
{
    opening();
    uint8_t arg=HOURS_PLAN_ARG(HOME_PIT,HP_THRIFT);
    assert(campaign_act(ACT_PLAN,arg)==OKAY);
    assert(HRS.plan[0].result==HPO_SIGNED && HRS.plan[0].officer==1);
    assert(campaign_act(ACT_PLAN,HOURS_PLAN_ARG(0,HP_NONE))==OKAY);
    uint16_t cash=R.cash;
    hours_plans();
    assert(HRS.plan[0].result==HPO_REVOKED && R.cash==cash);
    assert(campaign_act(ACT_PLAN,arg)==OKAY);
    HRS.quarter=0;
    assert(campaign_act(ACT_ASSIGN,HOURS_ASSIGN(0,0))==OKAY);
    assert(HRS.plan[0].result==HPO_OFFICER);
    assert(campaign_act(ACT_ASSIGN,HOURS_ASSIGN(0,1))==OKAY);
    hours_plans();
    assert(HRS.plan[0].result==HPO_OFFICER && R.cash==cash);
    assert(campaign_act(ACT_PLAN,arg)==OKAY);
    R.officer[0].dead=UNREPORTED;
    hours_plans();
    assert(R.cash==cash && HRS.plan[0].result==HPO_SIGNED);
    campaign_dispatch(HOME_PIT,EV_KILLED,1);
    campaign_report(HOME_PIT,1);
    assert(R.officer[0].dead==DEAD && !R.site[0].officer);
    assert(HRS.plan[0].result==HPO_OFFICER && R.cash==cash);
    puts("Revocation and recalled authority stay closed. An unseen death stops work until its letter exposes the loss.");
}

static void repair_protect(void)
{
    opening();
    mine_sim.lift.hp=0;
    R.site[0].fault=BELT;
    HoursPlanQuote q=quote(HP_SAFETY,56u);
    assert(q.result==HPO_PROGRESS && q.work==HOURS_PLAN_REPAIR);
    check_build(&q);
    uint16_t cash=R.cash;
    assert(campaign_act(ACT_LOCAL_BUILD,0)==OKAY);
    assert(mine_sim.lift.hp==mine_sim.lift.max_hp && !R.site[0].fault && R.cash==cash-q.cost);
    R.agitation=100u;
    R.crisis=1;
    assert(quote(HP_THRIFT,48).result==HPO_RISK);
    q=quote(HP_SAFETY,56);
    trace("High threat protection",&q);
    assert(q.result==HPO_PROGRESS && q.work==B_TURRET);
    check_build(&q);
    assert(hours_plan_order(ACT_PLAN,HOURS_PLAN_ARG(0,HP_SAFETY))==OKAY);
    hours_plans();
    assert(HRS.plan[0].result==HPO_DONE);
    const SimMachine *m=sim_machine_at(q.x,q.y);
    assert(m && m->kind==B_TURRET && hours_staffed(0,m-mine_sim.machines));
}

static void open_remote(uint8_t id,uint8_t officer)
{
    R.site[id].owned=1;
    R.site[id].rank=3;
    R.site[id].timer=255;
    campaign_new_pit(id);
    HRS.crew[id].hands=2;
    R.officer[officer-1u].hired=1;
    assert(campaign_manage(ACT_ASSIGN,HOURS_ASSIGN(id,officer))==OKAY);
}

static void away(uint8_t clocked)
{
    opening();
    HRS.science[HX_EXTRACTION]=1;
    HRS.science[HX_SURVEY]=2;
    HRS.science[HX_DRAINAGE]=1;
    HRS.science[HX_VENTILATION]=3;
    hours_apply_tech();
    open_remote(RED_PIT,5);
    uint8_t coal=hours_coal_column(mine_sim.seed,HOURS_FIRST_COAL_LEVEL);
    HoursPlanQuote q=quote(HP_FUEL,hours_plan_cap(HP_FUEL));
    assert(q.result==HPO_PROGRESS && q.target_y==HOURS_FIRST_COAL_LEVEL && q.target_x==coal);
    trace("Red Pit fuel",&q);
    assert(hours_plan_order(ACT_PLAN,HOURS_PLAN_ARG(RED_PIT,HP_FUEL))==OKAY);

    open_remote(DEEP_PIT,12);
    R.site[DEEP_PIT].patrol=2;
    mine_sim.cash=300;
    uint16_t seam=hours_cavern_seam(mine_sim.seed,0);
    uint8_t x=(uint8_t)seam,y=seam>>8;
    while (world_shaft_bottom()<y)
        assert(sim_build(SHAFT_X,world_shaft_bottom(),B_SINK)==P_OK);
    uint8_t stock=world_ore_remaining(x,y);
    assert(stock && world_ore_tier(x,y)>1);
    erase_stock();
    world_terrain_cells[y+1u][x]=stock;
    mine_sim.cash=SHIFT_RESERVE;
    R.site[DEEP_PIT].fault=DRY;
    q=quote(HP_YIELD,hours_plan_cap(HP_YIELD));
    trace("Deep Pit yield",&q);
    assert(q.result==HPO_PROGRESS && q.target_x==x && q.target_y==y);
    assert(hours_plan_order(ACT_PLAN,HOURS_PLAN_ARG(DEEP_PIT,HP_YIELD))==OKAY);
    HoursPlanQuote thrift=quote(HP_THRIFT,hours_plan_cap(HP_THRIFT));
    assert(thrift.result==HPO_BUDGET || thrift.total==q.total);

    campaign_archive();
    campaign_fetch(HOME_PIT);
    R.where=CITY;
    SimState owner=mine_sim;
    uint8_t rows[WORLD_H][WORLD_W];
    memcpy(rows,world_terrain_cells,sizeof rows);
    uint16_t cash=R.cash;
    for (uint8_t i=0;i<25u && (hours_plan_pending(RED_PIT)||hours_plan_pending(DEEP_PIT));++i) {
        uint8_t prev=HRS.plan[RED_PIT].spent+HRS.plan[DEEP_PIT].spent;
        if (clocked) assert(campaign_next()==OKAY);
        else hours_plans();
        uint8_t spent=HRS.plan[RED_PIT].spent+HRS.plan[DEEP_PIT].spent;
        printf("Away work %u: red %u/$%u, deep %u/$%u\n",i+1u,
               HRS.plan[RED_PIT].result,HRS.plan[RED_PIT].spent,
               HRS.plan[DEEP_PIT].result,HRS.plan[DEEP_PIT].spent);
        assert(spent>prev);
        assert(R.active==HOME_PIT && mine_sim.seed==owner.seed);
        assert(R.expenses==spent);
        if (!clocked) {
            assert(!memcmp(&owner,&mine_sim,sizeof owner));
            assert(!memcmp(rows,world_terrain_cells,sizeof rows));
            assert(R.cash==cash-spent);
        } else {
            assert(mine_sim.machine_count==owner.machine_count);
            assert(world_ore_remaining(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y)<
                   rows[WORLD_FIRST_LEVEL_Y+1u][WORLD_START_DRILL_X]);
        }
    }
    assert(HRS.plan[RED_PIT].result==HPO_DONE);
    assert(HRS.plan[DEEP_PIT].result==HPO_DONE);
    assert(K[RED_PIT].sim.cash==SHIFT_RESERVE && K[DEEP_PIT].sim.cash==SHIFT_RESERVE);
    campaign_fetch(RED_PIT);
    const SimMachine *m=sim_machine_at(coal,HOURS_FIRST_COAL_LEVEL);
    assert(m && m->kind==B_DRILL && m->connected && hours_staffed(RED_PIT,m-mine_sim.machines));
    uint8_t coal_before=world_ore_remaining(coal,HOURS_FIRST_COAL_LEVEL);
    campaign_fetch(DEEP_PIT);
    m=sim_machine_at(x,y);
    assert(m && m->kind==B_HEAVY_DRILL && m->connected && hours_staffed(DEEP_PIT,m-mine_sim.machines));

    /* Through the real campaign clock, both rigs now work and the first
     * closed shift bills each crew and adds to the inland coal stock. */
    campaign_fetch(HOME_PIT);
    assert(campaign_next()==OKAY);
    assert(K[RED_PIT].terrain[HOURS_FIRST_COAL_LEVEL+1u][coal]<coal_before);
    assert(K[DEEP_PIT].terrain[y+1u][x]<stock);
    assert(R.active==HOME_PIT && R.turn>0);
}

static void measure_card(void)
{
    assert(!U.invalid && U.choices<=12);
    for (uint8_t i=0;i<18u;++i) {
        uint8_t n=measure(U.line[i]);
        if (n>(U.style[i]==4u ? 138u : 150u))
            fprintf(stderr,"Width %u for row %u: %s\n",n,i,U.line[i]);
        assert(n<=(U.style[i]==4u ? 138u : 150u));
    }
}

static void cards(void)
{
    opening();
    for (uint8_t mode=0;mode<HP_COUNT;++mode) {
        memset(&U,0,sizeof U);
        hours_plan_review(ACT_PLAN,HOURS_PLAN_ARG(0,mode));
        measure_card();
    }
    memset(&U,0,sizeof U);
    hours_plan_review(ACT_LOCAL_BUILD,0);
    measure_card();
    for (uint8_t page=PG_PLANS;page<=PG_ORDERS;page=PG_ORDERS) {
        memset(&U,0,sizeof U);
        U.page=page;
        hours_page_plans();
        measure_card();
        if (page==PG_ORDERS) break;
    }
    puts("Both work cards and all quote modes fit cartridge typography.");
}

static void seeds(void)
{
    unsigned contrasts=0;
    for (uint8_t i=0;i<64u;++i) {
        opening_for(0x51a7u+1021u*i);
        HoursPlanQuote plan[HP_COUNT];
        for (uint8_t mode=HP_THRIFT;mode<HP_COUNT;++mode) {
            plan[mode]=quote(mode,hours_plan_cap(mode));
            assert(plan[mode].result==HPO_PROGRESS);
            check_build(&plan[mode]);
        }
        HoursPlanQuote thrift=plan[HP_THRIFT],yield=plan[HP_YIELD],fuel=plan[HP_FUEL];
        if (thrift.target_x!=yield.target_x || thrift.target_y!=yield.target_y) ++contrasts;
        assert(hours_coal(mine_sim.seed,fuel.target_x,fuel.target_y));
        assert(!hours_coal(mine_sim.seed,thrift.target_x,thrift.target_y));
    }
    assert(contrasts>0u);
    printf("64 deeds, 256 immediately legal quotes and %u thrift/yield target disagreements.\n",contrasts);
}

int main(void)
{
    local();
    limits();
    disturbed();
    second_survey();
    blocked_gallery();
    strata();
    reassign();
    repair_protect();
    away(0);
    away(1);
    cards();
    seeds();
    return 0;
}
