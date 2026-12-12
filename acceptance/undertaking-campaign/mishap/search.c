/* Read-only opening audit. Link the normal campaign host model and use the
 * actual context-menu builder in this translation unit. No cartridge is built. */
#ifdef NDEBUG
#error "The replay requires assertions"
#endif
#include <assert.h>
#include <stdio.h>
#include "album.h"
#include "ui.c"

Album album;

enum { LIMIT=20, CLASSES=4, OPTIONS=256, X=SHAFT_X, Y=WORLD_SURFACE_Y };
typedef struct { uint8_t x,y,id,cost; } Purchase;

static Purchase path[LIMIT/2];
static unsigned seed[CLASSES], population[CLASSES], prefixes[CLASSES], drills[CLASSES];
static unsigned depth, delayed, charges[LIMIT+1], sectors[3], signs[5], by_kind[B_COUNT+SIM_RESEARCH_COUNT];
static unsigned cash_seen[5][80], length[LIMIT+1], witnesses, late_orders, armour, closest=99;
static Purchase sample[LIMIT+1][LIMIT/2];

/* Only the yard, excavated levels and next shaft cell can have paid choices.
 * Include both ways of ordering the same shaft cut. The menu may offer a
 * repair at a closed lift. It ends the search and is verified separately. */
static unsigned choices(Purchase *out)
{
    unsigned n=0;
    assert(world_ore_remaining(7,8)>=46);
    if (sim_investment_cash()<2) return 0; /* All non-repair buys cost at least $2. */
    for (ui.y=Y;ui.y<=world_shaft_bottom()+1;++ui.y) {
        if (ui.y>Y && ui.y<8) continue;
        for (ui.x=0;ui.x<WORLD_W;++ui.x) {
            site_palette();
            for (unsigned a=0;a<site_count+build_count;++a) {
                Order o=a<site_count ? site_orders[a] : build_orders[a-site_count];
                if (o.reason || o.id==ORDER_BUILD || o.id==ORDER_INFO || o.id==ORDER_HOUSE) continue;
                if (o.id==ORDER_REPAIR) {
                    assert(house.loan && is_lift() && o.cost==12);
                    continue;
                }
                assert(o.id<B_COUNT && o.cost>=2 && o.cost<=sim_investment_cash());
                assert(o.id!=B_ARMOURED_LIFT && !sim_build_uses_recovery_cash(ui.x,ui.y,o.id));
                assert(n<OPTIONS);
                out[n++]=(Purchase){ui.x,ui.y,o.id,o.cost};
            }
        }
    }
    for (unsigned i=0;i<SIM_RESEARCH_COUNT;++i) if (sim_research_reason(i)==P_OK) {
        assert(n<OPTIONS);
        out[n++]=(Purchase){0,0,B_COUNT+i,sim_research_cost(i)};
    }
    return n;
}

static void buy(Purchase order)
{
    unsigned till=mine_sim.cash;
    unsigned result=order.id<B_COUNT ? sim_build(order.x,order.y,order.id) :
        sim_research(order.id-B_COUNT);
    assert(result==P_OK && mine_sim.cash+order.cost==till && mine_sim.cash>=SIM_CASH_RESERVE);
}

static void begin(unsigned key)
{
    sim_init(seed[key]);
    house_reset();
    house_act(UI_B);
    assert(house.page==H_FIELD && !R.ready && mine_sim.cash==44);
}

static void ride(void)
{
    assert(house.page==H_FIELD);
    house_enter();
    house_act(UI_A);
    assert(house.page==H_TOWN && house.site==DEPOT);
}

static void home(void)
{
    house_act(UI_A);
    assert(house.page==H_RETURN);
    house_act(UI_A);
    assert(house.page==H_FIELD);
}

static void fund(unsigned note)
{
    unsigned before=mine_sim.cash, drum=house.drum;
    assert(!house.loan && house.condition==NEWS_RECEIVED && drum);
    if (house.page==H_FIELD) ride();
    if (note!=TITHES) house_act(UI_UP);
    if (note>=CLUB_NOTE) house_act(house.ward&1u ? UI_LEFT : UI_RIGHT);
    house_act(UI_A);
    if (note==GROWTH_NOTE) house_act(UI_DOWN);
    house_act(UI_A);
    assert(house.page==H_OFFER && house.offer==note);
    house_act(UI_A);
    assert(house.page==H_SIGNED && house.loan==note && house.balance==house_due(note));
    house_act(UI_A);
    assert(house.page==H_FIELD && !house.drum && !R.ready && !mine_sim.lift.hp);
    assert(mine_sim.cash+drum==before+house_principal(note));
}

static void closed(unsigned drum)
{
    assert(house.page==H_FIELD || house.page==H_TOWN);
    assert(!R.ready && !mine_sim.lift.hp && !mine_sim.debt && !mine_sim.wave);
    assert(!mine_sim.revenue && !mine_sim.sold && !mine_sim.salvage && !mine_sim.wages_paid);
    assert(mine_sim.fuel_paid==2 && !mine_sim.crew && !mine_sim.power);
    assert(!mine_sim.truck_load && !mine_sim.lift.load && !mine_sim.crane_load);
    assert(world_ore_remaining(7,8)==46 && world_ore_remaining(12,world_recovery_y()));
    for (unsigned i=0;i<mine_sim.machine_count;++i) {
        const SimMachine *m=mine_sim.machines+i;
        assert(m->hp==m->max_hp && sim_repair_reason(m->x,m->y)!=P_OK);
        assert(sim_retire_drill_reason(m->x,m->y)!=P_OK);
    }
    assert(house.drum==drum && sim_repair_cost(X,Y)==drum+12);
    assert(sim_build(X,Y,B_ARMOURED_LIFT)!=P_OK);
    if (drum) {
        assert(!house.loan && !sim_repair_uses_credit(X,Y));
        assert(sim_repair(X,Y)==P_FUNDS);
    } else assert(house.loan && sim_repair_reason(X,Y)==P_OK && mine_sim.cash>=24);
    SimState before;
    memcpy(&before,&mine_sim,sizeof before);
    if (house.page==H_TOWN) house_tick();
    else sim_tick();
    assert(!memcmp(&before,&mine_sim,sizeof before));
}

static void finish(unsigned note)
{
    unsigned cash=mine_sim.cash;
    closed(0);
    assert(sim_repair(X,Y)==P_OK && house.loan==note && R.ready && mine_sim.lift.hp==20);
    assert(mine_sim.cash+12==cash && !mine_sim.debt);
}

/* Replay each prefix immediately. For orders affordable after coal, also
 * insert every purchase at a later time, visiting town on every tick.
 * This exercises late installation, not just a different order of clauses. */
static void wreck(unsigned key,unsigned n,unsigned spend,unsigned later)
{
    if (later) {
        begin(key);
        ++delayed;
    }
    unsigned index=0;
    for (unsigned tick=1;tick<=32;++tick) {
        if (later) {
            if (index<n && tick==2+index*30/n) { buy(path[index]); ++index; }
            ride();
            house_tick();
            if (tick!=32) home();
        } else sim_tick();
        assert(mine_sim.tick==tick && !mine_sim.sold && !mine_sim.debt);
    }
    assert(index==(later ? n : 0));
    assert(house.incident==32 && mine_sim.cash==42-spend && mine_sim.spent==spend);
    if (later) {
        assert(house.page==H_TOWN && house.book.lift==20);
        while (house.page==H_TOWN && mine_sim.tick<49) house_tick();
        assert(house.page==H_DISPATCH && house.report==32+house.delay);
        house_act(UI_A);
    } else {
        assert(house.page==H_AT_MINE && house.report==32);
        house_act(UI_B);
        assert(world_recovery_y()>=8 && world_recovery_y()<=10);
        ++sectors[world_recovery_y()-8];
        if (mine_sim.extracted==4) ++drills[key];
    }
    assert(mine_sim.extracted==2 || mine_sim.extracted==4);
    unsigned drum=42+(20-spend)/2;
    assert(drum+12>mine_sim.cash);
    closed(drum);
    unsigned note=1+(prefixes[key]+key+later)%4;
    fund(note);
    ++signs[note];
    /* Buy the prerequisites in the cheapest order even if the player
     * bought Haulage before the invoice was set. */
    if (!(mine_sim.tech&TECH_FAST_CART)) sim_research(SIM_HAULAGE);
    if (sim_research(SIM_ARMOUR)==P_OK) {
        ++armour;
        unsigned gap=sim_build_price(X,Y,B_ARMOURED_LIFT)-sim_investment_cash();
        assert(gap>=5 && sim_build(X,Y,B_ARMOURED_LIFT)==P_FUNDS);
        if (gap<closest) closest=gap;
    }
    finish(note);
}

static void walk(unsigned key,unsigned n)
{
    Purchase options[OPTIONS];
    begin(key);
    for (unsigned i=0;i<n;++i) buy(path[i]);
    unsigned spend=mine_sim.spent;
    assert(spend<=LIMIT);
    ++prefixes[key];
    ++charges[spend];
    /* Save a short way to each quote with one $2 cut still available. */
    if (!key && !world_is_gallery_pad(12,8) && (!length[spend] || n<length[spend])) {
        length[spend]=n;
        memcpy(sample[spend],path,n*sizeof(Purchase));
    }
    if (n>depth) depth=n;
    unsigned count=choices(options);
    wreck(key,n,spend,0);
    if (spend<=18) {
        wreck(key,n,spend,1);
        /* Move the whole order list after the incident, before signing.
         * The supplier's original price must not drop. */
        begin(key);
        for (unsigned i=0;i<32;++i) sim_tick();
        house_act(UI_B);
        for (unsigned i=0;i<n;++i) buy(path[i]);
        assert(mine_sim.cash==42-spend);
        closed(52);
        fund(REPAIR_NOTE);
        finish(REPAIR_NOTE);
        ++late_orders;
    }
    for (unsigned i=0;i<count;++i) {
        assert(n<LIMIT/2);
        ++by_kind[options[i].id];
        path[n]=options[i];
        walk(key,n+1);
    }
}

/* A cash witness for each ordered pair of incident till and pre-fit till.
 * Try expensive options first, reserving at least $2 for the last order.
 * One actual route per total suffices. This is not a search of all later
 * pit layouts. A split after the snap cannot increase the invoice. */
static void witness(unsigned spent,unsigned note,unsigned additional)
{
    begin(0);
    for (unsigned i=0;i<length[spent];++i) buy(sample[spent][i]);
    for (unsigned i=0;i<32;++i) sim_tick();
    house_act(UI_B);
    assert(house.drum==42+(20-spent)/2);
    fund(note);
    unsigned total=mine_sim.cash;
    for (unsigned left=additional;left;) {
        Purchase options[OPTIONS], best={0};
        unsigned count=choices(options);
        for (unsigned i=0;i<count;++i) {
            Purchase p=options[i];
            if (p.cost<=left && left-p.cost!=1 && p.cost>best.cost) best=p;
        }
        if (!best.cost) fprintf(stderr,"no witness for spend %u, loan %u, extra %u, rest %u\n",
                                spent,note,additional,left);
        assert(best.cost);
        buy(best);
        left-=best.cost;
    }
    assert(mine_sim.cash+additional==total);
    assert(mine_sim.cash<80);
    ++cash_seen[note][mine_sim.cash];
    ++witnesses;
    finish(note);
}

static void cash_ranges(void)
{
    for (unsigned s=0;s<=20;++s) if (s!=1) {
        assert(charges[s] && (!s || length[s]));
        for (unsigned note=1;note<=4;++note) {
            unsigned cash=42-s+house_principal(note)-(42+(20-s)/2);
            assert(cash>=SIM_CASH_RESERVE && cash<80);
            for (unsigned i=0;i<=cash-SIM_CASH_RESERVE;++i)
                if (i!=1) witness(s,note,i);
        }
    }
    for (unsigned note=1;note<=4;++note)
        for (unsigned c=0;c<80;++c)
            assert(!!cash_seen[note][c]==(c>=24 && c<=house_principal(note)-10));
}

static void report(void)
{
    unsigned plans=0, printed=0;
    printf("{\n  \"seed_groups\": [\n");
    for (unsigned k=0;k<CLASSES;++k) {
        plans+=prefixes[k];
        printf("    {\"ore_x6\":%u,\"ore_x8\":%u,\"seeds\":%u,\"representative\":\"%04X\","
               "\"prefixes\":%u,\"four_ore\":%u}%s\n",k&1,k>>1,population[k],seed[k],
               prefixes[k],drills[k],k==3 ? "" : ",");
    }
    printf("  ],\n  \"prefixes\":%u, \"longest_prefix\":%u,\n  \"last_order\":{",plans,depth);
    for (unsigned i=1;i<B_COUNT+SIM_RESEARCH_COUNT;++i) if (by_kind[i]) {
        const char *label=i<B_COUNT ? building_labels[i] : research_labels[i-B_COUNT];
        printf("%s\"%s\":%u",printed++ ? "," : "",label,by_kind[i]);
    }
    printf("},\n  \"recovery_row\":{\"8\":%u,\"9\":%u,\"10\":%u},\n",sectors[0],sectors[1],sectors[2]);
    printf("  \"incident\":[\n");
    for (unsigned i=0;i<=LIMIT;++i) if (charges[i]) {
        unsigned drum=42+(20-i)/2;
        printf("    {\"spend\":%u,\"prefixes\":%u,\"till\":%u,\"drum\":%u,\"with_fit\":%u}%s\n",
               i,charges[i],42-i,drum,drum+12,i==LIMIT ? "" : ",");
    }
    printf("  ],\n  \"rides_per_delayed_route\":32, \"delayed_routes\":%u,"
           " \"post_incident_lists\":%u,\n",delayed,late_orders);
    printf("  \"armour_probes_by_loan\":{\"repair\":%u,\"growth\":%u,\"club\":%u,\"tithe\":%u},\n"
           "  \"armour_researched\":%u, \"smallest_armoured_lift_shortfall\":%u,\n",
           signs[1],signs[2],signs[3],signs[4],armour,closest);
    printf("  \"incident_loan_prefit_cash_witnesses\":%u,\n"
           "  \"cash_before_fit\":{\"repair\":[24,54],\"growth\":[24,70],\"club\":[24,78],\"tithe\":[24,70]},\n"
           "  \"minimum_cash_after_fit\":12\n}\n",witnesses);
}

int main(void)
{
    for (unsigned i=0;i<65536;++i) {
        sim_init(i);
        unsigned k=!!world_ore_remaining(6,8)+2*!!world_ore_remaining(8,8);
        if (!population[k]) seed[k]=i;
        ++population[k];
        assert(world_ore_remaining(7,8)==48 && !world_ore_remaining(9,8));
        assert(!world_ore_remaining(11,8));
        for (unsigned x=6;x<=8;x+=2)
            assert(!world_ore_remaining(x,8) || (world_ore_tier(x,8)==1 && world_ore_remaining(x,8)>=32));
    }
    for (unsigned k=0;k<CLASSES;++k) {
        walk(k,0);
        fprintf(stderr,"class %u prefixes %u with four ore %u\n",k,prefixes[k],drills[k]);
    }
    cash_ranges();
    assert(closest==5 && !charges[1] && late_orders==delayed);
    report();
    return 0;
}
