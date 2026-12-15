#define main run_reference_mandates
#include "../mandates/host.c"
#undef main

#include "hours/leaders.h"
#include "hours/research.h"
#include "hours/risk.h"
#include "minerals.h"

static const char *const policies[HP_COUNT]={"None","Thrift","Yield","Protection","Fuel"};

static void local_orders(uint8_t mode)
{
    /* Keep the field's load in view throughout, then charge through the
     * real House clock and compare each payment to a read-only survey. */
    uint8_t pit=R.active;
    assert(campaign_act(ACT_PLAN,HOURS_PLAN_ARG(pit,mode))==OKAY);
    HoursPlanData *p=&HRS.plan[pit];
    unsigned steps=0;
    while (hours_plan_pending(pit) && steps<30u) {
        HoursPlanQuote q=quote(mode,p->budget-p->spent);
        assert(q.result==HPO_PROGRESS);
        check_build(&q);
        uint16_t expenses=R.expenses,turn=R.turn;
        uint8_t spent=p->spent;
        assert(campaign_act(ACT_WAIT,1)==OKAY);
        assert(R.turn==turn+1u && R.expenses==expenses+q.cost);
        assert(p->spent==spent+q.cost && p->work==q.work && p->spent<=p->budget);
        assert(p->target_x==q.target_x && p->target_y==q.target_y);
        assert(R.active==pit && mine_sim.cash>=SIM_CASH_RESERVE);
        printf("%s %u shift %u job %u at (%u,%u), $%u, spent $%u/$%u\n",
               policies[mode],pit,R.turn,q.work,q.x,q.y,q.cost,p->spent,p->budget);
        ++steps;
    }
    assert(p->result==HPO_DONE && steps);
}

static void same_deed(void)
{
    static const char *const label[]={"Seeded","Disturbed"};
    for (uint8_t changed=0;changed<=1u;++changed) {
        for (uint8_t mode=HP_THRIFT;mode<HP_COUNT;++mode) {
            opening();
            mine_sim.cash=100u;
            HRS.science[HX_EXTRACTION]=1;
            hours_apply_tech();
            if (changed) {
                assert(sim_build(SHAFT_X,world_shaft_bottom(),B_SINK)==P_OK);
                assert(sim_build(SHAFT_X+1u,WORLD_FIRST_LEVEL_Y+2u,B_TUNNEL)==P_OK);
                uint8_t ox=WORLD_BACKUP_DRILL_X,oy=WORLD_FIRST_LEVEL_Y;
                world_terrain_cells[oy+1u][ox]=0;
                /* The actual cutoff now forces a different working
                 * row even where rich raw stock remains. */
                assert(world_place_reason(SHAFT_X+1u,oy,B_TUNNEL,mine_sim.tech)==P_TUNNEL_FLOOR);
            }
            if (changed && mode==HP_SAFETY) {
                R.agitation=100;
                R.crisis=1;
                R.clock=28;
            }
            HoursPlanQuote q=quote(mode,hours_plan_cap(mode));
            printf("%s %s on %04X: column %u depth %u, first job %u, $%u projected\n",
                   label[changed],policies[mode],R.seed,q.target_x,q.target_y,q.work,q.total);
            assert(q.result==HPO_PROGRESS);
            local_orders(mode);
            const HoursPlanData *p=&HRS.plan[0];
            const SimMachine *m=sim_machine_at(p->target_x,p->target_y);
            assert(m && m->hp && hours_staffed(0,m-mine_sim.machines));
            if (mode==HP_FUEL) assert(hours_coal(mine_sim.seed,m->x,m->y));
            else if (changed && mode==HP_SAFETY) {
                assert(m->kind==B_TURRET);
                uint8_t station=m-mine_sim.machines;
                assert(hours_crew_order(ACT_CREW,HOURS_CREW_ARG(0,HOURS_CREW_HIRE))==OKAY);
                assert(quote(HP_THRIFT,48u).result==HPO_PROGRESS);
                assert(hours_crew_order(ACT_CREW,HOURS_CREW_ARG(0,HOURS_CREW_RELIEVE+station))==OKAY);
                assert(quote(HP_THRIFT,48u).result==HPO_RISK);
                puts("A working guard cleared the risk gate. The same tower without a hand did not.");
            } else assert(m->connected && !hours_coal(mine_sim.seed,m->x,m->y));
        }
    }
}

static void held_freight(void)
{
    opening();
    HRS.crew[0].hands=1;
    SimMachine *starter=&mine_sim.machines[2];
    uint8_t ore=world_ore_remaining(starter->x,starter->y);
    assert(world_ore_take(starter->x,starter->y,ore)==ore);
    starter->ore=4u;
    assert(sim_retire_drill_reason(starter->x,starter->y)==P_FREIGHT_PENDING);
    assert(campaign_act(ACT_PLAN,HOURS_PLAN_ARG(0,HP_THRIFT))==OKAY);
    uint16_t paid=R.expenses;
    hours_plans();
    assert(HRS.plan[0].result==HPO_CREW && R.expenses==paid);
    uint8_t elapsed=0;
    while (elapsed<240u && sim_retire_drill_reason(starter->x,starter->y)!=P_OK) {
        sim_tick_with_services(1,1,1);
        ++elapsed;
    }
    assert(elapsed && sim_retire_drill_reason(starter->x,starter->y)==P_OK);
    assert(!starter->ore && hours_staffed(0,2) && R.expenses==paid);
    assert(quote(HP_THRIFT,48u).result==HPO_PROGRESS);
    assert(campaign_act(ACT_PLAN,HOURS_PLAN_ARG(0,HP_NONE))==OKAY);
    local_orders(HP_THRIFT);
    const HoursPlanData *p=&HRS.plan[0];
    const SimMachine *new_rig=sim_machine_at(p->target_x,p->target_y);
    assert(new_rig && !hours_staffed(0,2) && hours_staffed(0,new_rig-mine_sim.machines));
    printf("Freight held the post for %u field ticks, then the lone retained hand transferred.\n",elapsed);
}

static void cold_recovery(void)
{
    opening();
    mine_sim.cash=100;
    HRS.crew[0].bunker=0;
    hours_fuel_fetch(0);
    assert(quote(HP_THRIFT,48u).result==HPO_FUEL);
    assert(campaign_act(ACT_FUEL,HH_FUEL_ARG(0,HH_FUEL_HAND))==NO_STOCK);
    local_orders(HP_FUEL);
    const HoursPlanData *p=&HRS.plan[0];
    uint8_t x=p->target_x,y=p->target_y,stock=world_ore_remaining(x,y);
    assert(stock && !HRS.crew[0].bunker);
    uint8_t starter=world_ore_remaining(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y);
    HRS.quarter=0;
    uint16_t cash=R.cash,expenses=R.expenses;
    assert(campaign_act(ACT_FUEL,HH_FUEL_ARG(0,HH_FUEL_HAND))==OKAY);
    assert(R.cash==cash && R.expenses==expenses && R.act_value==4u);
    assert(hours_fuel_stock()==4 && world_ore_remaining(x,y)==stock-4u);
    assert(campaign_act(ACT_WAIT,1)==OKAY);
    assert(HRS.crew[0].usage && world_ore_remaining(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y)<starter);
    assert(world_ore_remaining(x,y)<stock-4u);
    printf("Cold recovery, four hand-win sacks from (%u,%u), live steam and both drills working next shift.\n",x,y);
}

static void service_and_limit(void)
{
    opening();
    mine_sim.cash=0;
    assert(campaign_act(ACT_PLAN,HOURS_PLAN_ARG(0,HP_YIELD))==OKAY);
    assert(campaign_act(ACT_WAIT,1)==OKAY);
    assert(HRS.plan[0].result==HPO_RESERVE && mine_sim.debt && R.site[0].fault==STRIKE);
    uint8_t overdue=mine_sim.debt;
    assert(campaign_act(ACT_WAIT,1)==OKAY);
    assert(HRS.plan[0].result==HPO_DEBT && R.expenses==0u);
    HRS.quarter=0;
    assert(campaign_act(ACT_REPAIR,0)==OKAY && !mine_sim.debt && R.expenses==overdue);
    assert(campaign_act(ACT_DEPOSIT,0)==OKAY && mine_sim.cash<SHIFT_RESERVE);
    assert(quote(HP_YIELD,100u).result==HPO_RESERVE);
    assert(campaign_act(ACT_DEPOSIT,0)==OKAY && mine_sim.cash>=SHIFT_RESERVE);
    assert(R.expenses==overdue+48u);
    mine_sim.machines[0].hp=0;
    R.site[0].fault=RAID;
    HoursPlanQuote repair=quote(HP_YIELD,100u);
    assert(repair.result==HPO_PROGRESS && repair.work==HOURS_PLAN_REPAIR);
    assert(campaign_act(ACT_WAIT,1)==OKAY);
    assert(HRS.plan[0].spent==repair.cost && R.expenses==overdue+48u+repair.cost);
    assert(mine_sim.machines[0].hp==mine_sim.machines[0].max_hp && !R.site[0].fault);
    printf("Paid $%u crew arrears and restored the reserve. The order repaired the cold boiler for $%u.\n",
           overdue,repair.cost);

    opening();
    mine_sim.cash=1200u;
    for (uint8_t x=0;x<WORLD_W;++x) {
        if (world_place_reason(x,WORLD_SURFACE_Y,B_TURRET,0)==P_OK)
            assert(sim_build(x,WORLD_SURFACE_Y,B_TURRET)==P_OK);
    }
    assert(sim_build(SHAFT_X-2u,WORLD_FIRST_LEVEL_Y,B_TURRET)==P_OK);
    assert(sim_build(SHAFT_X-1u,WORLD_FIRST_LEVEL_Y,B_TURRET)==P_OK);
    assert(sim_build(SHAFT_X,world_shaft_bottom(),B_SINK)==P_OK);
    uint8_t y=world_shaft_bottom();
    for (uint8_t x=SHAFT_X+1u;x<=SHAFT_X+3u;++x) assert(sim_build(x,y,B_TUNNEL)==P_OK);
    assert(sim_build(SHAFT_X+1u,y,B_LAMP)==P_OK);
    for (uint8_t x=SHAFT_X+1u;x<=SHAFT_X+3u;++x) assert(sim_build(x,y,B_TURRET)==P_OK);
    assert(mine_sim.machine_count==SIM_MACHINE_CAPACITY);
    assert(campaign_act(ACT_PLAN,HOURS_PLAN_ARG(0,HP_THRIFT))==OKAY);
    SimState installed=mine_sim;
    hours_plans();
    assert(HRS.plan[0].result==HPO_LIMIT && !HRS.plan[0].spent && !R.expenses);
    assert(!memcmp(&installed,&mine_sim,sizeof installed));
    puts("Every machine slot was filled by native placement. The refused order took no action.");
}

static void delayed_loss(void)
{
    opening();
    R.cash=1200u;
    for (uint8_t candidate=1;candidate<STAFF;++candidate)
        assert(hours_leader_order(ACT_RECRUIT,candidate)==OKAY);
    const uint8_t senior=STAFF,identity=STAFF-1u;
    assert(HRS.leader[senior-1u].identity==identity);
    HRS.leader[senior-1u].xp=48;
    HRS.leader[senior-1u].rank=2;
    open_remote(RED_PIT,senior);
    open_remote(DEEP_PIT,2);
    campaign_fetch(HOME_PIT);
    R.where=CITY;
    R.home=R.posts[CITY];
    assert(campaign_delay(RED_PIT)>=2u);
    assert(campaign_act(ACT_PLAN,HOURS_PLAN_ARG(RED_PIT,HP_THRIFT))==OKAY);
    assert(campaign_manage(ACT_ASSIGN,HOURS_ASSIGN(DEEP_PIT,senior))==OKAY);
    assert(HRS.plan[RED_PIT].result==HPO_OFFICER && !hours_plan_pending(RED_PIT));
    assert(HRS.leader[senior-1u].rank==2u && HRS.leader[senior-1u].xp==48u);
    assert(campaign_manage(ACT_ASSIGN,HOURS_ASSIGN(RED_PIT,senior))==OKAY);
    assert(!hours_plan_pending(RED_PIT));
    HRS.quarter=0;
    assert(campaign_act(ACT_PLAN,HOURS_PLAN_ARG(RED_PIT,HP_THRIFT))==OKAY);
    hours_plans();
    uint8_t spent=HRS.plan[RED_PIT].spent;
    assert(spent && hours_plan_pending(RED_PIT));

    Holding *lease=&R.site[RED_PIT];
    R.cash=HOURS_PLAN_HOUSE_FLOOR;
    K[RED_PIT].sim.lift.hp=0;
    lease->fault=BELT;
    lease->strength=5;
    lease->since=4;
    assert(campaign_act(ACT_WAIT,1)==OKAY);
    assert(R.officer[senior-1u].dead==UNREPORTED && lease->known.incident!=EV_KILLED);
    assert(lease->due>=2 && lease->letter.incident==EV_KILLED);
    assert(HRS.plan[RED_PIT].result==HPO_CASH && HRS.plan[RED_PIT].officer==senior);
    assert(HRS.plan[RED_PIT].spent==spent && hours_plan_pending(RED_PIT));
    R.cash=1200u;
    K[RED_PIT].sim.lift.hp=K[RED_PIT].sim.lift.max_hp;
    assert(hours_leader_order(ACT_RECRUIT,STAFF)==FULL);
    uint16_t expenses=R.expenses;
    while (lease->due>1u) {
        assert(campaign_act(ACT_WAIT,1)==OKAY);
        assert(R.officer[senior-1u].dead==UNREPORTED);
        assert(HRS.plan[RED_PIT].spent==spent && R.expenses==expenses);
        assert(HRS.plan[RED_PIT].result==HPO_CASH);
    }
    assert(campaign_act(ACT_WAIT,1)==OKAY);
    assert(R.officer[senior-1u].dead==DEAD && lease->known.incident==EV_KILLED);
    assert(HRS.plan[RED_PIT].result==HPO_OFFICER && !hours_plan_pending(RED_PIT));
    assert(R.expenses==expenses);
    assert(hours_leader_order(ACT_RECRUIT,STAFF)==OKAY && R.act_value==senior);
    assert(HRS.leader[senior-1u].rank==0u && HRS.leader[senior-1u].xp==0u);
    assert(HRS.plan[RED_PIT].officer==(HOURS_ARCHIVED_NAME|identity));
    memset(&U,0,sizeof U);
    U.page=PG_ORDERS;
    U.ref=RED_PIT;
    hours_page_plans();
    char retired_name[24];
    hours_candidate_name(identity,retired_name);
    assert(!strcmp(U.line[6],retired_name));
    assert(hours_sane());
    printf("%s kept the old signature after seat %u passed to a new recruit, with no work after the unseen loss.\n",
           retired_name,senior);
}

static void field_depth(void)
{
    opening();
    R.site[DEEP_PIT].owned=1;
    R.site[DEEP_PIT].rank=3;
    R.site[DEEP_PIT].timer=255;
    R.site[DEEP_PIT].patrol=2;
    campaign_new_pit(DEEP_PIT);
    HRS.science[HX_EXTRACTION]=1;
    HRS.science[HX_SURVEY]=5;
    HRS.science[HX_DRAINAGE]=5;
    HRS.science[HX_VENTILATION]=5;
    HRS.crew[DEEP_PIT].hands=2;
    HRS.crew[DEEP_PIT].bunker=HH_BUNKER_MAX;
    hours_fuel_fetch(DEEP_PIT);
    hours_apply_tech();
    mine_sim.cash=300u;
    uint16_t seam=hours_cavern_seam(mine_sim.seed,2);
    uint8_t x=(uint8_t)seam,y=seam>>8u;
    assert(y>=52u && world_ore_kind(x,y)==TERRAIN_ORE_FOXFIRE);
    while (world_shaft_bottom()<y)
        assert(sim_build(SHAFT_X,world_shaft_bottom(),B_SINK)==P_OK);
    uint8_t stock=world_ore_remaining(x,y);
    erase_stock();
    world_terrain_cells[y+1u][x]=stock;
    R.site[DEEP_PIT].fault=DRY;
    R.where=DEEP_PIT;
    R.home=R.posts[DEEP_PIT];
    assert(campaign_manage(ACT_ASSIGN,HOURS_ASSIGN(DEEP_PIT,1))==OKAY);
    HoursPlanQuote q=quote(HP_YIELD,hours_plan_cap(HP_YIELD));
    assert(q.result==HPO_PROGRESS && q.target_x==x && q.target_y==y);
    assert(quote(HP_THRIFT,hours_plan_cap(HP_THRIFT)).result==HPO_BUDGET);
    HRS.science[HX_EXTRACTION]=0;
    hours_apply_tech();
    assert(quote(HP_YIELD,hours_plan_cap(HP_YIELD)).result==HPO_TECH);
    HRS.science[HX_EXTRACTION]=1;
    hours_apply_tech();
    trace("Depleted deep claim",&q);
    local_orders(HP_YIELD);
    const SimMachine *m=sim_machine_at(x,y);
    assert(m && m->kind==B_HEAVY_DRILL && m->connected &&
        hours_staffed(DEEP_PIT,m-mine_sim.machines));
    assert(world_ore_remaining(x,y)<stock);
    printf("Foxfire at (%u,%u) reopened the dry estate and paid on the campaign clock.\n",x,y);
}

int main(void)
{
    setvbuf(stdout,NULL,_IONBF,0);
    same_deed();
    held_freight();
    cold_recovery();
    service_and_limit();
    delayed_loss();
    field_depth();
    return 0;
}
