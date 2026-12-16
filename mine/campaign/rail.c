/* The Saint Orra permanent way. A crossing in open country is not a
 * junction. Two lines exchange passengers only at a common terminus.
 * Every possible connection fits in one unsigned byte on the order book. */
#include <string.h>
#include "rail.h"
#include "reach.h"

enum { GROUPS=STATIONS/2, LINES=GROUPS, FARES=GROUPS+1, TABLE=GROUPS+2 };
static const uint8_t first[STATIONS]={
    0,0,1,3,6,10,15,21,28,36,45,55,66,78,91,105,120,136,153,171
};
static const uint8_t mask[8]={1,2,4,8,16,32,64,128};
typedef char RailFits[STATIONS==20 && RAIL_PAIRS==STATIONS*(STATIONS-1)/2 &&
    sizeof R.rail==(RAIL_PAIRS+7)/8 && sizeof R.rail_data==TABLE &&
    ATLAS_COLS+ATLAS_ROWS/2<=RAIL_PATH ? 1 : -1];

static uint8_t pair_of(uint8_t a,uint8_t b)
{
    return a<b ? first[b]+a : first[a]+b;
}

static uint8_t terminus(uint8_t pair)
{
    uint8_t n=STATIONS-1;
    while (first[n]>pair) --n;
    return n;
}

static uint8_t direct(uint8_t pair)
{
    return (R.rail[pair>>3]&mask[pair&7u])!=0;
}

uint8_t rail_pair(uint8_t a,uint8_t b) MINE_BANKED
{
    if (a>=STATIONS || b>=STATIONS || a==b) return NONE;
    return pair_of(a,b);
}

uint8_t rail_from(uint8_t pair) MINE_BANKED
{
    return pair<RAIL_PAIRS ? pair-first[terminus(pair)] : NONE;
}

uint8_t rail_to(uint8_t pair) MINE_BANKED
{
    return pair<RAIL_PAIRS ? terminus(pair) : NONE;
}

uint8_t rail_linked(uint8_t a,uint8_t b) MINE_BANKED
{
    return a<STATIONS && b<STATIONS && a!=b && direct(pair_of(a,b));
}

static uint8_t group(const uint8_t *table,uint8_t station)
{
    uint8_t word=table[station>>1];
    return station&1u ? word>>4 : word&15u;
}

static uint8_t joined(const uint8_t *table,uint8_t a,uint8_t b)
{
    uint8_t id=group(table,a);
    return id && id==group(table,b);
}

uint8_t rail_connected(uint8_t a,uint8_t b) MINE_BANKED
{
    return a<STATIONS && b<STATIONS && a!=b && joined(R.rail_data,a,b);
}

uint8_t rail_city(uint8_t station) MINE_BANKED
{
    return station<STATIONS && station!=CITY && joined(R.rail_data,station,CITY);
}

uint8_t rail_count(void) MINE_BANKED { return R.rail_data[LINES]; }
uint8_t rail_income(void) MINE_BANKED { return R.rail_data[FARES]; }

/* Seasonal tickets are sold in Saint Orra. The first two circuits in
 * its component add one department each to the night service. Branches
 * count a destination once however many ways a passenger can reach it.
 *
 * Components are numbered on creation. Each new one uses at least two
 * untouched stations, so ten labels suffice. Rebuild only for an order,
 * a quote or save validation. Normal shifts consume the twelve-byte
 * table, including in the remote copies of the holding accounts. */
static void survey(uint8_t toggle,uint8_t *table,Railway *sheet)
{
    uint8_t ids[STATIONS]={0},rings[GROUPS+1]={0};
    uint8_t highest=0,total=0,edge=0;
    for (uint8_t b=1;b<STATIONS;++b) {
        for (uint8_t a=0;a<b;++a,++edge) {
            if (direct(edge)==(edge==toggle)) continue;
            ++total;
            uint8_t ga=ids[a],gb=ids[b];
            if (!ga) {
                if (!gb) gb=ids[b]=++highest;
                ids[a]=gb;
            } else if (!gb) ids[b]=ga;
            else if (ga==gb) ++rings[ga];
            else {
                rings[ga]+=rings[gb];
                for (uint8_t i=0;i<=b;++i) if (ids[i]==gb) ids[i]=ga;
            }
        }
    }
    uint8_t city=ids[CITY], destinations=0, circuits=rings[city];
    if (city) {
        for (uint8_t i=0;i<STATIONS;++i) if (ids[i]==city && i!=CITY) ++destinations;
    }
    uint8_t fares=(destinations+2u)/3u+(circuits<2u ? circuits : 2u);
    for (uint8_t i=0;i<GROUPS;++i)
        table[i]=ids[i*2u]|(ids[i*2u+1u]<<4);
    table[LINES]=total;
    table[FARES]=fares;
    if (sheet) {
        sheet->lines=total;
        sheet->stops=destinations;
        sheet->loops=circuits;
        sheet->fares=fares;
    }
}

void rail_ledger(Railway *sheet) MINE_BANKED
{
    uint8_t table[TABLE];
    survey(NONE,table,sheet);
}

uint8_t rail_sane(void) MINE_BANKED
{
    uint8_t table[TABLE];
    if (R.rail[23]&0xc0u) return 0;
    survey(NONE,table,0);
    return memcmp(R.rail_data,table,TABLE)==0;
}

static uint8_t transfer(uint8_t a,uint8_t b)
{
    for (uint8_t i=0;i<STATIONS;++i) {
        if (i!=a && i!=b && direct(pair_of(a,i)) && direct(pair_of(i,b))) return i;
    }
    return NONE;
}

/* A single engine takes one shift, one change takes two. Longer
 * journeys use a night sleeper at three shifts. Only the line between
 * a and b can change in a quotation, so any intermediate remains valid. */
static uint8_t service(const uint8_t *table,uint8_t a,uint8_t b,uint8_t change)
{
    if (!joined(table,a,b)) return 0;
    if (direct(pair_of(a,b))!=change) return 1;
    return transfer(a,b)==NONE ? 3 : 2;
}

uint8_t rail_service(uint8_t a,uint8_t b) MINE_BANKED
{
    if (a>=STATIONS || b>=STATIONS || a==b) return 0;
    return service(R.rail_data,a,b,0);
}

uint8_t rail_trip(uint8_t start_hex,uint8_t end_hex,uint8_t road) MINE_BANKED
{
    if (road<2u || !R.rail_data[LINES]) return road;
    uint8_t a=reach_node(start_hex),b=reach_node(end_hex);
    if (a>=STATIONS || b>=STATIONS || a==b) return road;
    uint8_t train=service(R.rail_data,a,b,0);
    return train && train<road ? train : road;
}

/* Shortest paths on odd-offset rows. Accumulate the two axial
 * differences with opposing half-step ties. When both move in the
 * same direction exactly one advances on each hex. When they oppose,
 * one always advances. At the map edge a tie can fall outside by one
 * column, so choose the equally short inside step instead. */
static uint8_t trace(uint8_t a,uint8_t b,uint8_t *x,uint8_t *y)
{
    if (a>=STATIONS || b>=STATIONS || a==b) return 0;
    uint8_t start=reach_hex(a<b ? a : b),end=reach_hex(a<b ? b : a);
    uint8_t row=reach_y(start),last=reach_y(end);
    int8_t q=(int8_t)reach_x(start)-(int8_t)(row>>1);
    int8_t dq=(int8_t)reach_x(end)-(int8_t)(last>>1)-q;
    int8_t dr=(int8_t)last-(int8_t)row;
    int8_t sq=dq<0 ? -1 : 1, sr=dr<0 ? -1 : 1;
    uint8_t u=dq<0 ? -dq : dq, v=dr<0 ? -dr : dr;
    uint8_t n=sq==sr ? u+v : (u>v ? u : v);
    if (!n || n>=RAIL_PATH) return 0;
    uint8_t eq=n>>1,er=(n-1u)>>1;
    for (uint8_t i=0;;++i) {
        int8_t col=q+(int8_t)(row>>1);
        x[i]=col<0 ? 0 : col>=ATLAS_COLS ? ATLAS_COLS-1 : col;
        y[i]=row;
        if (i==n) return n+1u;
        eq+=u;
        er+=v;
        if (eq>=n) { eq-=n; q+=sq; }
        if (er>=n) { er-=n; row+=sr; }
    }
}

uint8_t rail_trace(uint8_t a,uint8_t b,uint8_t *x,uint8_t *y) MINE_BANKED
{
    return trace(a,b,x,y);
}

/* The terminal charge covers earthworks at both stations. Only the
 * intervening cells need clearing, drainage, bridges or a rock cut. */
enum { TERMINALS=10, TRACK=3 };
static uint8_t terminal_discount(void)
{
#ifdef MINE_HOURS
    return hours_level(HX_LOGISTICS);
#else
    return 0;
#endif
}

static uint8_t tender(uint8_t a,uint8_t b,uint8_t discount,RailQuote *quote)
{
    uint8_t x[RAIL_PATH],y[RAIL_PATH];
    uint8_t n=trace(a,b,x,y);
    if (!n) return 0;
    uint8_t span=n-1u, works=0;
    for (uint8_t i=1;i<span;++i) {
        uint8_t ground=reach_terrain(reach_cell(x[i],y[i]));
        if (ground==WOOD || ground==FEN) works+=2;
        if (ground==CRAG || ground==RIVER || ground==RIFT) works+=4;
    }
    if (a!=CITY && b!=CITY) discount=0;
    uint8_t cost=TERMINALS+TRACK*span+works-discount;
    if (quote) {
        quote->distance=span;
        quote->works=works;
        quote->price=cost;
        quote->salvage=cost/3u;
#ifdef MINE_HOURS
        quote->terminal_discount=discount;
#endif
    }
    return cost;
}

uint8_t rail_price(uint8_t a,uint8_t b) MINE_BANKED
{
    return tender(a,b,terminal_discount(),0);
}

/* A breadth-first walk marks each stop once. For an itinerary, keep
 * predecessors and stop at the first arrival (station number breaks
 * ties). For a whole component, keep distances from its endpoint. */
static uint8_t walk(uint8_t start,uint8_t goal,uint8_t toggle,uint8_t *queue,uint8_t *mark)
{
    uint8_t tail=1;
    mark[start]=0;
    queue[0]=start;
    for (uint8_t head=0;head<tail;++head) {
        uint8_t a=queue[head];
        for (uint8_t b=0;b<STATIONS;++b) {
            if (mark[b]!=NONE) continue;
            uint8_t edge=pair_of(a,b);
            if (direct(edge)==(edge==toggle)) continue;
            mark[b]=goal==NONE ? mark[a]+1u : a;
            queue[tail++]=b;
            if (b==goal) return tail;
        }
    }
    return tail;
}

uint8_t rail_route(uint8_t pair,uint8_t toggle,uint8_t *path) MINE_BANKED
{
    if (pair>=RAIL_PAIRS || (toggle!=NONE && toggle>=RAIL_PAIRS) || !path) return 0;
    uint8_t end=terminus(pair),start=pair-first[end];
    if (direct(pair)!=(pair==toggle)) {
        path[0]=start;
        path[1]=end;
        return 2;
    }
    uint8_t queue[STATIONS],prev[STATIONS];
    memset(prev,NONE,sizeof prev);
    walk(start,end,toggle,queue,prev);
    if (prev[end]==NONE) return 0;

    /* Reuse the spent queue to reverse the chain. */
    uint8_t n=0;
    while (end!=start) {
        queue[n++]=end;
        end=prev[end];
    }
    path[0]=start;
    for (uint8_t i=1;i<=n;++i) path[i]=queue[n-i];
    return n+1u;
}

uint8_t rail_bridge(uint8_t pair) MINE_BANKED
{
    if (pair>=RAIL_PAIRS) return NONE;
    uint8_t end=terminus(pair),start=pair-first[end];
    uint8_t queue[STATIONS],legs[STATIONS];
    memset(legs,NONE,sizeof legs);
    uint8_t left=walk(start,NONE,NONE,queue,legs);
    if (legs[end]!=NONE) return NONE;

    /* Disjoint components fit side by side in one queue and one table.
     * The new crossing adds the same one leg to every candidate. */
    uint8_t total=left+walk(end,NONE,NONE,queue+left,legs);
    if (total==2) return pair;

    /* Cache axial coordinates for larger auctions. If any of the three
     * cube deltas exceeds the affordable span, even bare track costs
     * too much. Tiny components cost less to survey directly. */
    int8_t q[STATIONS],r[STATIONS];
    uint8_t cache=total>5;
    if (cache) for (uint8_t i=0;i<total;++i) {
        uint8_t hex=reach_hex(queue[i]);
        r[i]=reach_y(hex);
        q[i]=(int8_t)reach_x(hex)-(r[i]>>1);
    }
    uint8_t best=NONE,price=NONE,length=NONE,discount=terminal_discount();
    int8_t limit=RAIL_PATH;
    for (uint8_t i=0;i<left;++i) {
        uint8_t a=queue[i];
        for (uint8_t j=left;j<total;++j) {
            if (cache) {
                int8_t dq=q[i]-q[j],dr=r[i]-r[j],ds=dq+dr;
                if (dq>limit || dq<-limit || dr>limit || dr<-limit || ds>limit || ds<-limit) continue;
            }
            uint8_t b=queue[j],cost=tender(a,b,discount,0);
            if (!cost || cost>price) continue;
            uint8_t distance=legs[a]+legs[b],edge=pair_of(a,b);
            if (cost==price && (distance>length || (distance==length && edge>=best))) continue;
            best=edge;
            price=cost;
            /* Even an Orra terminal at the full discount cannot make
             * a longer span cheaper. Keep ties for the leg comparison. */
            limit=(cost+discount-TERMINALS)/TRACK;
            length=distance;
        }
    }
    return best;
}

/* Suspended concessions keep their instructions. A new junction can
 * resume several purchases on the same shift, so tell the player before
 * signing. Only count orders they chose to run. */
static uint8_t orders(const uint8_t *table)
{
    uint8_t total=0;
    if (R.freight[0]|R.freight[1]) {
        for (uint8_t i=PLACES;i<STATIONS;++i)
            if (reach_running(i) && joined(table,i,CITY)) ++total;
    }
    return total;
}

uint8_t rail_quote(uint8_t pair,RailQuote *quote) MINE_BANKED
{
    if (pair>=RAIL_PAIRS) return 0;
    uint8_t b=terminus(pair),a=pair-first[b];
    if (!tender(a,b,terminal_discount(),quote)) return 0;
    uint8_t table[TABLE];
    survey(NONE,table,&quote->before);
    quote->old_train=service(table,a,b,0);
    quote->old_orders=orders(table);
    survey(pair,table,&quote->after);
    quote->new_train=service(table,a,b,1);
    quote->new_orders=orders(table);
    quote->via=(quote->old_train==2u || quote->new_train==2u) ? transfer(a,b) : NONE;
    return 1;
}

uint8_t rail_order(uint8_t code,uint8_t pair) MINE_BANKED
{
    if (pair>=RAIL_PAIRS || (code!=ACT_CONNECT && code!=ACT_LIFT_LINE)) return BAD_SITE;
    uint8_t lift=code==ACT_LIFT_LINE;
    if (direct(pair)!=lift) return lift ? BAD_SITE : ALREADY;
    uint8_t b=terminus(pair);
    uint8_t cost=tender(pair-first[b],b,terminal_discount(),0);
    if (!cost) return BAD_SITE;
    if (lift) {
        uint8_t scrap=cost/3u;
        if (scrap>65535u-R.cash) return FULL;
        campaign_gain(scrap);
        R.act_value=scrap;
    } else {
        if (!campaign_enough(cost)) return SHORT_CASH;
        campaign_pay(cost);
        R.act_cost=cost;
    }
    R.rail[pair>>3]^=mask[pair&7u];
    survey(NONE,R.rail_data,0);
    return campaign_next();
}

void rail_shift(void) MINE_BANKED
{
    uint8_t fares=R.rail_data[FARES];
    if (fares) campaign_gain(fares);
}
