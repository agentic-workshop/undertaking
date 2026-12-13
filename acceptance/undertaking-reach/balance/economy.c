/* ONO-117. Matched deeds with actual campaign orders, no state fixtures. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include "album.h"
#include "rail.h"
#include "reach.h"

#ifdef NDEBUG
#error Enable assertions for this host check
#endif

Album album;
enum { ROAD, ORE, PAIR, TIMBER, SPA, LOOP, PLANS };
static const char *const plan[]={"road","ore","pair","timber","spa","loop"};
static unsigned style, orders, jobs, wages, travel;
static unsigned investment, fares, purchases, exports, surplus, sold;

static void act(uint8_t op,uint8_t arg)
{
    unsigned turn=R.turn, tonic=R.inventory[TONIC];
    uint8_t response=campaign_act(op,arg);
    if (response!=OKAY || ++orders>500 || R.turn>160 || R.ending==DEVOURED) {
        fprintf(stderr,"seed %04X %s shift %u order %u/%u reply %u end %u\n",
                R.seed,plan[style],R.turn,op,arg,response,R.ending);
        exit(1);
    }
    if (op==ACT_WORK) { ++jobs; wages+=R.act_value; }
    if (op==ACT_TRAVEL) travel+=R.turn-turn;
    if (op==ACT_CONNECT || op==ACT_CHARTER) investment+=R.act_cost;
    if (op==ACT_BUY_GOOD) purchases+=R.act_cost;
    if (op==ACT_SELL_GOOD) { ++sold; surplus+=R.act_value; }
    if (turn<R.turn && R.inventory[TONIC]<tonic) exports+=tonic-R.inventory[TONIC];
    fares+=(R.turn-turn)*rail_income(); /* New track pays from the signing shift. */
    assert(R.receipts==R.expenses+R.cash);
}

static void fund(unsigned cost)
{
    while (R.cash<cost) act(ACT_WORK,0);
}

static void open_house(uint16_t seed)
{
    sim_init(seed);
    house_reset();
    house_act(UI_A);
    for (unsigned i=0;i<H_FIRST_BREAK+16u && house.page==H_TOWN;++i) house_tick();
    assert(house.page==H_DISPATCH);
    house_act(UI_A);
    house_act(UI_UP);
    house_act(UI_A);
    house_act(UI_DOWN);
    house_act(UI_A);
    assert(house.page==H_OFFER && house.offer==GROWTH_NOTE);
    house_act(UI_A);
    house_act(UI_A);
    assert(sim_repair(SHAFT_X,WORLD_SURFACE_Y)==P_OK);
    house_enter();
    act(ACT_WITHDRAW,0);
    fund(23);
    act(ACT_LOCAL_BUILD,HOME_PIT);
    act(ACT_TRAVEL,R.posts[RED_PIT]);
    fund(campaign_price(RED_PIT));
    act(ACT_BUY,RED_PIT);
    act(ACT_TRAVEL,R.posts[CITY]);
    act(ACT_CREDIT,1);
}

static uint8_t cheapest(uint8_t first)
{
    uint8_t chosen=first;
    for (uint8_t i=first+1;i<first+3;++i)
        if (rail_price(CITY,i)<rail_price(CITY,chosen)) chosen=i;
    return chosen;
}

static void link_stations(uint8_t a,uint8_t b)
{
    fund(rail_price(a,b));
    act(ACT_CONNECT,rail_pair(a,b));
}

static void charter(uint8_t station)
{
    link_stations(CITY,station);
    act(ACT_TRAVEL,reach_hex(station));
    act(ACT_EXPLORE,R.home);
    fund(reach_price(station));
    act(ACT_CHARTER,station);
    if (station>=11 && station<=13) act(ACT_SERVICE,station);
    assert(reach_running(station) && reach_frequency(station)==3);
    act(ACT_TRAVEL,R.posts[CITY]);
}

static void develop(unsigned horizon)
{
    uint8_t timber=cheapest(14),spa=cheapest(11);
    if (style==ORE || style==PAIR) {
        /* Each pit yields a different raw material. Fill the gap. */
        uint8_t missing=3-R.mineral[HOME_PIT]-R.mineral[RED_PIT];
        charter(8+missing);
        if (style==PAIR) charter(8+(missing==CINDER ? SALT : CINDER));
    }
    if (style>=TIMBER) charter(timber);
    if (style>=SPA) {
        /* Send at least one phial even in the election sprint. */
        while (!R.supply[TONIC] || R.cash<R.price[TONIC]) act(ACT_WORK,0);
        act(ACT_BUY_GOOD,TONIC);
        charter(spa);
        if (style==LOOP) link_stations(timber,spa);
        while (!exports) act(ACT_WORK,0);
    }
    assert(rail_sane() && reach_sane());
    if (horizon) assert(R.turn<=horizon);
    while (R.turn<horizon) {
        if (style>=SPA && (R.turn+1)%3==spa%3 && !R.inventory[TONIC] &&
            R.supply[TONIC] && R.cash>=R.price[TONIC]) act(ACT_BUY_GOOD,TONIC);
        act(ACT_WAIT,1);
    }
    if (style>=SPA) {
        act(ACT_SERVICE,spa);
        assert(exports && !R.inventory[TONIC]);
    }
    /* Keep exactly enough raw inputs for one Seal, Coil and Glass.
     * Sell any excess at the actual Exchange bid on the decision date. */
    static const unsigned reserve[]={5,4,1};
    for (uint8_t i=0;i<RAW;++i)
        while (R.inventory[i]>reserve[i]) act(ACT_SELL_GOOD,i);
}

static void obtain(uint8_t good)
{
    if (R.inventory[good]) return;
    if (good<RAW) {
        while (!R.supply[good] || R.cash<R.price[good]) act(ACT_WORK,0);
        act(ACT_BUY_GOOD,good);
    } else {
        obtain(campaign_supplies(good,0));
        obtain(campaign_supplies(good,1));
        fund(4);
        act(ACT_MAKE,good-GLASS);
    }
}

static void stand(void)
{
    fund(20); act(ACT_STUDY,0);
    fund(35); act(ACT_STUDY,0);
    obtain(SEAL);
    obtain(COIL);
    obtain(GLASS);
    for (unsigned w=0;w<3;++w) {
        fund(campaign_price(DISTRICT+w));
        act(ACT_BUY,DISTRICT+w);
    }
    while (campaign_count(N_VOTES)<3 || R.cash<campaign_surety()) {
        fund(campaign_surety());
        for (uint8_t w=0;w<3;++w) {
            uint8_t id=DISTRICT+w;
            if (R.site[id].fault) { fund(campaign_bill(id)); act(ACT_REPAIR,id); }
            if (R.votes[w]<3) {
                fund(campaign_canvass_price(w));
                if (!R.site[id].fault) act(ACT_CANVASS,w);
            }
        }
    }
    act(ACT_STAND,0);
    assert(R.victory);
}

int main(void)
{
    puts("seed,map,sleeper,horizon,plan,start,capital,fares,market,turn,travel,jobs,wages,"
         "cash,residual,clock,exports,units,surplus,pre,post");
    /* Odd stride, paired by seed across every plan and both timetables. */
    for (unsigned i=0;i<1024;++i) for (unsigned h=0;h<=64;h+=64) for (style=0;style<PLANS;++style) {
        orders=jobs=wages=travel=investment=fares=purchases=exports=sold=surplus=0;
        open_house((uint16_t)(0x51a7u+i*40503u));
        develop(h);
        unsigned start=R.turn, purse=R.cash;
        stand();
        int residual=(int)R.cash-R.debt-house.balance-(int)wages;
        printf("%04X,%u,%u,%u,%s,%u,%u,%u,%u,%u,%u,%u,%u,%u,%d,%u,%u,%u,%u,%u,%u\n",
               R.seed,R.map,R.sleeper,h,plan[style],start,investment,fares,purchases,
               R.turn,travel,jobs,wages,R.cash,residual,R.clock,exports,sold,surplus,purse-surplus,purse);
        act(ACT_TRAVEL,R.posts[PEAK]);
        act(ACT_RITE,SEALED);
        for (unsigned j=0;j<3;++j) act(ACT_ADVANCE,0);
        assert(R.ending==SEALED);
    }
    return 0;
}
