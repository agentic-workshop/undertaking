/* ONO-101. The sweep uses House controls, mine orders and field/town
 * ticks. The independent windfall guard below deliberately bypasses freight. */
enum { AT_PIT, IN_TOWN, SHORT_VISITS, HOME_AT_31, FIRST_ROUTES, WRECK_TICK=32 };

/* Every attainable starting outlay. There is no $1 construction order.
 * $20 spends the full surplus on a second surface crane and a shaft cut. */
static void initial_outlay(unsigned n)
{
    assert(n!=1 && n<=20);
    if (n==9) {
        assert(sim_build(11,8,B_TUNNEL)==P_OK);
        assert(sim_build(11,8,B_LAMP)==P_OK);
        assert(sim_build(11,8,B_RAIL)==P_OK);
        return;
    }
    if (n&1) { assert(sim_build(9,8,B_LAMP)==P_OK); n-=3; }
    if (n>=12) { assert(sim_build(9,4,B_CRANE)==P_OK); n-=12; }
    if (n>=8) { assert(sim_build(SHAFT_X,8,B_SINK)==P_OK); n-=8; }
    if (n==6) {
        assert(sim_build(7,8,B_LAMP)==P_OK);
        assert(sim_build(9,8,B_LAMP)==P_OK);
    } else {
        if (n>=2) assert(sim_build(11,8,B_TUNNEL)==P_OK);
        if (n>=4) assert(sim_build(12,8,B_TUNNEL)==P_OK);
    }
}

static void ride_out(void)
{
    assert(house.page==H_FIELD);
    house_enter();
    house_act(UI_A);
    assert(house.page==H_TOWN && house.site==DEPOT);
}

static void ride_home(void)
{
    house_act(UI_A);
    assert(house.page==H_RETURN);
    house_act(UI_A);
    assert(house.page==H_FIELD);
}

static void first_wreck(unsigned route,unsigned spend)
{
    if (route==IN_TOWN && !spend) house_act(UI_A);
    else {
        house_act(UI_B);
        initial_outlay(spend);
        if (route!=AT_PIT) ride_out();
    }
    assert(mine_sim.cash==44u-spend && !mine_sim.debt && !house.loan);
    for (unsigned t=1;t<=WRECK_TICK;++t) {
        if (house.page==H_TOWN) house_tick();
        else { assert(house.page==H_FIELD); sim_tick(); }
        assert(mine_sim.tick==t && !mine_sim.sold && !mine_sim.salvage && !R.ready);
        if (t==WRECK_TICK) break;
        assert(mine_sim.lift.hp && !house.drum);
        if (route==SHORT_VISITS && !(t&1)) { ride_home(); ride_out(); }
        if (route==HOME_AT_31 && t==31) ride_home();
    }
    assert(house.incident==WRECK_TICK && !mine_sim.lift.hp && !mine_sim.debt);
    assert(mine_sim.cash==42u-spend && mine_sim.fuel_paid==2 && !mine_sim.wages_paid);
    assert(mine_sim.extracted==2 && !mine_sim.truck_load && !mine_sim.crane_load);
    assert(!mine_sim.lift.load && !mine_sim.revenue && !mine_sim.wave);
    assert(!mine_sim.crew && !mine_sim.power && !mine_sim.powered && !mine_sim.demand);
    for (unsigned i=0;i<mine_sim.machine_count;++i) {
        const SimMachine *m=&mine_sim.machines[i];
        assert(!m->powered);
        if (m->kind==B_DRILL || m->kind==B_HEAVY_DRILL) assert(m->phase==MINE_DRILL_BLOCKED);
    }
    if (route==IN_TOWN || route==SHORT_VISITS) {
        assert(house.condition==CABLE_SNAPPED && house.book.lift && house.delay>=9 && house.delay<=16);
        for (unsigned d=0;d<house.delay;++d) {
            assert(house.page==H_TOWN && house.book.lift);
            house_tick();
        }
        assert(house.page==H_DISPATCH && !house.book.lift);
        assert(house.report-house.incident==house.delay);
        house_act(UI_A);
    } else {
        assert(house.page==H_AT_MINE && house.report==house.incident);
        house_act(UI_B);
    }
    assert(house.condition==NEWS_RECEIVED && !house.loan && !R.ready);
    assert(!house.book.lift && house.book.till==mine_sim.cash);
}

/* The old partial cart kept charging wages until the service line could
 * not cover fitting. Exercise that delay both before and after signing. */
static void idle_wreck(unsigned wait)
{
    SimState before;
    memcpy(&before,&mine_sim,sizeof before);
    assert(campaign_act(ACT_WORK,0)==CLOSED && campaign_act(ACT_CREDIT,1)==CLOSED);
    assert(campaign_act(ACT_WITHDRAW,0)==CLOSED && campaign_save()==CANNOT_SAVE);
    assert(sim_retire_drill(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y)!=P_OK);
    assert(sim_build(SHAFT_X,WORLD_SURFACE_Y,B_ARMOURED_LIFT)!=P_OK);
    for (unsigned i=0;i<wait;++i) {
        if (house.page==H_TOWN) house_tick();
        else { assert(house.page==H_FIELD); sim_tick(); }
    }
    assert(!memcmp(&before,&mine_sim,sizeof before));
    assert(house.condition==NEWS_RECEIVED && !R.ready);
}

static void sign_founder(unsigned note)
{
    if (house.page==H_FIELD) ride_out();
    assert(house.page==H_TOWN && house.site==DEPOT);
    if (note!=TITHES) house_act(UI_UP);
    if (note>=CLUB_NOTE) house_act(house.ward&1u ? UI_LEFT : UI_RIGHT);
    house_act(UI_A);
    if (note==GROWTH_NOTE) house_act(UI_DOWN);
    house_act(UI_A);
    assert(house.page==H_OFFER && house.offer==note && !house.loan);
    house_act(UI_A);
    assert(house.page==H_SIGNED && house.loan==note && !house.drum);
    house_act(UI_A);
    assert(house.page==H_FIELD && !R.ready && house.balance==house_due(note));
}

static unsigned founding(uint16_t seed,unsigned route,unsigned spend,unsigned note,unsigned wait)
{
    sim_init(seed);
    house_reset();
    assert(mine_sim.cash==44 && sim_credit_available()==48);
    assert(world_ore_remaining(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y)==48);
    assert(sim_retire_drill_value(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y)==6);
    assert(sim_retire_drill(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y)==P_ORE_REMAINS);
    first_wreck(route,spend);
    static const unsigned principal[]={0,64,80,88,80};
    unsigned till=mine_sim.cash, drum=house.drum, advance=principal[note];
    assert(house_principal(note)==advance);
    unsigned bill=sim_repair_cost(SHAFT_X,WORLD_SURFACE_Y);
    assert(drum==42+(till-22)/2);
    assert(bill==drum+12 && bill>till && !sim_repair_uses_credit(SHAFT_X,WORLD_SURFACE_Y));
    assert(sim_repair(SHAFT_X,WORLD_SURFACE_Y)!=P_OK);
    idle_wreck(wait);
    sign_founder(note);
    assert(mine_sim.cash+drum==till+advance && mine_sim.spent==spend+drum);
    assert(sim_repair_cost(SHAFT_X,WORLD_SURFACE_Y)==12);
    idle_wreck(wait);
    assert(sim_repair(SHAFT_X,WORLD_SURFACE_Y)==P_OK);
    assert(house.condition==WORKING && R.ready && R.looking && house.loan==note);
    assert(sim_repair(SHAFT_X,WORLD_SURFACE_Y)!=P_OK);
    assert(mine_sim.cash+bill==till+advance && mine_sim.spent==spend+bill);
    assert(!mine_sim.debt && !mine_sim.sold && !mine_sim.salvage);
    unsigned surplus=sim_investment_cash();
    house_enter();
    assert(campaign_act(ACT_WITHDRAW,0)==(surplus ? OKAY : NO_TRANSFER));
    assert(R.cash==surplus && surplus==till+advance-bill-SIM_CASH_RESERVE);
    order(ACT_WORK,0);
    assert(R.turn==1 && R.cash>=surplus+6);
    return surplus;
}

/* A separate counterfactual checks the contract gate independent of price.
 * Post two full trucks directly to the till after the wreck, bypassing freight.
 * This is not an attainable opening or part of the economic sample. */
static void unexpected_payment(void)
{
    sim_init(0x51a7);
    house_reset();
    first_wreck(AT_PIT,0);
    sim_record_sale(SIM_TRUCK_CAPACITY,1);
    sim_record_sale(SIM_TRUCK_CAPACITY,3);
    assert(sim_research(SIM_HAULAGE)==P_OK && sim_research(SIM_ARMOUR)==P_OK);
    unsigned cash=mine_sim.cash;
    assert(cash>sim_repair_cost(SHAFT_X,WORLD_SURFACE_Y));
    assert(sim_repair(SHAFT_X,WORLD_SURFACE_Y)!=P_OK);
    assert(sim_investment_cash()>=sim_build_price(SHAFT_X,WORLD_SURFACE_Y,B_ARMOURED_LIFT));
    assert(sim_build(SHAFT_X,WORLD_SURFACE_Y,B_ARMOURED_LIFT)==P_FUNDS);
    assert(mine_sim.cash==cash && !house.loan && !R.ready && !mine_sim.lift.hp);
}

/* Spending after the wreck does not recalculate the emergency quote.
 * Even a pit below the normal reserve can get a gang shift after fitting. */
static void spend_while_closed(void)
{
    sim_init(0x51a7);
    house_reset();
    first_wreck(AT_PIT,0);
    assert(sim_research(SIM_HAULAGE)==P_OK && mine_sim.cash==24);
    assert(house.drum==52 && sim_repair_cost(SHAFT_X,WORLD_SURFACE_Y)==64);
    sign_founder(REPAIR_NOTE);
    ride_out();
    house_act(UI_UP);
    house_act(UI_A);
    assert(house.page==H_ENCOUNTER); /* No second advance while awaiting fitting. */
    house_act(UI_B);
    house_act(UI_B);
    ride_home();
    assert(mine_sim.cash==36 && sim_build(9,4,B_CRANE)==P_OK);
    assert(mine_sim.cash==24 && !sim_investment_cash());
    idle_wreck(4096);
    assert(sim_repair(SHAFT_X,WORLD_SURFACE_Y)==P_OK && mine_sim.cash==12);
    house_enter();
    assert(campaign_act(ACT_WITHDRAW,0)==NO_TRANSFER);
    order(ACT_WORK,0);
    assert(R.cash>=6);
}

static int opening_test(void)
{
    unexpected_payment();
    spend_while_closed();
    /* Every seed sees all four routes at both spending limits. Rotate
     * notes so no route depends on any one lender. */
    unsigned draws[NOTES][2]={0};
    for (unsigned seed=0;seed<SEEDS;++seed) for (unsigned k=0;k<2;++k) {
        for (unsigned n=0;n<NOTES;++n) {
            unsigned route=(seed+n+k)%FIRST_ROUTES;
            unsigned v=founding(seed,route,20*k,n+1,1);
            if (!seed) draws[n][k]=v;
            assert(draws[n][k]==v);
        }
    }
    unsigned stress=0;
    for (unsigned spend=0;spend<=20;++spend) if (spend!=1) {
        for (unsigned note=1;note<=NOTES;++note) for (unsigned route=0;route<FIRST_ROUTES;++route) {
            founding(0x51a7,route,spend,note,4096);
            ++stress;
        }
    }
    printf("{\"seeds\":%u,\"openings\":%u,\"wreck_tick\":%u,"
           "\"routes\":[\"field\",\"town\",\"two_tick_visits\",\"home_at_31\"],"
           "\"till_after_fuel\":[42,22],\"drum\":[52,42],\"fitting\":12,\"unfunded_reopens\":0,"
           "\"windfall_requires_note\":true,\"minimum_cash_after_extra_orders\":12,"
           "\"long_wait_openings\":%u,\"ticks_each_side_of_signing\":4096,\"drawable\":{",
           SEEDS,SEEDS*NOTES*2,WRECK_TICK,stress);
    for (unsigned i=0;i<NOTES;++i)
        printf("%s\"%s\":[%u,%u]",i ? "," : "",terms[i+1],draws[i][0],draws[i][1]);
    puts("}}");
    return 0;
}
