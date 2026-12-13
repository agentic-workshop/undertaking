/* ONO-138. Host scenarios only. See README.md for assumptions. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "album.h"
#include "rail.h"
#include "reach.h"

#ifdef NDEBUG
#error Run with assertions enabled
#endif

Album album;

enum { HOSPICE=8, ABBEY=10, WINDOW=60 };
typedef struct {
    unsigned via, changes, trip, train4, train8, train10, period8, period10, fares;
} Outcome;

static void active_charter(unsigned station)
{
    unsigned bit=reach_hex(station)-HEXES;
    R.outer[bit>>3]|=1u<<(bit&7);
    R.contracts[0]|=1u<<(station-PLACES);
    R.freight[0]|=1u<<(station-PLACES);
    assert(reach_sane() && reach_running(station));
}

static void sign_line(unsigned pair)
{
    unsigned turn=R.turn;
    assert(rail_order(ACT_CONNECT,pair)==OKAY);
    assert(R.turn==turn+1 && rail_sane());
}

/* Isolate fares and raw goods from every other business. A 60-shift
 * period samples whole cycles at all three possible service speeds. */
static void check_receipts(Outcome o)
{
    active_charter(ABBEY);
    R.inventory[CINDER]=R.inventory[ICHOR]=0;
    unsigned cash=R.cash;
    for (unsigned i=0;i<WINDOW;++i) {
        ++R.turn;
        rail_shift();
        reach_shift();
    }
    assert(R.inventory[CINDER]==WINDOW/o.period8);
    assert(R.inventory[ICHOR]==WINDOW/o.period10);
    assert(R.cash==cash+WINDOW*o.fares);
}

static Outcome try_line(const Realm *branch,unsigned pair,unsigned edge,unsigned price)
{
    memcpy(&R,branch,sizeof R);
    uint8_t path[STATIONS],paid[STATIONS];
    unsigned n=rail_route(pair,edge,path);
    assert(n>=2 && n<=4 && path[0]==CITY && path[n-1]==HOSPICE);
    assert((n==2 && path[1]==HOSPICE) || (n==3 && path[1]==ABBEY)
           || (n==4 && path[1]==RELAY && path[2]==ABBEY));
    RailQuote q;
    assert(rail_quote(edge,&q) && q.price==price);
    assert(!q.before.fares && !q.old_orders && q.new_orders==1);
    assert(q.after.fares==1 && q.after.stops==3 && !q.after.loops);
    assert(!memcmp(&R,branch,sizeof R));
    sign_line(edge);
    assert(R.act_cost==price && rail_count()==3 && rail_income()==q.after.fares);
    assert(R.receipts==branch->receipts+1 && R.cash==branch->cash-price+1);
    assert(rail_route(pair,NONE,paid)==n && !memcmp(path,paid,n));
    Outcome o={path[1],n-2,campaign_turns(reach_hex(CITY),reach_hex(HOSPICE)),
               rail_service(CITY,RELAY),rail_service(CITY,HOSPICE),
               rail_service(CITY,ABBEY),reach_frequency(HOSPICE),
               reach_frequency(ABBEY),rail_income()};
    assert(o.train8==n-1 && o.train4==5-n && o.train10==(n==3 ? 1u : 2u));
    assert(o.period8==o.train8+2 && o.period10==o.train10+2);
    check_receipts(o);
    return o;
}

static void compare(unsigned seed)
{
    campaign_start((uint16_t)seed);
    R.ready=1;
    R.cash=4096;
    sign_line(rail_pair(HOSPICE,ABBEY));
    sign_line(rail_pair(ABBEY,RELAY));
    active_charter(HOSPICE);
    R.turn=18;
    assert(rail_count()==2 && !rail_income() && !reach_frequency(HOSPICE));
    unsigned pair=rail_pair(CITY,HOSPICE);
    uint8_t path[STATIONS];
    assert(pair==33 && !rail_route(pair,NONE,path));
    Realm branch;
    memcpy(&branch,&R,sizeof R);
    unsigned road=campaign_turns(reach_hex(CITY),reach_hex(HOSPICE));
    unsigned direct=rail_price(CITY,HOSPICE),relay=rail_price(CITY,RELAY);
    unsigned abbey=rail_price(CITY,ABBEY),edge=rail_bridge(pair);
    /* Independent three-bid check, shorter journey wins on equal cost. */
    unsigned expected=direct<=abbey && direct<=relay ? HOSPICE : abbey<=relay ? ABBEY : RELAY;
    assert(edge==rail_pair(CITY,expected) && !memcmp(&R,&branch,sizeof R));
    unsigned best=rail_price(rail_from(edge),rail_to(edge));
    Outcome express=try_line(&branch,pair,pair,direct);
    assert(express.trip==1 && express.train8==1 && express.train4==3 && express.train10==2);
    Outcome o=try_line(&branch,pair,edge,best);
    assert(o.via==expected && best<=direct && o.trip==(road<o.train8 ? road : o.train8));
    if (seed==0x51a7) assert(direct==35 && best==20 && edge==14 && o.changes==2);
    printf("%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u\n",
           seed,direct,best,o.via,o.changes,direct-best,relay,abbey,road,o.trip,
           o.train4,o.train8,o.train10,o.period8,o.period10,o.fares);
}

int main(void)
{
    puts("seed,direct,best,via,changes,saved,relay,abbey,road,trip,train4,train8,train10,period8,period10,fares");
    for (unsigned seed=0;seed<65536u;++seed) compare(seed);
    return ferror(stdout) || fflush(stdout)!=0;
}
