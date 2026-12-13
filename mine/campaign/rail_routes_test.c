/* ONO-130. Host reference uses all-pairs distances, then greedily takes
 * the lowest numbered stop that can finish in the remaining legs. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "album.h"
#include "rail.h"
#include "reach.h"

#ifdef NDEBUG
#error Keep assertions enabled for route tests
#endif

Album album;
enum { FAR=99, GUARD=0xa5 };
static uint8_t paid[RAIL_PAIRS],price[RAIL_PAIRS];
static uint8_t line[STATIONS][STATIONS],dist[STATIONS][STATIONS];
static unsigned maps,bridges,routes,tied_legs,tied_lines,largest,longest;

static void begin(uint16_t seed)
{
    campaign_start(seed);
    memset(paid,0,sizeof paid);
    unsigned k=0;
    for (unsigned b=1;b<STATIONS;++b) for (unsigned a=0;a<b;++a,++k) {
        line[a][b]=line[b][a]=k;
        /* Use the survey cells, with the construction tariff applied here. */
        static const uint8_t charge[]={0,2,4,4,0,2,0,4};
        uint8_t x[RAIL_PATH],y[RAIL_PATH],n=rail_trace(a,b,x,y);
        assert(n>=2 && n<=RAIL_PATH);
        price[k]=10+3*(n-1);
        for (unsigned i=1;i+1<n;++i) {
            uint8_t ground=reach_terrain(reach_cell(x[i],y[i]));
            assert(ground<=RIFT);
            price[k]+=charge[ground];
        }
    }
    assert(k==RAIL_PAIRS);
}

static void build(unsigned a,unsigned b)
{
    unsigned edge=line[a][b];
    assert(a!=b && !paid[edge]);
    R.ready=1;
    R.cash=4096;
    assert(rail_order(ACT_CONNECT,edge)==OKAY);
    paid[edge]=1;
}

static void matrix(unsigned toggle)
{
    for (unsigned a=0;a<STATIONS;++a) for (unsigned b=0;b<STATIONS;++b) {
        unsigned edge=line[a][b];
        dist[a][b]=a==b ? 0 : (paid[edge]^(edge==toggle)) ? 1 : FAR;
    }
    for (unsigned k=0;k<STATIONS;++k) for (unsigned a=0;a<STATIONS;++a) {
        for (unsigned b=0;b<STATIONS;++b) {
            unsigned n=dist[a][k]+dist[k][b];
            if (n<dist[a][b]) dist[a][b]=n;
        }
    }
}

/* Enumerate all unordered edges, allowing either orientation. Count
 * minimum price ties where one more comparison makes a difference. */
static unsigned reference(unsigned from,unsigned to)
{
    if (dist[from][to]!=FAR) return NONE;
    unsigned best=NONE,legs=FAR,cost=NONE,count=0,equal=0,more=0;
    for (unsigned b=1;b<STATIONS;++b) for (unsigned a=0;a<b;++a) {
        unsigned ab=dist[from][a]+1+dist[b][to],ba=dist[from][b]+1+dist[a][to];
        unsigned n=ab<ba ? ab : ba,edge=line[a][b];
        if (n>=FAR) continue;
        assert(!paid[edge]);
        ++count;
        if (price[edge]>cost) continue;
        if (price[edge]<cost) {
            cost=price[edge];
            legs=FAR;
            more=equal=0;
        } else if (n!=legs) more=1;
        if (n<legs) {
            best=edge;
            legs=n;
            equal=0;
        } else if (n==legs) equal=1;
    }
    assert(best!=NONE && count<=100);
    if (count>largest) largest=count;
    tied_legs+=more;
    tied_lines+=equal;
    return best;
}

static void itinerary(unsigned a,unsigned b,unsigned toggle)
{
    uint8_t path[STATIONS+2];
    memset(path,GUARD,sizeof path);
    unsigned n=rail_route(line[a][b],toggle,path+1);
    assert(n==(dist[a][b]==FAR ? 0u : dist[a][b]+1u));
    assert(path[0]==GUARD);
    for (unsigned i=n+1;i<sizeof path;++i) assert(path[i]==GUARD);
    for (unsigned i=1;i<=n;++i) {
        assert(path[i]==a);
        if (a==b) break;
        unsigned next=0;
        while (next<STATIONS && (dist[a][next]!=1 || dist[next][b]+1!=dist[a][b])) ++next;
        assert(next<STATIONS);
        a=next;
    }
    if (n) assert(a==b);
    if (n>longest) longest=n;
    ++routes;
}

static void sweep(void)
{
    assert(rail_sane());
    Realm before=R;
    matrix(NONE);
    for (unsigned b=1;b<STATIONS;++b) for (unsigned a=0;a<b;++a) {
        assert(rail_bridge(line[a][b])==reference(a,b));
        assert(!memcmp(&R,&before,sizeof R));
        ++bridges;
    }
    /* Every requested pair crossed with every possible edit, including
     * removing a paid line midway through a trip or adding a shortcut. */
    for (unsigned i=0;i<=RAIL_PAIRS;++i) {
        unsigned toggle=i==RAIL_PAIRS ? NONE : i;
        matrix(toggle);
        for (unsigned b=1;b<STATIONS;++b) for (unsigned a=0;a<b;++a) {
            itinerary(a,b,toggle);
            assert(!memcmp(&R,&before,sizeof R));
        }
    }
    ++maps;
}

static void hospice(void)
{
    begin(0x51a7);
    build(8,10);
    build(10,RELAY);
    Realm before=R;
    uint8_t path[STATIONS],trip[]={CITY,RELAY,10,8};
    unsigned pair=line[CITY][8],edge=rail_bridge(pair);
    assert(edge==14 && price[edge]==20 && price[pair]==35);
    assert(!rail_route(pair,NONE,path));
    assert(rail_route(pair,edge,path)==sizeof trip && !memcmp(trip,path,sizeof trip));
    memset(path,GUARD,sizeof path);
    for (unsigned i=RAIL_PAIRS;i<=NONE;++i) {
        assert(rail_bridge(i)==NONE && !rail_route(i,NONE,path));
        if (i!=NONE) assert(!rail_route(line[8][10],i,path));
    }
    assert(!rail_route(pair,pair,NULL));
    for (unsigned i=0;i<sizeof path;++i) assert(path[i]==GUARD);
    assert(!memcmp(&R,&before,sizeof R));
    sweep();
}

int main(void)
{
    hospice();
    begin(0);
    sweep();
    for (unsigned i=1;i<STATIONS;++i) build(i-1,i);
    sweep();
    assert(longest==STATIONS);
    build(0,STATIONS-1);
    sweep();
    for (unsigned b=1;b<STATIONS;++b) for (unsigned a=0;a<b;++a)
        if (!paid[line[a][b]]) build(a,b);
    sweep();

    /* Two winding chains of varying lengths and independent cycles.
     * Leave some other stations isolated on alternate maps. */
    for (unsigned i=0;i<32;++i) {
        begin((uint16_t)(0x51a7u+i*40503u));
        unsigned split=2+(i%15),end=STATIONS-(i%2)*3;
        for (unsigned j=1;j<end;++j) {
            if (j==split) continue;
            build(((j-1)*7+i)%STATIONS,(j*7+i)%STATIONS);
        }
        if (split>=3) build(i%STATIONS,((split-1)*7+i)%STATIONS);
        if (end>=split+3) build((split*7+i)%STATIONS,((end-1)*7+i)%STATIONS);
        sweep();
    }
    assert(largest==100 && tied_legs && tied_lines);
    printf("PASS rail routes, %u maps, %u bridge requests (up to %u bids), "
           "%u leg ties, %u line ties, %u route checks, longest %u legs\n",
           maps,bridges,largest,tied_legs,tied_lines,routes,longest-1);
    return 0;
}
