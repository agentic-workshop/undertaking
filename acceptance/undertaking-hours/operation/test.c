#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "album.h"
#include "trial.h"
#include "hours/engineering.h"
#include "hours/fuel.h"
#include "hours/risk.h"
#include "hours/workers.h"

Album album;
extern uint8_t payroll_timer, wages_owed;

enum {
    PIT_ID=RED_PIT,
    ORE_SLOT=2,
    COAL_SLOT=3,
    TOWER_SLOT=4,
    COAL_X=SHAFT_X-2u,
    COAL_Y=WORLD_FIRST_LEVEL_Y+WORLD_SINK_STEP
};
enum { ORE_POST=1, COAL_POST=2, TOWER_POST=4 };

typedef struct {
    unsigned ore, coal, cash, spent;
} Opening;

typedef struct {
    unsigned ore, coal, ore_cargo, coal_cargo, bunker, burned;
    unsigned sold, revenue, wages, pit, house, pending, debt;
} LedgerCheck;

static uint8_t crew_order(uint8_t instruction)
{
    return hours_crew_order(ACT_CREW,HOURS_CREW_ARG(PIT_ID,instruction));
}

static Opening setup(uint8_t hands,uint8_t posts,uint8_t bunker,unsigned cash)
{
    memset(&house,0,sizeof house);
    sim_init(0x51a7u);
    campaign_start(0x51a7u);
    R.ready=R.site[PIT_ID].owned=1;
    R.site[PIT_ID].timer=220;
    R.active=R.where=PIT_ID;
    R.home=R.posts[PIT_ID];
    R.site[PIT_ID].product=CINDER;
    R.cash=200;
    house.condition=WORKING;
    hours_crew_init(PIT_ID,0);
    HRS.crew[PIT_ID].bunker=bunker;
    hours_fuel_fetch(PIT_ID);

    mine_sim.cash=300;
    assert(hours_coal(mine_sim.seed,COAL_X,COAL_Y));
    assert(sim_build(SHAFT_X,WORLD_FIRST_LEVEL_Y,B_SINK)==P_OK);
    assert(sim_build(SHAFT_X-1u,COAL_Y,B_TUNNEL)==P_OK);
    assert(sim_build(COAL_X,COAL_Y,B_TUNNEL)==P_OK);
    assert(sim_build(SHAFT_X-1u,COAL_Y,B_LAMP)==P_OK);
    assert(sim_build(SHAFT_X-1u,COAL_Y,B_RAIL)==P_OK);
    assert(sim_build(COAL_X,COAL_Y,B_DRILL)==P_OK);
    assert(sim_build(5,WORLD_SURFACE_Y,B_TURRET)==P_OK);
    assert(mine_sim.machines[COAL_SLOT].x==COAL_X && mine_sim.machines[TOWER_SLOT].kind==B_TURRET);

    if (!(posts&ORE_POST)) assert(crew_order(HOURS_CREW_RELIEVE+ORE_SLOT)==OKAY);
    if (!hands) assert(crew_order(HOURS_CREW_DISCHARGE)==OKAY);
    for (uint8_t i=1;i<hands;++i) assert(crew_order(HOURS_CREW_HIRE)==OKAY);
    if (posts&COAL_POST) assert(crew_order(COAL_SLOT)==OKAY);
    if (posts&TOWER_POST) assert(crew_order(TOWER_SLOT)==OKAY);
    mine_sim.cash=cash;
    trial_set_pace();
    campaign_accounts(0);
    return (Opening){
        world_ore_remaining(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y),
        world_ore_remaining(COAL_X,COAL_Y)+bunker,cash,mine_sim.spent
    };
}

static void away(void)
{
    campaign_archive();
    R.active=HOME_PIT;
    R.where=CITY;
    R.home=R.posts[CITY];
}

static void shift(void)
{
    ++R.turn;
    campaign_industry();
}

static void cargo(LedgerCheck *q,uint8_t tier,uint8_t count)
{
    if (tier==HH_COAL_TIER) q->coal_cargo+=count;
    else q->ore_cargo+=count;
}

static LedgerCheck reconcile(Opening opening,uint8_t sacks_bought)
{
    uint8_t live=PIT_ID==R.active;
    if (live) hours_fuel_archive(PIT_ID);
    const SimState *s=live ? &mine_sim : &PIT(PIT_ID).sim;
    const HoursCrew *crew=&HRS.crew[PIT_ID];
    const Holding *h=&R.site[PIT_ID];
    uint8_t (*terrain)[WORLD_W]=live ? world_terrain_cells : PIT(PIT_ID).terrain;
    LedgerCheck q={
        .ore=terrain[WORLD_FIRST_LEVEL_Y+1u][WORLD_START_DRILL_X],
        .coal=terrain[COAL_Y+1u][COAL_X],
        .ore_cargo=s->machines[ORE_SLOT].ore,
        .coal_cargo=s->machines[COAL_SLOT].ore,
        .bunker=crew->bunker, .burned=crew->usage, .sold=s->sold,
        .revenue=s->revenue, .wages=s->wages_paid, .pit=s->cash,
        .house=R.receipts, .pending=h->bag+h->remitted, .debt=s->debt
    };
    for (uint8_t i=0;i<SIM_CART_COUNT;++i) cargo(&q,s->carts[i].tier,s->carts[i].load);
    cargo(&q,s->lift.tier,s->lift.load);
    assert(!s->crane_load || s->crane_tier!=HH_COAL_TIER);
    assert(!s->truck_load || s->truck_tier!=HH_COAL_TIER);
    q.ore_cargo+=s->crane_load+s->truck_load;
    assert(opening.ore==q.ore+q.ore_cargo+q.sold);
    assert(s->extracted==q.ore_cargo+q.sold);
    assert(opening.coal+sacks_bought==q.coal+q.coal_cargo+q.bunker+q.burned);
    assert(s->fuel_paid==0 && q.revenue==5u*q.sold);
    assert(opening.cash+q.revenue==q.pit+q.wages+(s->spent-opening.spent)+q.house+q.pending);
    return q;
}

static void print_ledger(const char *scenario,const char *clock,LedgerCheck q)
{
    printf("%s,%s,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u\n",
        scenario,clock,q.ore,q.coal,q.ore_cargo,q.coal_cargo,q.bunker,q.burned,
        q.sold,q.revenue,q.wages,q.pit,q.house,q.pending,q.debt);
}

static LedgerCheck clock_case(const char *name,uint8_t remote,uint8_t hands,uint8_t posts,uint8_t bunker)
{
    Opening opening=setup(hands,posts,bunker,40);
    LedgerCheck q=reconcile(opening,0);
    if (remote) {
        away();
        for (uint8_t i=0;i<3;++i) {
            shift();
            q=reconcile(opening,0);
        }
        assert(!PIT(PIT_ID).sim.tick);
        assert(q.wages==3u*hours_crew_pay(PIT_ID));
    } else {
        R.looking=1;
        for (unsigned i=0;i<192;++i) {
            sim_tick_with_services(1,1,1);
            q=reconcile(opening,0);
        }
        campaign_accounts(1);
        assert(mine_sim.tick==192 && q.wages==8u*hands);
    }
    assert((q.sold>0)==(!!(posts&ORE_POST) && bunker>0));
    assert((q.burned>0)==(posts!=0 && bunker>0));
    if (posts&COAL_POST && bunker) assert(q.coal+q.coal_cargo<opening.coal-bunker);
    else assert(q.coal+q.coal_cargo==opening.coal-bunker);
    print_ledger(name,remote ? "3 away shifts" : "192 command ticks",q);
    return q;
}

static void recovery(uint8_t remote,uint8_t hew)
{
    Opening opening=setup(2,ORE_POST|COAL_POST,0,40);
    if (remote) away();
    uint16_t house_cash=R.cash, expenses=R.expenses;
    uint8_t source=hew ? HH_FUEL_HAND : HH_FUEL_SMALL;
    uint8_t order=HH_FUEL_ARG(PIT_ID,source);
    uint8_t price=hours_fuel_price();
    assert(price>0);
    assert(hours_fuel_order(order)==OKAY);
    const uint8_t bought=hew ? 0u : 4u;
    assert(R.act_value==4u && R.act_cost==bought*price);
    assert(R.cash+bought*price==house_cash && R.expenses==expenses+bought*price);
    LedgerCheck refueled=reconcile(opening,bought);
    assert(refueled.bunker==4u && !refueled.burned && refueled.pit==40u);
    assert(refueled.coal==opening.coal-(hew ? 4u : 0u));
    LedgerCheck q=refueled;
    if (remote) {
        shift();
        q=reconcile(opening,bought);
    } else {
        R.looking=1;
        for (unsigned i=0;i<192;++i) {
            sim_tick_with_services(1,1,1);
            q=reconcile(opening,bought);
        }
    }
    print_ledger(hew ? "cold-hewn" : "cold-bought",remote ? "away restart" : "command restart",q);
    assert(q.burned && q.sold);
}

static void arrears(void)
{
    Opening opening=setup(2,ORE_POST|COAL_POST,8,1);
    R.looking=1;
    payroll_timer=1;
    sim_tick_with_services(1,1,1);
    assert(mine_sim.debt==7 && wages_owed==7 && mine_sim.cash==0 && mine_sim.wages_paid==1);
    LedgerCheck q=reconcile(opening,0);
    for (unsigned i=0;i<192 && mine_sim.debt;++i) {
        sim_tick_with_services(1,1,1);
        q=reconcile(opening,0);
    }
    assert(!mine_sim.debt && !wages_owed && q.sold && q.wages>=8);
    print_ledger("arrears-cleared-by-truck","command",q);

    opening=setup(2,ORE_POST|COAL_POST,8,1);
    away();
    shift();
    assert(PIT(PIT_ID).wages==2 && PIT(PIT_ID).sim.debt==2 && R.site[PIT_ID].fault==STRIKE);
    q=reconcile(opening,0);
    assert(q.wages==1 && !q.sold && !q.burned);
    for (uint8_t i=0;i<4;++i) shift();
    assert(PIT(PIT_ID).sim.debt==2 && PIT(PIT_ID).sim.wages_paid==1);
    print_ledger("arrears-stoppable","away",reconcile(opening,0));

    R.where=PIT_ID;
    R.home=R.posts[PIT_ID];
    uint16_t cash=R.cash;
    assert(campaign_manage(ACT_REPAIR,PIT_ID)==OKAY);
    assert(R.active==PIT_ID && R.cash+2u==cash && !mine_sim.debt && !wages_owed && !mine_sim.cash);
    opening.cash+=2;
    shift();
    assert(mine_sim.debt==3u && R.site[PIT_ID].fault==STRIKE && !mine_sim.sold);
    print_ledger("arrears-relapse","away without working cash",reconcile(opening,0));
    assert(campaign_manage(ACT_REPAIR,PIT_ID)==OKAY);
    assert(campaign_manage(ACT_DEPOSIT,PIT_ID)==OKAY);
    opening.cash+=27;
    assert(R.cash+29u==cash && mine_sim.cash==24);
    shift();
    q=reconcile(opening,0);
    assert(!mine_sim.debt && !R.site[PIT_ID].fault && q.sold && q.wages==9);
    print_ledger("arrears-cleared-and-funded","away",q);
}

static void defence(void)
{
    enum { VACANT, FUNDED, WARM, COLD, DEBT, SHORT, FAILED_BOILER, FAILED_TOWER, COVER_CASES };
    static const struct {
        uint8_t posted, tower_hp, boiler_hp, residual, bunker, debt, cash;
    } cover[COVER_CASES]={
        [VACANT]={0,14,16,0,8,0,40},
        [FUNDED]={1,14,16,0,8,0,3},
        [WARM]={1,14,16,9,0,0,40},
        [COLD]={1,14,16,0,0,0,40},
        [DEBT]={1,14,16,0,8,1,40},
        [SHORT]={1,14,16,0,8,0,2},
        [FAILED_BOILER]={1,14,0,0,8,0,40},
        [FAILED_TOWER]={1,0,16,0,8,0,40}
    };
    unsigned protected=0;
    for (uint8_t posted=0;posted<2;++posted) {
        setup(2,ORE_POST|(posted ? TOWER_POST : 0u),8,40);
        SimMachine *tower=&mine_sim.machines[TOWER_SLOT];
        SimEnemy *enemy=&mine_sim.enemies[0];
        *enemy=(SimEnemy){tower->x,tower->y,SIM_THREAT_FUNGUS,10,100,MINE_THREAT_ENTERING,0};
        for (uint8_t i=0;i<12;++i) sim_tick_with_services(1,1,1);
        assert(enemy->hp==(posted ? 8 : 10));
    }
    setup(2,ORE_POST,8,40);
    away();
    for (unsigned n=1;n<=256;++n) {
        uint8_t strength[COVER_CASES];
        for (uint8_t c=0;c<COVER_CASES;++c) {
            R.rng=n*40503u;
            Holding *h=&R.site[PIT_ID];
            SimState *sim=&PIT(PIT_ID).sim;
            HoursCrew *crew=&HRS.crew[PIT_ID];
            h->timer=1;
            h->fault=h->strength=h->last=0;
            sim->machines[0].hp=cover[c].boiler_hp;
            sim->machines[0].timer=cover[c].residual;
            sim->machines[TOWER_SLOT].hp=cover[c].tower_hp;
            sim->lift.hp=sim->lift.max_hp;
            sim->cash=cover[c].cash;
            sim->debt=cover[c].debt;
            crew->bunker=cover[c].bunker;
            crew->assigned[0]=(1u<<ORE_SLOT)|(cover[c].posted<<TOWER_SLOT);
            campaign_incident(PIT_ID);
            strength[c]=h->strength;
        }
        assert(strength[FUNDED]<=strength[VACANT] && strength[WARM]==strength[FUNDED]);
        for (uint8_t c=COLD;c<COVER_CASES;++c) {
            if (strength[c]!=strength[VACANT])
                fprintf(stderr,"Away guard case %u on draw %u changed severity from %u to %u.\n",
                        c,n,strength[VACANT],strength[c]);
            assert(strength[c]==strength[VACANT]);
        }
        if (strength[FUNDED]<strength[VACANT]) ++protected;
    }
    assert(protected>0);
    printf("defence,command enemy HP 10 vacant / 8 posted; away severity lower on %u of 256 matched draws"
           " with wages and steam available, including residual heat\n",protected);
}

int main(void)
{
    puts("scenario,clock,ore in seam,coal in seam,ore in freight,coal in freight,bunker,burned,"
         "sold,revenue,wages,pit cash,house receipts,pending receipts,debt");
    for (uint8_t remote=0;remote<2;++remote) {
        clock_case("one-post",remote,1,ORE_POST,8);
        clock_case("two-posts",remote,2,ORE_POST|COAL_POST,8);
        clock_case("one-post-three-spares",remote,4,ORE_POST,8);
        clock_case("vacant",remote,2,0,8);
        clock_case("cold",remote,2,ORE_POST|COAL_POST,0);
        recovery(remote,0);
        recovery(remote,1);
    }
    arrears();
    defence();
    return 0;
}
