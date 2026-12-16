/* Compare live quotes and the pruned survey to an exhaustive reference. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "rail.h"
#include "reach.h"

#ifdef NDEBUG
#error Keep assertions enabled
#endif

Realm realm;
enum { FAR=99 };
static uint8_t distance[STATIONS][STATIONS], base[RAIL_PAIRS];

uint8_t campaign_next(void)
{
    ++R.turn;
    rail_shift();
    return OKAY;
}

static void build(uint8_t a,uint8_t b)
{
    assert(rail_order(ACT_CONNECT,rail_pair(a,b))==OKAY);
}

static void distances(void)
{
    for (uint8_t a=0;a<STATIONS;++a)
        for (uint8_t b=0;b<STATIONS;++b)
            distance[a][b]=a==b ? 0u : rail_linked(a,b) ? 1u : FAR;
    for (uint8_t k=0;k<STATIONS;++k)
        for (uint8_t a=0;a<STATIONS;++a)
            for (uint8_t b=0;b<STATIONS;++b) {
                unsigned route=distance[a][k]+distance[k][b];
                if (route<distance[a][b]) distance[a][b]=route;
            }
}

static unsigned saving(unsigned a,unsigned b,unsigned rank)
{
    return a==CITY || b==CITY ? rank : 0u;
}

static uint8_t reference(unsigned from,unsigned to,unsigned rank)
{
    if (distance[from][to]!=FAR) return NONE;
    unsigned cheapest=NONE, shortest=FAR;
    uint8_t best=NONE;
    for (unsigned b=1;b<STATIONS;++b)
        for (unsigned a=0;a<b;++a) {
            uint8_t pair=rail_pair(a,b);
            unsigned ab=distance[from][a]+distance[b][to];
            unsigned ba=distance[from][b]+distance[a][to];
            unsigned legs=ab<ba ? ab : ba;
            if (legs>=FAR) continue;
            unsigned cost=base[pair]-saving(a,b,rank);
            if (cost<cheapest || (cost==cheapest && legs<shortest)) {
                best=pair;
                cheapest=cost;
                shortest=legs;
            }
        }
    assert(best!=NONE);
    return best;
}

static unsigned sweep(unsigned rank)
{
#ifdef MINE_HOURS
    HRS.science[HX_LOGISTICS]=rank;
#else
    assert(!rank);
#endif
    Realm prior=R;
    unsigned changed=0;
    for (uint8_t b=1;b<STATIONS;++b)
        for (uint8_t a=0;a<b;++a) {
            uint8_t pair=rail_pair(a,b);
            unsigned discount=saving(a,b,rank), cost=base[pair]-discount;
            RailQuote quote;
            assert(rail_quote(pair,&quote));
            assert(quote.price==cost && quote.salvage==cost/3u);
#ifdef MINE_HOURS
            assert(quote.terminal_discount==discount);
#endif
            assert(rail_price(a,b)==cost && rail_price(b,a)==cost);
            uint8_t best=reference(a,b,rank);
            assert(rail_bridge(pair)==best);
            changed+=best!=reference(a,b,0);
        }
    assert(!memcmp(&prior,&R,sizeof R));
    return changed;
}

static void init(uint16_t seed)
{
    static const uint8_t posts[]={23,8,12,25,15,17,30,3};
    memset(&R,0,sizeof R);
    R.seed=seed;
    R.cash=32000;
    memcpy(R.posts,posts,sizeof posts);
    for (uint8_t b=1;b<STATIONS;++b)
        for (uint8_t a=0;a<b;++a) {
            uint8_t x[RAIL_PATH],y[RAIL_PATH];
            uint8_t cells=rail_trace(a,b,x,y);
            assert(cells>=2);
            unsigned cost=10+3*(cells-1u);
            for (uint8_t i=1;i+1u<cells;++i) {
                uint8_t ground=reach_terrain(reach_cell(x[i],y[i]));
                if (ground==WOOD || ground==FEN) cost+=2;
                if (ground==CRAG || ground==RIVER || ground==RIFT) cost+=4;
            }
            base[rail_pair(a,b)]=cost;
        }
}

int main(void)
{
#ifdef MINE_HOURS
    const unsigned ranks=HOURS_LEVELS+1u;
#else
    const unsigned ranks=1;
#endif
    unsigned changed=0,maps=0;
    for (uint16_t seed=0;seed<12;++seed) {
        init(seed*5689u+0x51a7u);
        for (uint8_t stride=2;stride<=5;++stride) {
            for (uint8_t i=0;i+stride<STATIONS;++i)
                if (!rail_linked(i,i+stride) && i%stride!=1u) build(i,i+stride);
            distances();
            for (unsigned rank=0;rank<ranks;++rank) changed+=sweep(rank);
            ++maps;
        }
    }
    init(0x51a7u);
#ifdef MINE_HOURS
    assert(changed);
    HRS.science[HX_LOGISTICS]=HOURS_LEVELS;
#endif
    uint8_t pair=rail_pair(CITY,RELAY),price=base[pair]-(ranks-1u);
    assert(base[pair]==20u);
    R.cash=price-1u;
    assert(rail_order(ACT_CONNECT,pair)==SHORT_CASH && !R.turn && !rail_count());
    R.cash=price;
    assert(rail_order(ACT_CONNECT,pair)==OKAY && R.turn==1u);
    assert(R.cash==1u && R.expenses==price && R.receipts==1u && R.act_cost==price && rail_income()==1u);
    assert(rail_order(ACT_CONNECT,pair)==ALREADY && R.turn==1u);
    assert(rail_order(ACT_LIFT_LINE,pair)==OKAY && R.turn==2u);
    assert(R.cash==1u+price/3u && R.act_value==price/3u && !rail_income() && rail_sane());
    assert(rail_order(ACT_LIFT_LINE,pair)==BAD_SITE && R.turn==2u);
    printf("{\"maps\":%u,\"ranks\":%u,\"quote_and_bridge_comparisons\":%u,\"discount_changed_bridge\":%u}\n",
           maps,ranks,maps*ranks*RAIL_PAIRS,changed);
    return 0;
}
