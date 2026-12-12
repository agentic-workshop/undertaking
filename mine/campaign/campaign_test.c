/* True model plays use the same opening, plate costs, machinery and stage
 * commands as the cartridge. All invariants except the explicitly marked
 * damage fixtures are tested without changing game state from the host. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "campaign.h"
#include "game.h"
#include "ui.h"

void country_test(void);
void socket_test(void);
void campaign_damage_slot(uint8_t index);

static unsigned traced;
static void launch(uint16_t seed,uint8_t note)
{
    sim_init(seed);
    house_reset();
    assert(house.page==H_DEED && !house.loan && !R.ready);
    house_act(UI_A);
    for (unsigned i=0;i<H_FIRST_BREAK+16u && house.page==H_TOWN;++i) house_tick();
    assert(house.page==H_DISPATCH && !mine_sim.lift.hp && house.book.till==mine_sim.cash);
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
    house_enter();
    assert(house.page==H_CAMPAIGN && !R.looking);
}

static void do_it(uint8_t code,uint8_t arg)
{
    uint8_t r=campaign_act(code,arg);
    if (traced || r) {
        fprintf(stderr,"seed %04x command %u/%u result %u turn %u place %u cash %u votes %u clock %u goods",
          R.seed,code,arg,r,R.turn,R.where,R.cash,campaign_count(N_VOTES),R.clock);
        for (uint8_t i=0;i<GOODS;++i) fprintf(stderr," %u",R.inventory[i]);
        fprintf(stderr," faults");
        for (uint8_t i=0;i<TITLES;++i) fprintf(stderr," %u",R.site[i].fault);
        fprintf(stderr,"\n");
    }
    assert(r==OKAY);
    assert(R.active<PITS && R.home<HEXES && R.cash<50000u);
    for (uint8_t i=0;i<GOODS;++i) assert(R.inventory[i]<=99u);
}

static void travel(uint8_t place)
{
    do_it(ACT_TRAVEL,R.posts[place]);
    assert(R.where==place);
}

static void earn(uint16_t target)
{
    for (unsigned n=0;R.cash<target && n<35u;++n) do_it(ACT_WORK,0);
    assert(R.cash>=target);
}

static void ready(uint8_t id)
{
    if (R.site[id].fault && R.site[id].fault!=DRY) {
        earn(16);
        do_it(ACT_REPAIR,id);
    }
}

static void obtain(uint8_t ware,unsigned n)
{
    while (R.inventory[ware]<n) {
        if (ware<RAW) {
            if (!R.supply[ware]) do_it(ACT_WAIT,1);
            earn(R.price[ware]+4);
            do_it(ACT_BUY_GOOD,ware);
        } else {
            obtain(campaign_supplies(ware,0),1);
            obtain(campaign_supplies(ware,1),1);
            earn(6);
            ready(DISTRICT+ware-GLASS);
            do_it(ACT_MAKE,ware-GLASS);
        }
    }
}

static void spread(void)
{
    do_it(ACT_WITHDRAW,0);
    if (R.cash>=23) do_it(ACT_LOCAL_BUILD,0);
    do_it(ACT_WAIT,3);
    earn(campaign_price(RED_PIT)+10);
    do_it(ACT_HIRE,0);
    do_it(ACT_ASSIGN,1);
    travel(RED_PIT);
    do_it(ACT_BUY,RED_PIT);
    assert(R.active==1 && R.site[1].owned);
    assert(mine_sim.seed!=R.seed);
    do_it(ACT_WAIT,3);
    travel(CITY);
}

static void clear_poll(void)
{
    for (uint8_t i=0;i<3;++i) {
        earn(campaign_price(i+DISTRICT)+6u);
        do_it(ACT_BUY,i+DISTRICT);
    }
    /* Hire a city officer. Place a loan with each rival and call it in. */
    earn(22);
    do_it(ACT_HIRE,1);
    do_it(ACT_ASSIGN,CITY_COUNCIL*8u+2u);
    for (uint8_t i=0;i<3;++i) {
        earn(29);
        do_it(ACT_LEND,i);
    }
    do_it(ACT_WAIT,3);
    do_it(ACT_WAIT,1);
    assert(R.leverage>=3);
    for (uint8_t i=0;i<3;++i) do_it(ACT_MERCY,i);
}

static void rule(void)
{
    for (uint8_t pass=0;pass<30 && campaign_count(N_VOTES)<3;++pass) {
        for (uint8_t i=0;i<3;++i) {
            ready(DISTRICT+i);
            if (R.votes[i]<3) {
                earn(18);
                if (R.site[DISTRICT+i].fault) continue;
                do_it(ACT_CANVASS,i);
            }
        }
    }
    assert(campaign_count(N_VOTES)>=3);
}

static void run(uint16_t seed,uint8_t note,uint8_t path)
{
    launch(seed,note);
    spread();
    do_it(ACT_CREDIT,1);
    clear_poll();
    assert(R.city_stage>=1);
    earn(25);
    do_it(ACT_STUDY,0);
    earn(38);
    do_it(ACT_STUDY,0);
    obtain(SEAL,1);
    if (path==SEALED) {
        obtain(GLASS,2);
        obtain(COIL,1);
    } else if (path==USURPED) {
        obtain(TONIC,2);
        obtain((R.sleeper+1u)%3u,1);
    } else {
        obtain(ICHOR,2);
        obtain(R.sleeper,1);
    }
    for (uint8_t i=0;i<8;++i) {
        rule();
        if (R.cash>=campaign_surety()) break;
        earn(36);
    }
    uint16_t before=R.cash;
    uint8_t bond=campaign_surety();
    do_it(ACT_STAND,0);
    assert(before-R.cash==bond);
    if (path==USURPED) {
        travel(CHAPEL);
        do_it(ACT_PACT,(R.sleeper+1u)%3u);
    }
    travel(PEAK);
    do_it(ACT_RITE,path);
    do_it(ACT_ADVANCE,0);
    do_it(ACT_ADVANCE,0);
    do_it(ACT_ADVANCE,0);
    assert(R.ending==path && R.victory && R.round==3);
    assert(campaign_act(ACT_WAIT,1)==CLOSED);
}

static void holding(void)
{
    launch(0x51a7,GROWTH_NOTE);
    do_it(ACT_WITHDRAW,0);
    assert(!campaign_east_drill());
    do_it(ACT_LOCAL_BUILD,0);
    assert(campaign_yield(0)==2 && campaign_east_drill());
    uint16_t till=R.cash;
    assert(till<23u && campaign_act(ACT_LOCAL_BUILD,0)==ALREADY && R.cash==till);
    do_it(ACT_WAIT,3);
    assert(house.inspected==AUDIT_CLEAR);
    earn(campaign_price(RED_PIT));
    travel(RED_PIT);
    do_it(ACT_BUY,RED_PIT);
    assert(campaign_yield(RED_PIT)==1);
    assert(K[0].sim.sold && K[0].terrain[8][12]!=world_terrain_cells[8][12]);
    uint8_t prior=K[0].terrain[9][7];
    uint16_t then=R.site[0].known.tick;
    do_it(ACT_WAIT,1);
    assert(R.site[0].known.tick<R.turn && R.site[0].known.tick>=then);
    assert(K[0].terrain[9][7]<=prior && R.site[0].due);
    campaign_detail(RED_PIT);
    assert(mine_sim.seed==(0x51a7^0x759b));
    for (unsigned t=0;t<2*FIELD_TICKS;++t) sim_tick();
    assert(mine_sim.tick==128 && R.looking);
    house_enter();
    travel(0);
    assert(R.active==0 && world_building(12,8)==B_DRILL && campaign_yield(0)==2);
    assert(!R.site[0].due && R.site[0].known.tick==R.turn);
    assert(K[1].sim.tick==128);
    if (R.site[0].fault) {
        uint8_t failed=R.site[0].fault;
        assert(failed==RAID || failed==BELT);
        do_it(ACT_REPAIR,0);
        assert(!R.site[0].fault && mine_sim.lift.hp);
    }
    do_it(ACT_WAIT,3);
    earn(80);
    travel(DEEP_PIT);
    do_it(ACT_BUY,DEEP_PIT);
    assert(R.active==2 && campaign_count(N_PITS)==3);
    assert(world_shaft_bottom()>=12u);
    campaign_archive();
    Claim prior_pit=K[2];
    campaign_fetch(1);
    campaign_fetch(2);
    campaign_archive();
    assert(!memcmp(&prior_pit,&K[2],sizeof(Claim)));
    puts("PASS three working pits, service history, stored ore, first audit and time on the ground");
}

static void saves(void)
{
    launch(0x51a7,CLUB_NOTE);
    assert(campaign_restore()==NO_SAVE);
    spread();
    uint16_t t=R.turn, cash=R.cash;
    assert(campaign_save()==OKAY);
    assert(campaign_saved_turn()==t);
    do_it(ACT_WAIT,3);
    assert(campaign_save()==OKAY);
    assert(campaign_saved_turn()==t+3u);
    launch(0xffff,REPAIR_NOTE);
    assert(campaign_restore()==OKAY && R.turn==t+3u);
    campaign_damage_slot(campaign_slot());
    assert(campaign_restore()==OKAY && R.turn==t && R.cash==cash);
    assert(R.seed==0x51a7 && R.where==CITY && R.active==1 && house.loan==CLUB_NOTE);
    assert(campaign_save()==OKAY);
    assert(campaign_restore()==OKAY);
    puts("PASS two alternating save slots, corrupt newest record and recover first");
}

static void survey(void)
{
    uint32_t charts[CHARTS]={0}, sleepers[3]={0};
    static uint8_t layouts[40320];
    for (uint32_t seed=0;seed<=65535u;++seed) {
        campaign_start((uint16_t)seed);
        assert(R.sleeper<3 && R.map<CHARTS && R.street[4]==4);
        unsigned rank=0;
        for (uint8_t i=0;i<9u;++i) {
            assert(R.street[i]<9);
            if (i==4) continue;
            unsigned tail=0,lower=0;
            for (uint8_t j=i+1u;j<9u;++j) {
                if (j==4) continue;
                assert(R.street[i]!=4 && R.street[j]!=4 && R.street[i]!=R.street[j]);
                lower+=R.street[i]>R.street[j];
                ++tail;
            }
            rank=rank*(1+tail)+lower;
        }
        assert(rank<40320);
        ++layouts[rank];
        ++charts[R.map]; ++sleepers[R.sleeper];
        assert(campaign_count(N_SITES)==0);
        for (uint8_t p=0;p<PLACES;++p) {
            assert(R.posts[p]<HEXES && campaign_at(R.posts[p])==p);
            for (uint8_t j=0;j<p;++j) {
                uint8_t a=R.posts[p],b=R.posts[j];
                assert(campaign_turns(a,b)>0 && campaign_turns(a,b)<=4);
                assert(campaign_distance(a,b)==campaign_distance(b,a));
            }
        }
        for (uint8_t i=0;i<STAFF;++i)
            for (uint8_t j=0;j<i;++j) assert(R.officer[i].name!=R.officer[j].name);
        for (uint8_t i=0;i<WARDS;++i)
            for (uint8_t j=0;j<i;++j) assert(R.dynasty[i]!=R.dynasty[j]);
        for (uint8_t i=0;i<RAW;++i) {
            assert(R.supply[i]>=4);
            for (uint8_t j=0;j<i;++j) assert(R.mineral[i]!=R.mineral[j]);
        }
    }
    for (uint8_t i=0;i<CHARTS;++i) assert(charts[i]==4096);
    for (unsigned i=0;i<40320;++i) assert(layouts[i]==1 || layouts[i]==2);
    for (uint8_t i=0;i<3;++i) assert(sleepers[i]>21500);
    printf("PASS all 65536 surveys, 16 regions, 40320 town plans, Sleeper counts %lu %lu %lu\n",
        (unsigned long)sleepers[0],(unsigned long)sleepers[1],(unsigned long)sleepers[2]);
}

int main(int argc,char **argv)
{
    if (argc>1) {
        traced=1;
        run((uint16_t)strtoul(argv[1],NULL,0),argc>2?atoi(argv[2]):2,argc>3?atoi(argv[3]):1);
        return 0;
    }
    printf("Realm %u, claims %u, upper bound 6400 bytes\n",(unsigned)sizeof(Realm),(unsigned)sizeof(claims));
    survey();
    holding();
    saves();
    country_test();
    socket_test();
    for (unsigned path=1;path<=3;++path) {
        unsigned min=65535,max=0,sum=0,money=0;
        for (unsigned i=0;i<256;++i) {
            run((uint16_t)(0x51a7+40503u*i),1u+i%4u,path);
            if (R.turn<min) min=R.turn;
            if (R.turn>max) max=R.turn;
            sum+=R.turn;
            money+=R.cash;
        }
        printf("PASS path %u, 256 campaigns, shifts %u-%.1f-%u, mean closing till %.2f\n",path,min,sum/256.,max,money/256.);
    }
    return 0;
}
