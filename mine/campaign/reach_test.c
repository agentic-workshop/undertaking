/* ONO-108 / 115. The survey is a pure function of the deed. Exercise
 * the same transactions that the local notices and station ledger use. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "album.h"
#include "reach.h"
#include "rail.h"

Album album;
static unsigned least[8], most[8], visits, orders, stops;
static uint8_t addresses[ATLAS_SIZE][STATIONS];

static void plan(uint16_t seed)
{
    campaign_start(seed);
    Realm before=R;
    unsigned terrain[8]={0},post[STATIONS]={0};
    uint8_t upstream=NONE;
    for (uint8_t y=0;y<ATLAS_ROWS;++y) {
        uint8_t river=NONE;
        for (uint8_t x=0;x<ATLAS_COLS;++x) {
            uint8_t h=reach_cell(x,y);
            assert(h<ATLAS_SIZE && reach_x(h)==x && reach_y(h)==y);
            if (x>=5 && x<12 && y>=4 && y<9) assert(h==(y-4)*7+x-5);
            else assert(h>=HEXES);
            uint8_t k=reach_terrain(h),n=reach_node(h);
            assert(k<=RIFT);
            ++terrain[k];
            if (k==RIVER) {
                assert(river==NONE);
                river=h;
                if (y) assert(campaign_distance(upstream,h)==1);
            }
            if (n==NONE) continue;
            assert(n<STATIONS && reach_hex(n)==h);
            assert((h<HEXES)==(n<PLACES));
            if (n<PLACES) assert(h==R.posts[n]);
            else {
                assert(reach_price(n)>=18 && reach_price(n)<=39);
                assert(!reach_charter(n) && !reach_running(n) && !reach_frequency(n));
                assert(!reach_seen(h));
            }
            assert(!post[n]++);
            addresses[h][n]=1;
        }
        assert(river!=NONE);
        upstream=river;
    }
    for (uint8_t i=0;i<STATIONS;++i) assert(post[i]==1);
    for (uint8_t k=0;k<8;++k) {
        if (!seed || terrain[k]<least[k]) least[k]=terrain[k];
        if (terrain[k]>most[k]) most[k]=terrain[k];
    }
    assert(terrain[RIVER]==ATLAS_ROWS && terrain[RIFT] && terrain[HAMLET]);
    assert(!memcmp(&before,&R,sizeof R));
}

static void start(uint16_t seed)
{
    sim_init(seed);
    house_reset();
    campaign_ready();
    house.condition=WORKING;
    house_enter();
    R.cash=4000;
    assert(R.ready && R.where==HOME_PIT);
}

static void act(uint8_t op,uint8_t arg,uint8_t expect)
{
    uint8_t reply=campaign_act(op,arg);
    if (reply!=expect) fprintf(stderr,"shift %u at %u: %u(%u) gave %u, expected %u\n",
        R.turn,R.home,op,arg,reply,expect);
    assert(reply==expect);
}

static void survey(void)
{
    start(0x51a7);
    act(ACT_TRAVEL,ATLAS_SIZE,BAD_SITE);
    act(ACT_EXPLORE,R.home,BAD_SITE);
    act(ACT_EXPLORE,HEXES,BAD_SITE);
    act(ACT_SERVICE,CITY,BAD_SITE);
    act(ACT_CHARTER,STATIONS,BAD_SITE);
    for (unsigned i=HEXES;i<ATLAS_SIZE;++i) {
        uint8_t h=(uint8_t)i,n=reach_node(h);
        act(ACT_TRAVEL,h,OKAY);
        assert(R.home==h && R.where==NONE);
        act(ACT_SURVEY,0,BAD_SITE);
        if (n!=NONE) {
            act(ACT_CHARTER,n,NOT_READY);
            act(ACT_SERVICE,n,BAD_SITE);
            act(ACT_CHARTER,n==PLACES ? n+1 : n-1,BAD_SITE);
        }
        uint8_t item=reach_sample(h);
        if (item!=NONE) R.inventory[item]=0;
        uint8_t fee=reach_wage(h);
        assert(fee>=5 && fee<=12);
        uint16_t turn=R.turn;
        act(ACT_EXPLORE,h,OKAY);
        assert(reach_seen(h) && R.act_good==item && R.act_value==fee && R.turn==turn+1);
        if (item!=NONE) assert(R.inventory[item]==1);
        act(ACT_EXPLORE,h,ALREADY);
        assert(R.turn==turn+1);
        ++visits;
        if (n!=NONE) {
            uint8_t amount=reach_price(n);
            R.cash=amount-1;
            act(ACT_CHARTER,n,SHORT_CASH);
            assert(!reach_charter(n) && R.cash==amount-1 && R.turn==turn+1);
            R.cash=4000;
            act(ACT_CHARTER,n,OKAY);
            assert(R.act_cost==amount && R.turn==turn+2 && reach_charter(n));
            assert(reach_running(n)==(n<11 || (n>=14 && n<17)));
            act(ACT_CHARTER,n,ALREADY);
            assert(reach_sane());
            ++stops;
        }
    }
    for (uint8_t i=0;i<23;++i) assert(R.outer[i]==255);
    assert(R.outer[23]==3 && R.contracts[0]==255 && R.contracts[1]==15 && stops==12);
    R.outer[23]|=4;
    assert(!reach_sane());
    R.outer[23]=3;
    R.contracts[1]|=16;
    assert(!reach_sane());
    R.contracts[1]=15;
    R.contracts[0]&=254;
    assert(!reach_sane());
    R.contracts[0]=255;
    unsigned missing=reach_hex(PLACES)-HEXES;
    R.outer[missing>>3]^=1u<<(missing&7);
    assert(!reach_sane());
}

static void caps(void)
{
    for (uint8_t n=PLACES;n<11;++n) {
        for (uint8_t full=0;full<2;++full) {
            start(n*900);
            uint8_t h=reach_hex(n),ore=n-PLACES;
            act(ACT_TRAVEL,h,OKAY);
            R.inventory[ore]=98;
            uint8_t wage=reach_wage(h);
            R.inventory[ore]=99;
            if (full) R.cash=65534;
            assert(reach_sample(h)==ore && reach_wage(h)==(full ? 1 : wage+3));
            act(ACT_EXPLORE,h,OKAY);
            assert(reach_seen(h) && R.act_value==(full ? 1 : wage+3));
            assert(R.inventory[ore]==99 && R.act_good==NONE);
            act(ACT_CHARTER,n,OKAY);
        }
    }
}

/* Isolate freight from the rest of the economy to count the exact goods
 * and payments per shift, then change the network with normal commands. */
static void due(uint8_t n,uint8_t period)
{
    assert(reach_frequency(n)==period);
    memset(R.inventory,0,sizeof R.inventory);
    R.inventory[TONIC]=R.inventory[COIL]=20;
    R.insight=R.agitation=0;
    R.cash=500;
    uint16_t begin=R.turn;
    uint8_t price=reach_value(n);
    for (uint8_t i=0;i<60;++i) {
        ++R.turn;
        uint16_t cash=R.cash;
        uint8_t pays=period && R.turn%period==n%period;
        reach_shift();
        assert(R.cash==cash+price*pays);
    }
    uint8_t count=period ? 60/period : 0;
    assert(R.turn==begin+60 && R.cash==500+count*price);
    for (uint8_t k=0;k<RAW;++k) assert(R.inventory[k]==(k+PLACES==n ? count : 0));
    assert(R.inventory[TONIC]==20-(n>=11 && n<=13 ? count : 0));
    assert(R.inventory[COIL]==20-(n>=17 ? count : 0));
    assert(R.insight==(n>=17 && count ? 9 : 0));
    assert(R.agitation==(n>=17 ? count : 0));
    orders+=count;
}

static void service(uint8_t n)
{
    start(0x731u+n);
    uint8_t h=reach_hex(n);
    act(ACT_TRAVEL,h,OKAY);
    act(ACT_EXPLORE,h,OKAY);
    act(ACT_CHARTER,n,OKAY);
    if (!reach_running(n)) act(ACT_SERVICE,n,OKAY);
    due(n,0);
    act(ACT_CONNECT,rail_pair(n,HOME_PIT),OKAY);
    act(ACT_CONNECT,rail_pair(HOME_PIT,RELAY),OKAY);
    due(n,0);
    act(ACT_CONNECT,rail_pair(RELAY,CITY),OKAY);
    due(n,5);
    act(ACT_CONNECT,rail_pair(HOME_PIT,CITY),OKAY);
    due(n,4);
    act(ACT_CONNECT,rail_pair(n,CITY),OKAY);
    due(n,3);
    act(ACT_SERVICE,n,OKAY);
    Realm parked=R;
    reach_shift();
    assert(!memcmp(&parked,&R,sizeof R));
    act(ACT_SERVICE,n,OKAY);
    act(ACT_LIFT_LINE,rail_pair(n,CITY),OKAY);
    due(n,4);
    act(ACT_LIFT_LINE,rail_pair(n,HOME_PIT),OKAY);
    assert(reach_running(n) && reach_charter(n));
    due(n,0);
    act(ACT_CONNECT,rail_pair(n,CITY),OKAY);
    due(n,3);
    R.turn=n+300;
    R.cash=65535;
    R.inventory[TONIC]=R.inventory[COIL]=12;
    if (n<11) R.inventory[n-PLACES]=99;
    R.agitation=255;
    Realm full=R;
    reach_shift();
    assert(!memcmp(&full,&R,sizeof R));
    if ((n>=11 && n<14) || n>=17) {
        R.cash=0;
        R.inventory[TONIC]=R.inventory[COIL]=0;
        reach_shift();
        assert(!R.cash && R.agitation==255);
        if (n>=17) {
            R.inventory[COIL]=1;
            reach_shift();
            assert(!R.inventory[COIL] && R.cash==R.price[COIL]+13 && R.agitation==255);
        }
    }
}

int main(void)
{
    for (uint32_t seed=0;seed<65536u;++seed) plan((uint16_t)seed);
    unsigned fewest=ATLAS_SIZE;
    for (uint8_t n=PLACES;n<STATIONS;++n) {
        unsigned variety=0;
        for (unsigned i=HEXES;i<ATLAS_SIZE;++i) variety+=addresses[i][n];
        if (variety<fewest) fewest=variety;
    }
    assert(fewest>=80);
    assert(reach_cell(ATLAS_COLS,0)==NONE && reach_cell(0,ATLAS_ROWS)==NONE);
    assert(reach_x(ATLAS_SIZE)==NONE && reach_y(ATLAS_SIZE)==NONE);
    assert(reach_node(ATLAS_SIZE)==NONE && reach_terrain(ATLAS_SIZE)==NONE);
    assert(reach_hex(STATIONS)==NONE && !reach_seen(ATLAS_SIZE));
    assert(campaign_distance(NONE,0)==NONE && campaign_turns(0,NONE)==NONE);
    survey();
    caps();
    for (uint8_t n=PLACES;n<STATIONS;++n) service(n);
    printf("Reach: 65536 seeds x %u hexes, min %u locations per enterprise, terrain",ATLAS_SIZE,fewest);
    for (uint8_t k=0;k<8;++k) printf(" %u..%u",least[k],most[k]);
    printf(". %u surveys, %u charters, %u timed deliveries, controls and caps OK.\n",visits,stops,orders);
    return 0;
}
