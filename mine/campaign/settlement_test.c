/* Standalone campaign-host link, replacing campaign_test.c and country_test.c.
 * These runs use real drilling, freight, wages, advances and dispatches.
 * The fault fixtures set machinery, geology or the pit till directly. */
#include "album.h"
#include "game.h"
#include "ui.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
Album album;

static void launch(uint16_t seed,uint8_t note)
{
    sim_init(seed);
    house_reset();
    house_act(UI_A);
    for (unsigned n=0;n<H_FIRST_BREAK+16u && house.page==H_TOWN;++n) house_tick();
    assert(house.page==H_DISPATCH && !mine_sim.lift.hp);
    house_act(UI_A);
    if (note!=TITHES) house_act(UI_UP);
    if (note>=CLUB_NOTE) house_act(house.ward&1u ? UI_LEFT : UI_RIGHT);
    house_act(UI_A);
    if (note==GROWTH_NOTE) house_act(UI_DOWN);
    house_act(UI_A);
    assert(house.page==H_OFFER && house.offer==note);
    house_act(UI_A);
    house_act(UI_A);
    assert(house.page==H_FIELD && house.loan==note);
    assert(sim_repair(SHAFT_X,WORLD_SURFACE_Y)==P_OK);
    assert(R.ready && R.looking && R.site[0].owned);
}

static void order(uint8_t code,uint8_t arg)
{
    uint8_t r=campaign_act(code,arg);
    if (r) fprintf(stderr,"seed %04x command %u/%u result %u turn %u place %u cash %u fault %u\n",
                     R.seed,code,arg,r,R.turn,R.where,R.cash,R.site[R.active].fault);
    assert(r==OKAY);
}

static const SimState *pit(unsigned i)
{
    return i==R.active ? &mine_sim : &K[i].sim;
}

static unsigned sample(unsigned i)
{
    const Holding *h=R.site+i;
    return R.inventory[h->product]+h->cargo+(h->due ? h->letter.cargo : 0);
}

/* Include goods in the carts and money riding in the post. The rendered
 * pit's working copy is authoritative, even if its archive still exists.
 * Compare only across intervals without purchases or public works. */
typedef struct {
    unsigned ore[PITS], money;
} Stock;

static Stock audit(void)
{
    Stock a={{0},R.cash+house.paid};
    unsigned sold=0;
    for (unsigned i=0;i<PITS;++i) {
        const Holding *h=R.site+i;
        if (!h->owned) continue;
        const SimState *s=pit(i);
        unsigned load=s->lift.load+s->crane_load+s->truck_load;
        for (unsigned c=0;c<SIM_CART_COUNT;++c) load+=s->carts[c].load;
        for (unsigned d=0;d<s->machine_count;++d) {
            const SimMachine *m=s->machines+d;
            if (m->kind!=B_DRILL && m->kind!=B_HEAVY_DRILL) continue;
            unsigned n=i==R.active ? world_terrain_cells[m->y+1][m->x] :
                                     K[i].terrain[m->y+1][m->x];
            if (n<128u) a.ore[i]+=n;
            load+=m->ore;
        }
        assert(s->extracted==s->sold+load);
        a.ore[i]+=s->extracted;
        sold+=s->sold;
        assert(s->revenue==h->earned);
        a.money+=s->cash+h->bag+h->remitted+s->spent+s->fuel_paid+s->wages_paid;
        a.money-=s->revenue;
    }
    assert(sold==R.extracted);
    assert(R.cash+R.expenses==R.receipts);
    return a;
}

static void unchanged(Stock before)
{
    Stock after=audit();
    assert(after.money==before.money);
    for (unsigned i=0;i<PITS;++i) assert(before.ore[i]==after.ore[i]);
}

/* Every transfer time gets a fresh play. Let real trucks complete their
 * deliveries after returning to the field. No fixture forces a sale. */
static unsigned crossed[5];

static void handoff(uint8_t note,unsigned ticks)
{
    launch(0x51a7,note);
    house_enter();
    order(ACT_WITHDRAW,0);
    if (R.cash>=23u) order(ACT_LOCAL_BUILD,0);
    Stock start=audit();
    campaign_detail(0);
    for (unsigned n=0;n<ticks;++n) sim_tick();
    house_enter();
    unchanged(start);
    const SimState at=mine_sim;
    const Holding *h=R.site;
    unsigned samples=sample(0), paid=house.paid, spent=h->spent;
    unsigned units=campaign_yield(0)==2 ? 5 : 3;
    unsigned gross=units*sim_ore_price(1);
    unsigned fee=note==TITHES ? gross : gross>>(note==CLUB_NOTE ? 1 : 2);
    if (!house.balance) fee=0;
    else if (note!=TITHES && fee>house.balance) fee=house.balance;
    crossed[0]+=at.machines[2].ore!=0;
    crossed[1]+=at.carts[0].load!=0;
    crossed[2]+=at.lift.load!=0;
    crossed[3]+=at.crane_load!=0;
    crossed[4]+=at.truck_load!=0;
    assert(R.field_timer==ticks%FIELD_TICKS);
    order(ACT_WAIT,1);
    assert(!h->fault && h->known.units==units && h->known.gross==gross);
    assert(h->known.cost==fee+4 && h->spent==spent+fee+4);
    assert(mine_sim.sold==at.sold+units && mine_sim.revenue==at.revenue+gross);
    assert(mine_sim.wages_paid==at.wages_paid+2 && mine_sim.fuel_paid==at.fuel_paid+2);
    assert(house.paid==paid+fee && mine_sim.cash<=SHIFT_RESERVE);
    assert(sample(0)==samples+(fee==gross ? 0u : 1u+(units>=4u)));
    assert(mine_sim.tick==at.tick && R.field_timer==ticks%FIELD_TICKS);
    assert(!memcmp(at.carts,mine_sim.carts,sizeof at.carts));
    assert(!memcmp(&at.lift,&mine_sim.lift,sizeof at.lift));
    assert(!memcmp(at.machines,mine_sim.machines,sizeof at.machines));
    assert(at.crane_load==mine_sim.crane_load && at.truck_load==mine_sim.truck_load);
    unchanged(start);
    /* A zero-time round trip must never repeat a truck sale or a sample. */
    unsigned cash=R.cash;
    samples=sample(0);
    paid=house.paid;
    campaign_detail(0);
    house_enter();
    assert(R.cash==cash && sample(0)==samples && house.paid==paid);
    unchanged(start);
    campaign_detail(0);
    for (unsigned n=0;n<2u*FIELD_TICKS;++n) sim_tick();
    house_enter();
    assert(mine_sim.sold>at.sold+units);
    unchanged(start);
}

static SimMachine *machine(uint8_t x,uint8_t y)
{
    for (unsigned i=0;i<mine_sim.machine_count;++i) {
        SimMachine *m=mine_sim.machines+i;
        if (m->x==x && m->y==y) return m;
    }
    assert(0);
    return NULL;
}

static void gallery(void)
{
    launch(0x51a7,GROWTH_NOTE);
    house_enter();
    order(ACT_WITHDRAW,0);
    order(ACT_LOCAL_BUILD,0);
    assert(campaign_yield(0)==2);
}

/* Refit a real heavy rig so that its individual rate exceeds the base
 * freight allowance. Damaged, disconnected and dry neighbours must not
 * unlock extra capacity. Only the west face is a fault fixture. */
static void capacity(void)
{
    for (unsigned bad=0;bad<5;++bad) {
        gallery();
        order(ACT_WORK,0);
        order(ACT_WAIT,3);
        order(ACT_DEPOSIT,0);
        order(ACT_DEPOSIT,0);
        order(ACT_DEPOSIT,0);
        campaign_detail(0);
        assert(sim_research(SIM_HAULAGE)==P_OK);
        assert(sim_research(SIM_EXTRACTION)==P_OK);
        assert(sim_build(WORLD_BACKUP_DRILL_X,world_recovery_y(),B_HEAVY_DRILL)==P_OK);
        house_enter();
        SimMachine *west=machine(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y);
        uint8_t *vein=&world_terrain_cells[west->y+1][west->x];
        if (bad==1) west->hp=0;
        if (bad==2) west->connected=0;
        if (bad==3) *vein=0;
        if (bad==4) *vein=0x80;
        unsigned before=*vein;
        Stock start=audit();
        order(ACT_WAIT,1);
        assert(R.site[0].units==(bad ? 3u : 5u));
        assert(*vein==before-(bad ? 0u : 3u));
        unchanged(start);
        if (!bad) {
            order(ACT_UPGRADE,0);
            order(ACT_WAIT,1);
            assert(R.site[0].units==6);
        }
    }
    puts("PASS two working rigs carry 5 then 6 at grade one, lone heavy rig capped at 3");
}

enum Fixture { LIFT_DOWN, BOILER_DOWN, CRANE_DOWN, NO_CASH, NO_ROUTE };

static void stopped(enum Fixture failure)
{
    launch(0x51a7,GROWTH_NOTE);
    static const uint8_t expected[]={BELT,RAID,RAID,STRIKE,DRY};
    /* Fault fixtures. Force a real service bill on an empty till for
     * the strike so the cash, debt and wage accounts remain coherent. */
    if (failure==NO_CASH) {
        mine_sim.cash=0;
        for (unsigned n=0;n<64 && !mine_sim.debt;++n) sim_tick();
        assert(mine_sim.debt);
    } else if (failure==LIFT_DOWN) mine_sim.lift.hp=0;
    else if (failure==BOILER_DOWN) machine(WORLD_START_BOILER_X,WORLD_SURFACE_Y)->hp=0;
    else if (failure==NO_ROUTE) machine(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y)->connected=0;
    else machine(WORLD_START_CRANE_X,WORLD_SURFACE_Y)->hp=0;
    house_enter();
    Stock before=audit();
    unsigned paid=house.paid, receipts=R.receipts;
    order(ACT_WAIT,3);
    const Holding *h=R.site;
    assert(h->known.fault==expected[failure]);
    assert(!h->known.units && !h->known.gross && !h->earned);
    assert(!mine_sim.sold && !sample(0) && R.receipts==receipts);
    unchanged(before);
    if (failure==NO_ROUTE) {
        assert(campaign_act(ACT_REPAIR,0)==NO_DRILL);
        return;
    }
    for (unsigned n=0;n<4 && R.cash<20u;++n) order(ACT_WORK,0);
    unsigned bill=failure==NO_CASH ? mine_sim.debt : campaign_bill(0);
    unsigned cash=R.cash;
    order(ACT_REPAIR,0);
    assert(R.cash+bill==cash && !mine_sim.debt && !h->fault);
    assert(!mine_sim.sold && !sample(0) && house.paid==paid);
    order(ACT_WAIT,1);
    assert(h->known.units==3 && h->known.gross==15);
}

static void exhaustion(void)
{
    launch(0x51a7,REPAIR_NOTE);
    house_enter();
    for (unsigned step=0;step<32 && world_ore_remaining(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y)>3;++step) {
        if (R.site[0].fault) order(ACT_REPAIR,0);
        order(ACT_WAIT,1);
    }
    if (R.site[0].fault) order(ACT_REPAIR,0);
    /* The T32 accident leaves two units in the drill. Crew shifts draw
     * only from the seam, so one unit in the rock completes the last
     * three-unit truck in the first shift back under personal command. */
    assert(world_ore_remaining(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y)==1);
    assert(machine(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y)->ore==2);
    assert(mine_sim.extracted==47 && mine_sim.sold==45);
    campaign_detail(0);
    for (unsigned t=0;t<FIELD_TICKS;++t) sim_tick();
    const Holding *h=R.site;
    assert(!h->known.stock && h->known.units==3 && h->known.gross==15);
    assert(mine_sim.extracted==48 && mine_sim.sold==48);
    Stock before=audit();
    unsigned gross=h->earned, receipts=R.receipts, goods=sample(0);
    for (unsigned shift=0;shift<5;++shift) {
        for (unsigned t=0;t<FIELD_TICKS;++t) sim_tick();
        assert(h->known.tick==R.turn && !h->known.units && !h->known.gross && !h->known.cost);
        assert(h->earned==gross && R.receipts==receipts && sample(0)==goods);
        unchanged(before);
    }
    house_enter();
    order(ACT_WAIT,3);
    assert(h->known.fault==DRY && !h->known.gross && R.receipts==receipts && sample(0)==goods);
    unchanged(before);
    order(ACT_LOCAL_BUILD,0);
    assert(!h->fault);
    order(ACT_WAIT,1);
    assert(h->known.units==3 && h->known.gross==15 && sample(0)==goods+1u);
    puts("PASS exhausted seam, empty reports, dry stoppage and paid recovery gallery");
}

/* The second shipment leaves while the owner is on the train. The
 * rider must report exactly what was known at dispatch, even when the
 * lender elects to skip the inspection entirely. */
static void audit_mail(uint16_t seed,uint8_t verdict)
{
    launch(seed,GROWTH_NOTE);
    house_enter();
    if (verdict==AUDIT_CLEAR) {
        order(ACT_WITHDRAW,0);
        order(ACT_LOCAL_BUILD,0);
    }
    order(ACT_WAIT,1);
    const Holding *h=R.site;
    const Ledger first=h->known;
    Stock start=audit();
    order(ACT_TRAVEL,R.posts[CITY]);
    assert(house.sales==2 && h->due==1 && h->letter.audit==verdict);
    assert(!first.audit && !h->known.audit && h->known.balance==first.balance);
    unsigned cash=R.cash, post=h->bag, due=h->letter.balance;
    order(ACT_WAIT,1);
    assert(h->known.tick==2 && h->known.audit==verdict && h->known.balance==due);
    assert(R.cash==cash+post && house.balance<due);
    unchanged(start);
}

static void acquire(uint8_t id)
{
    for (unsigned n=0;n<20 && R.cash<campaign_price(id);++n) order(ACT_WORK,0);
    order(ACT_TRAVEL,R.posts[id]);
    order(ACT_BUY,id);
    assert(R.active==id && R.site[id].owned);
}

/* The near ledger is current. Remote revenue and samples remain either
 * in a dispatch or waiting for the next rider. Returning delivers both. */
static void enterprise(void)
{
    gallery();
    acquire(RED_PIT);
    acquire(DEEP_PIT);
    assert(campaign_count(N_PITS)==3);
    order(ACT_TRAVEL,R.posts[0]);
    if (R.site[0].fault) order(ACT_REPAIR,0);
    unsigned prior[PITS], samples[PITS];
    for (unsigned i=0;i<PITS;++i) {
        assert(!R.site[i].fault && R.site[i].timer>1);
        prior[i]=pit(i)->sold;
        samples[i]=sample(i);
    }
    Stock start=audit();
    order(ACT_WAIT,1);
    unchanged(start);
    for (unsigned i=0;i<PITS;++i) {
        unsigned units=i==HOME_PIT ? 5 : 3;
        assert(pit(i)->sold==prior[i]+units && R.site[i].gross==5*units);
        assert(sample(i)==samples[i]+1u+(i==HOME_PIT));
        if (i) assert(R.site[i].due && R.site[i].known.tick<R.turn);
        else assert(!R.site[i].due && R.site[i].known.tick==R.turn);
    }
    /* With the owner in the first pit the other two still produce. A
     * loaded cart at home will have to wait through the inspection tour. */
    campaign_detail(0);
    for (unsigned n=0;n<FIELD_TICKS;++n) sim_tick();
    house_enter();
    unchanged(start);
    assert(mine_sim.sold==prior[0]+5 && mine_sim.extracted>mine_sim.sold);
    assert(pit(1)->sold==prior[1]+6 && pit(2)->sold==prior[2]+6);
    const SimState live=mine_sim;
    for (unsigned trip=1;trip<=PITS;++trip) {
        unsigned id=trip%PITS;
        order(ACT_TRAVEL,R.posts[id]);
        assert(R.where==id && R.active==id);
        assert(!R.site[id].due && !R.site[id].bag && !R.site[id].remitted);
        assert(R.site[id].known.tick==R.turn && R.site[id].known.till==mine_sim.cash);
        unchanged(start);
        if (id) {
            unsigned cash=R.cash, goods=sample(id);
            campaign_detail(id);
            house_enter();
            assert(R.cash==cash && sample(id)==goods);
            unchanged(start);
        }
    }
    assert(mine_sim.tick==live.tick);
    assert(!memcmp(live.carts,mine_sim.carts,sizeof live.carts));
    assert(!memcmp(&live.lift,&mine_sim.lift,sizeof live.lift));
    campaign_detail(0);
    unsigned sales=mine_sim.sold;
    for (unsigned n=0;n<FIELD_TICKS;++n) sim_tick();
    house_enter();
    assert(mine_sim.sold>sales);
    unchanged(start);
    printf("PASS three pits sold 11 ore in one shift, delayed dividends and live cargo restored by shift %u\n",
           R.turn);
}

int main(void)
{
    for (uint8_t note=REPAIR_NOTE;note<=TITHES;++note)
        for (unsigned ticks=0;ticks<192;++ticks) handoff(note,ticks);
    for (unsigned i=0;i<5;++i) assert(crossed[i]);
    printf("PASS 768 handoffs over four notes, loaded drill/cart/lift/crane/truck %u/%u/%u/%u/%u\n",
           crossed[0],crossed[1],crossed[2],crossed[3],crossed[4]);
    capacity();
    for (enum Fixture f=LIFT_DOWN;f<=NO_ROUTE;++f) stopped(f);
    puts("PASS no earnings during lift, boiler, crane, arrears or route failures");
    exhaustion();
    audit_mail(0x51a7,AUDIT_CLEAR);
    audit_mail(0x51a7,AUDIT_CALLED);
    audit_mail(0x51a6,AUDIT_SKIPPED);
    puts("PASS clear, called and skipped audits arrive with the matching dividend");
    enterprise();
    return 0;
}
