#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "album.h"
#include "hours/engineering.h"
#include "hours/fuel.h"
#include "hours/workers.h"

/* The host has one address space. Leave travel, debt on the House note
 * and UI transitions outside this fixture. Use production field equipment,
 * cargo, coal, wages, and crew order implementations. */
Realm realm;
Claim claims[PITS];
Album album;
House house;
extern uint8_t payroll_timer, wages_owed;

uint8_t campaign_bank(uint8_t bank,uint8_t mirror)
{
    (void)bank; (void)mirror;
    return BOOK_BANK;
}
uint8_t campaign_enough(uint16_t price) { return R.cash>=price; }
void campaign_pay(uint16_t price) { R.cash-=price; R.expenses+=price; }
void campaign_tick(void) { assert(0); }
void house_collect(uint8_t gross) { (void)gross; }
void house_first_shift(void) { assert(0); }
void house_repaired(void) { assert(0); }
uint8_t hours_level(uint8_t tech) { return HRS.science[tech]; }
uint8_t hours_fuel_price(void) { return 1; }

static HouseVideo v;
#include "face.h"
#define HOUSE_LETTERPRESS_MARKS
#include "letterpress.h"

enum { START_DRILL=2 };

static void begin(void)
{
    memset(&R,0,sizeof R);
    memset(claims,0,sizeof claims);
    memset(&house,0,sizeof house);
    sim_init(0x51a7);
    assert(hours_worker(START_DRILL));
    assert(!hours_worker(0) && !hours_worker(SIM_MACHINE_CAPACITY));
    R.cash=100;
    R.site[HOME_PIT].owned=1;
    HRS.crew[HOME_PIT].bunker=12;
    hours_crew_init(HOME_PIT,0);
    hours_fuel_fetch(HOME_PIT);
    hours_field_sync();
    house.condition=WORKING;
    mine_sim.cash=300;
}

static uint8_t order(uint8_t pit,uint8_t action)
{
    return hours_crew_order(ACT_CREW,HOURS_CREW_ARG(pit,action));
}

static void tick(uint8_t count)
{
    while (count--) sim_tick_with_services(1,0,1);
}

static uint8_t build_tower(void)
{
    uint8_t index=mine_sim.machine_count;
    for (uint8_t x=0;x<WORLD_W;++x)
        if (sim_build(x,WORLD_SURFACE_Y,B_TURRET)==P_OK) return index;
    assert(0);
    return 0;
}

static void drill(void)
{
    begin();
    assert(hours_crew_posted(HOME_PIT)==1 && hours_crew_pay(HOME_PIT)==2);
    SimMachine *rig=mine_sim.machines+START_DRILL;
    tick(20);
    assert(rig->ore==2 && rig->timer==2);
    uint8_t stock=world_ore_remaining(rig->x,rig->y);
    assert(order(HOME_PIT,HOURS_CREW_RELIEVE+START_DRILL)==OKAY);
    assert(!hours_worker(START_DRILL));
    assert(order(HOME_PIT,HOURS_CREW_RELIEVE+START_DRILL)==ALREADY);
    tick(32);
    assert(rig->ore==2 && rig->timer==2 && !rig->powered);
    assert(rig->phase==MINE_DRILL_BLOCKED);
    assert(world_ore_remaining(rig->x,rig->y)==stock);
    assert(order(HOME_PIT,START_DRILL)==OKAY);
    tick(16);
    assert(rig->ore==4 && rig->timer==0);
    assert(world_ore_remaining(rig->x,rig->y)==stock-2u);
    assert(order(HOME_PIT,HOURS_CREW_DISCHARGE)==INSUFFICIENT);
    puts("Drill: vacancy held 2 ore and 2 ticks for 32 ticks; reposting cut 2 ore after 16 more.");
}

static void tower(void)
{
    begin();
    uint8_t index=build_tower();
    SimMachine *machine=mine_sim.machines+index;
    SimEnemy *enemy=mine_sim.enemies;
    enemy->kind=SIM_THREAT_FUNGUS;
    enemy->hp=10;
    enemy->phase=MINE_THREAT_ENTERING;
    enemy->timer=120;
    enemy->x=machine->x;
    enemy->y=machine->y;
    tick(12);
    assert(enemy->hp==10 && !machine->powered);
    assert(order(HOME_PIT,index)==INSUFFICIENT);
    assert(order(HOME_PIT,HOURS_CREW_HIRE)==OKAY);
    assert(order(HOME_PIT,index)==OKAY);
    tick(12);
    assert(enemy->hp<10 && machine->powered);
    uint8_t wounded=enemy->hp;
    assert(order(HOME_PIT,HOURS_CREW_RELIEVE+index)==OKAY);
    tick(20);
    assert(enemy->hp==wounded && !machine->powered);
    printf("Tower: 10 HP with no hand, %u HP after posting, %u HP after relief.\n",wounded,enemy->hp);
}

static void payroll(void)
{
    begin();
    assert(order(HOME_PIT,HOURS_CREW_RELIEVE+START_DRILL)==OKAY);
    tick(HOURS_CREW_PAY_TICKS);
    assert(mine_sim.wages_paid==4 && mine_sim.cash==296);
    assert(order(HOME_PIT,HOURS_CREW_HIRE)==OKAY);
    assert(R.cash==97 && R.expenses==3);
    assert(hours_crew_pay(HOME_PIT)==3);
    tick(HOURS_CREW_PAY_TICKS);
    assert(mine_sim.wages_paid==12 && mine_sim.cash==288);
    mine_sim.cash=2;
    tick(HOURS_CREW_PAY_TICKS);
    assert(mine_sim.wages_paid==14 && mine_sim.debt==6 && wages_owed==6);
    sim_record_sale(2,1);
    assert(mine_sim.wages_paid==20 && mine_sim.cash==4 && !mine_sim.debt && !wages_owed);
    assert(order(HOME_PIT,HOURS_CREW_DISCHARGE)==OKAY);
    assert(hours_crew_pay(HOME_PIT)==2);
    tick(HOURS_CREW_PAY_TICKS);
    assert(mine_sim.wages_paid==24 && mine_sim.cash==0);
    assert(order(HOME_PIT,HOURS_CREW_DISCHARGE)==OKAY);
    assert(hours_crew_pay(HOME_PIT)==0);
    tick(HOURS_CREW_PAY_TICKS);
    assert(mine_sim.wages_paid==24 && !mine_sim.labour_service);
    R.cash=2;
    assert(order(HOME_PIT,HOURS_CREW_HIRE)==SHORT_CASH);
    assert(R.cash==2 && HRS.crew[HOME_PIT].hands==0);
    printf("Payroll: $4, $8, $8 with $6 in arrears, $4, then $0. House spent $%u hiring.\n",R.expenses);
}

static void records(void)
{
    begin();
    uint8_t index=build_tower();
    R.site[RED_PIT].owned=1;
    claims[RED_PIT].sim=mine_sim;
    assert(index==3);
    hours_crew_inherit(RED_PIT);
    assert(hours_crew_sane());
    assert(hours_crew_posted(RED_PIT)==2 && hours_crew_pay(RED_PIT)==3);
    assert(hours_crew_posted(HOME_PIT)==1 && !hours_worker(index));
    R.active=RED_PIT;
    hours_crew_fetch(RED_PIT);
    assert(hours_worker(index));
    SimMachine *rig=mine_sim.machines+START_DRILL;
    world_ore_take(rig->x,rig->y,255);
    assert(sim_retire_drill(rig->x,rig->y)==P_OK);
    assert(mine_sim.machines[START_DRILL].kind==B_TURRET);
    assert(hours_worker(START_DRILL) && !hours_worker(index));
    assert(hours_staffed(RED_PIT,START_DRILL) && !hours_staffed(RED_PIT,index));
    assert(HRS.crew[RED_PIT].hands==2 && hours_crew_posted(RED_PIT)==1);
    assert(hours_crew_posted(HOME_PIT)==1);
    R.active=HOME_PIT;
    hours_crew_fetch(HOME_PIT);
    assert(hours_field_pay==4 && hours_worker(START_DRILL) && !hours_worker(index));
    assert(hours_crew_station(RED_PIT,index,0));
    assert(hours_crew_quote(HOURS_CREW_ARG(RED_PIT,0))==BAD_SITE);
    puts("Records: inherited drill and tower; retirement shifted the tower post and kept the relieved hand.");
}

static void check_layout(void)
{
    assert(!U.invalid && U.choices<=8);
    for (uint8_t row=0;row<18u;++row) {
        assert(measure(U.line[row])<=(U.style[row]==4 ? 138u : 150u));
        print(0,U.line[row],2);
    }
    assert(!v.invalid);
}

static void ledger(void)
{
    begin();
    while (mine_sim.machine_count<10u) build_tower();
    assert(hours_crew_chunks(HOME_PIT,1)==2);
    for (uint8_t tab=0;tab<2u;++tab) {
        for (uint8_t leaf=0;leaf<hours_crew_chunks(HOME_PIT,tab);++leaf) {
            memset(&U,0,sizeof U);
            U.tab=tab;
            U.leaf=leaf;
            hours_page_crews();
            check_layout();
        }
    }
    memset(&U,0,sizeof U);
    hours_crew_review(ACT_CREW,HOURS_CREW_ARG(HOME_PIT,HOURS_CREW_HIRE));
    check_layout();
    assert(strstr(U.line[10],"$8") && strstr(U.line[11],"$3"));
    assert(R.cash==100 && HRS.crew[HOME_PIT].hands==1);
    puts("Crew ledger: both tabs and the hire quote fit using the native letterpress.");
}

int main(void)
{
    drill();
    tower();
    payroll();
    records();
    ledger();
    return 0;
}
