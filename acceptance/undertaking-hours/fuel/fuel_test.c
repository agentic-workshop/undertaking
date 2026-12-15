#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "album.h"
#include "face.h"
#include "hours/engineering.h"
#include "hours/fuel.h"
#include "hours/workers.h"

/* The lens and bank copies are flat on this host. City time and attacks
 * are held so the fuel and freight meters can be reconciled per tick. */
Realm realm;
Claim claims[PITS];
Album album;

static unsigned widest;

uint8_t campaign_bank(uint8_t bank,uint8_t mirror) { (void)bank; (void)mirror; return BOOK_BANK; }
void campaign_ready(void) {}
void campaign_tick(void) {}
uint8_t campaign_sale(uint8_t gross) { (void)gross; return 1; }
void sim_combat_init(uint16_t seed) { (void)seed; }
void sim_combat_remove_machine(uint8_t index) { (void)index; }
void sim_threat_tick(void) {}
uint8_t sim_defence_wants_power(const SimMachine *m) { (void)m; return 0; }
void sim_defence_reset(SimMachine *m) { (void)m; }
void sim_defence_tick(SimMachine *m) { (void)m; }
uint8_t rail_city(uint8_t id) { (void)id; return 0; }
void campaign_report(uint8_t id,uint8_t forced) { (void)id; (void)forced; }
void campaign_deliver(uint8_t id) { (void)id; assert(!"unexpected delivery"); }
void campaign_dispatch(uint8_t id,uint8_t event,uint8_t cost) { (void)id; (void)event; (void)cost; }
void campaign_accounts(uint8_t mode) { (void)mode; }

enum { COAL_X=SHAFT_X-2u, COAL_Y=WORLD_FIRST_LEVEL_Y+WORLD_SINK_STEP };

static void check_rows(void)
{
    assert(!U.invalid && U.choices<=12u);
    for (uint8_t row=0;row<18u;++row) {
        unsigned pixels=0;
        const char *text=U.line[row];
        while (*text) {
            if (!strncmp(text,"[i]",3u)) {
                pixels+=8u;
                text+=3u;
            } else {
                unsigned c=(unsigned char)*text++;
                assert(c>=32u && c<32u+sizeof advance);
                pixels+=advance[c-32u];
            }
        }
        assert(pixels<=(U.style[row]==4u ? 138u : 150u));
        if (pixels>widest) widest=pixels;
    }
}

static SimMachine *machine(uint8_t x,uint8_t y)
{
    for (uint8_t i=0;i<mine_sim.machine_count;++i) {
        SimMachine *m=&mine_sim.machines[i];
        if (m->x==x && m->y==y) return m;
    }
    assert(!"machine missing");
    return NULL;
}

static void post(const SimMachine *m,uint8_t available)
{
    uint8_t slot=(uint8_t)(m-mine_sim.machines);
    uint8_t mask=(uint8_t)(1u<<(slot&7u));
    HoursCrew *crew=&HRS.crew[HOME_PIT];
    if (available) crew->assigned[slot>>3]|=mask;
    else crew->assigned[slot>>3]&=~mask;
    hours_crew_fetch(HOME_PIT);
}

static void set_bunker(uint8_t count)
{
    HRS.crew[HOME_PIT].bunker=count;
    HRS.crew[HOME_PIT].usage=0;
    hours_fuel_fetch(HOME_PIT);
}

static void opening(void)
{
    hours_crew_bootstrap();
    sim_init(0x51a7u);
    hours_fuel_init(HOME_PIT);
    hours_fuel_fetch(HOME_PIT);
    for (uint8_t i=0;i<H_FIRST_BREAK;++i) sim_tick();
    assert(house.condition==NEWS_RECEIVED && house.incident==H_FIRST_BREAK);
    assert(mine_sim.fuel_paid==2u && !mine_sim.sold && hours_fuel_stock()==HH_OPENING_COAL);
    /* Stand in for the signed fitting. The accidental stop itself is real. */
    house.condition=WORKING;
    mine_sim.lift.hp=mine_sim.lift.max_hp;
    R.ready=R.site[HOME_PIT].owned=1;
    hours_crew_init(HOME_PIT,0);
    for (uint16_t i=0;i<256u && !mine_sim.sold;++i) sim_tick();
    assert(mine_sim.sold && hours_fuel_stock()>0 && mine_sim.fuel_paid==2u);
    printf("Prelude snapped at tick %u for $2. First sale at tick %u with %u sacks left.\n",
           H_FIRST_BREAK,mine_sim.tick,hours_fuel_stock());
}

static void buy_restart(void)
{
    SimMachine *boiler=machine(WORLD_START_BOILER_X,WORLD_SURFACE_Y);
    SimMachine *drill=machine(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y);
    uint8_t buy=HH_FUEL_ARG(HOME_PIT,HH_FUEL_SMALL);
    boiler->timer=0;
    set_bunker(1);
    for (uint8_t i=0;i<40u;++i) sim_tick();
    assert(!hours_fuel_stock() && !boiler->timer && !mine_sim.powered);
    hours_fuel_archive(HOME_PIT);
    assert(HRS.crew[HOME_PIT].usage==1u);
    uint8_t stock=world_ore_remaining(drill->x,drill->y);
    for (uint8_t i=0;i<30u;++i) sim_tick();
    assert(world_ore_remaining(drill->x,drill->y)==stock);

    R.turn=4;
    HRS.pressure[CINDER]=7u;
    R.supply[CINDER]=2u;
    R.shock=SALT;
    assert(hours_fuel_price()==3u);
    R.cash=11u;
    assert(hours_fuel_review(ACT_FUEL,buy)==SHORT_CASH);
    check_rows();
    assert(hours_fuel_order(buy)==SHORT_CASH && R.cash==11u && !R.expenses && !hours_fuel_stock());
    R.cash=60u;
    assert(hours_fuel_review(ACT_FUEL,buy)==OKAY);
    check_rows();
    assert(!strcmp(U.line[9],"Per sack $3") && !strcmp(U.line[10],"House pays $12"));
    assert(hours_fuel_order(buy)==OKAY && R.cash==48u && R.expenses==12u);
    assert(hours_fuel_stock()==4u && R.act_value==4u && R.act_cost==12u && R.act_good==3u);
    memset(&U,0,sizeof U);
    R.shock=CINDER;
    assert(hours_fuel_price()==4u);
    hours_fuel_receipt(ACT_FUEL,buy);
    check_rows();
    assert(!strcmp(U.line[8],"Signed price $3 per sack"));
    sim_tick_with_services(0,1,1);
    assert(!mine_sim.power && !boiler->timer && hours_fuel_stock()==4u);
    uint16_t till=mine_sim.cash;
    sim_tick();
    assert(mine_sim.power && boiler->timer==31u && hours_fuel_stock()==3u);
    assert(mine_sim.cash==till && mine_sim.fuel_paid==2u);
    printf("Cold for 30 ticks. $11 refused. Four sacks signed at $3 and steam resumed.\n");
}

static SimMachine *build_coal_face(void)
{
    mine_sim.cash=300u;
    assert(hours_coal(mine_sim.seed,COAL_X,COAL_Y));
    assert(!hours_coal(mine_sim.seed,WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y));
    assert(sim_build(SHAFT_X,WORLD_FIRST_LEVEL_Y,B_SINK)==P_OK);
    assert(sim_build(SHAFT_X-1u,COAL_Y,B_TUNNEL)==P_OK);
    assert(sim_build(COAL_X,COAL_Y,B_TUNNEL)==P_OK);
    if (!world_is_lit(SHAFT_X-1u,COAL_Y)) assert(sim_build(SHAFT_X-1u,COAL_Y,B_LAMP)==P_OK);
    if (!world_is_lit(COAL_X,COAL_Y)) assert(sim_build(COAL_X,COAL_Y,B_LAMP)==P_OK);
    assert(sim_build(SHAFT_X-1u,COAL_Y,B_RAIL)==P_OK);
    assert(sim_build(COAL_X,COAL_Y,B_DRILL)==P_OK);
    return machine(COAL_X,COAL_Y);
}

static unsigned coal_cargo(const SimMachine *drill)
{
    unsigned total=drill->ore;
    for (uint8_t i=0;i<SIM_CART_COUNT;++i)
        if (mine_sim.carts[i].tier==HH_COAL_TIER) total+=mine_sim.carts[i].load;
    if (mine_sim.lift.tier==HH_COAL_TIER) total+=mine_sim.lift.load;
    return total;
}

static void hand_at_remote_pit(const SimMachine *coal)
{
    uint8_t red=RED_PIT;
    R.site[red].owned=1;
    PIT(red).sim=mine_sim;
    memcpy(PIT(red).terrain,world_terrain_cells,sizeof PIT(red).terrain);
    HRS.crew[red]=HRS.crew[HOME_PIT];
    HRS.crew[red].bunker=0;
    uint8_t stock=world_ore_remaining(coal->x,coal->y);
    assert(hours_fuel_order(HH_FUEL_ARG(red,HH_FUEL_HAND))==OKAY);
    assert(HRS.crew[red].bunker==4u && !hours_fuel_stock());
    assert(PIT(red).terrain[coal->y+1u][coal->x]==stock-4u);
    assert(world_ore_remaining(coal->x,coal->y)==stock);
}

static void mine_restart(void)
{
    SimMachine *coal=build_coal_face();
    SimMachine *boiler=machine(WORLD_START_BOILER_X,WORLD_SURFACE_Y);
    uint8_t hand=HH_FUEL_ARG(HOME_PIT,HH_FUEL_HAND);
    boiler->timer=0;
    set_bunker(0);
    R.cash=0;
    uint8_t stock=world_ore_remaining(COAL_X,COAL_Y);
    assert(stock>=4u && hours_fuel_order(hand)==NO_STOCK);
    assert(world_ore_remaining(COAL_X,COAL_Y)==stock && !hours_fuel_stock());
    memset(&U,0,sizeof U);
    U.ref=HOME_PIT;
    hours_page_supply();
    check_rows();
    assert(!strcmp(U.line[9],"Bunker empty. Boilers cold."));
    HRS.crew[HOME_PIT].hands=2u;
    post(coal,1);
    hand_at_remote_pit(coal);
    memset(&U,0,sizeof U);
    assert(hours_fuel_review(ACT_FUEL,hand)==OKAY);
    check_rows();
    assert(hours_fuel_order(hand)==OKAY);
    assert(hours_fuel_stock()==4u && world_ore_remaining(COAL_X,COAL_Y)==stock-4u);
    assert(!R.cash && !R.act_cost && !R.act_good);
    uint16_t sold=mine_sim.sold, revenue=mine_sim.revenue;
    uint8_t lift_coal=0, saw_surface_coal=0;
    for (uint16_t i=0;i<384u;++i) {
        uint8_t before=hours_fuel_stock();
        sim_tick();
        hours_fuel_archive(HOME_PIT);
        unsigned custody=world_ore_remaining(COAL_X,COAL_Y)+coal_cargo(coal)+
            hours_fuel_stock()+HRS.crew[HOME_PIT].usage;
        assert(custody==stock);
        if (mine_sim.lift.load && mine_sim.lift.tier==HH_COAL_TIER) lift_coal=1;
        if (hours_fuel_stock()>before) saw_surface_coal=1;
        assert(!mine_sim.crane_load || mine_sim.crane_tier!=HH_COAL_TIER);
        assert(!mine_sim.truck_load || mine_sim.truck_tier!=HH_COAL_TIER);
    }
    assert(lift_coal && saw_surface_coal && mine_sim.sold>sold);
    assert(mine_sim.revenue-revenue==5u*(mine_sim.sold-sold));
    printf("Four sacks hewn at $0. Live lift delivered coal and ordinary freight sold %u ore separately.\n",
           mine_sim.sold-sold);
}

static void full_bunker(void)
{
    set_bunker(HH_BUNKER_MAX-1u);
    SimLift *lift=&mine_sim.lift;
    lift->phase=SIM_UNLOADING;
    lift->load=2u;
    lift->tier=HH_COAL_TIER;
    lift->timer=0;
    mine_sim.powered=SIM_POWER_LIFT;
    mine_sim.labour_service=0;
    sim_freight_tick();
    assert(lift->load==1u && hours_fuel_stock()==HH_BUNKER_MAX);
    sim_freight_tick();
    assert(lift->load==1u && lift->phase==SIM_UNLOADING);
    assert(hours_fuel_ignite()==32u);
    sim_freight_tick();
    assert(!lift->load && lift->phase==SIM_IDLE && hours_fuel_stock()==HH_BUNKER_MAX);
    printf("A full bunker held one sack on the lift and accepted it after the next burn.\n");
}

static void away_clock(void)
{
    uint8_t red=RED_PIT;
    HRS.crew[red].bunker=1;
    HRS.crew[red].usage=0;
    PIT(red).sim=mine_sim;
    SimState *sim=&PIT(red).sim;
    sim->machines[0].timer=9u;
    assert(hours_fuel_remote(red,sim)==41u);
    assert(!HRS.crew[red].bunker && HRS.crew[red].usage==1u && !sim->machines[0].timer);
    assert(!hours_fuel_remote(red,sim));
    HRS.science[HX_BOILERS]=5u;
    assert(hours_fuel_store(red,1)==1u);
    assert(hours_fuel_remote(red,sim)==FIELD_TICKS);
    assert(!HRS.crew[red].bunker && HRS.crew[red].usage==2u && sim->machines[0].timer==8u);
    assert(hours_fuel_store(red,255u)==HH_BUNKER_MAX);
    assert(!hours_fuel_store(red,1u));
    sim->machines[0].hp=0;
    assert(!hours_fuel_remote(red,sim) && HRS.crew[red].bunker==HH_BUNKER_MAX);
    set_bunker(1);
    hours_field_sync();
    assert(hours_fuel_ignite()==72u && !hours_fuel_stock());
    printf("Away stock plus remainder ran 41 ticks. Rank 5 gave 72 ticks live and away.\n");
}

static void away_shift(void)
{
    uint8_t red=RED_PIT;
    SimState *sim=&PIT(red).sim;
    sim->cash=100u;
    sim->machines[0].timer=0;
    HRS.science[HX_BOILERS]=0;
    HRS.crew[red].bunker=0;
    HRS.crew[red].usage=0;
    uint8_t *coal=&PIT(red).terrain[COAL_Y+1u][COAL_X];
    uint8_t *ore=&PIT(red).terrain[WORLD_FIRST_LEVEL_Y+1u][WORLD_START_DRILL_X];
    uint8_t coal_before=*coal, ore_before=*ore;
    uint16_t wages=sim->wages_paid, sold=sim->sold, revenue=sim->revenue;
    uint16_t fuel=sim->fuel_paid;
    R.site[red].timer=200u;
    R.site[HOME_PIT].owned=0;
    campaign_industry();
    assert(!R.site[red].fault && *coal==coal_before && *ore==ore_before);
    assert(sim->wages_paid-wages==3u && sim->cash==97u);

    HRS.crew[red].bunker=4u;
    HRS.crew[red].assigned[0]=0;
    campaign_industry();
    assert(HRS.crew[red].bunker==4u && *coal==coal_before && *ore==ore_before);
    assert(!R.site[red].fault && sim->wages_paid-wages==6u && sim->cash==94u);

    HRS.crew[red].assigned[0]=(1u<<2)|(1u<<3);
    campaign_industry();
    uint8_t coal_mined=coal_before-*coal, ore_mined=ore_before-*ore;
    assert(coal_mined && ore_mined && sold+ore_mined==sim->sold);
    assert(revenue+5u*ore_mined==sim->revenue);
    assert(HRS.crew[red].usage==2u && HRS.crew[red].bunker==2u+coal_mined);
    assert(sim->fuel_paid==fuel && sim->wages_paid-wages==9u);
    assert(sim->cash+R.site[red].remitted+9u==100u+5u*ore_mined);

    sim->cash=1u;
    uint8_t bunker=HRS.crew[red].bunker;
    campaign_industry();
    assert(R.site[red].fault==STRIKE && !sim->cash && sim->debt==2u && PIT(red).wages==2u);
    assert(HRS.crew[red].bunker==bunker && sold+ore_mined==sim->sold);
    printf("Away roster cost $3 each shift. Restart spent 2 sacks and sold %u ore. Payroll shortfall held production.\n",
           ore_mined);
}

static void market_variation(void)
{
    R.seed=0x51a7u;
    R.sleeper=CINDER;
    R.industry=ICHOR;
    R.supply[CINDER]=4u;
    uint8_t low=255u,high=0;
    for (R.turn=1;R.turn<=36u;++R.turn) {
        hours_market();
        uint8_t price=hours_fuel_price();
        if (price<low) low=price;
        if (price>high) high=price;
    }
    assert(low<high);
    printf("Real Exchange notices moved coal from $%u to $%u. Widest fuel row %u px.\n",low,high,widest);
}

int main(void)
{
    opening();
    buy_restart();
    mine_restart();
    away_shift();
    full_bunker();
    away_clock();
    market_variation();
    puts("House of Hours fuel model passed.");
    return 0;
}
