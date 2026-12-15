#include "campaign.h"
#include "reach.h"
#include "rail.h"
#ifdef MINE_HOURS
#include "hours/talents.h"
#endif
#include <string.h>

/* Odd rows are half a hex to the right. A place has an address on the
 * inner survey. Each of its 27 other hexes still has a witness. */
static const uint8_t itinerary[CHARTS][PLACES]={
    {23, 8,12,25,15,17,30, 3},
    {11, 2,26,15,19,17,29,31},
    {18, 9,28,24, 8,16, 5,20},
    {16,26, 6, 9,25,18,32,14},
    {15,10,30,23, 7,17,13,32},
    {26, 3,20,19,11,16,31, 7},
    { 8, 0,32,24, 9,17,27,11},
    {12,14,29,22,16,18, 4,34},
    {24, 5,14,15,11,17,29,26},
    {16, 7,27,26, 9,10, 1,23},
    { 9,28,19,12,22,24,13, 3},
    {25,15, 4,11,23,17, 7,33},
    {17,26, 7, 8,18,23,32, 4},
    {15, 2,34,25, 9,24,28,12},
    {19, 3,29,22,10,17, 7,31},
    {10,23,13,12,16,18, 6,30}
};

/* The covered Exchange is a stable landmark. Deal the eight surrounding
 * addresses without replacement using the mixed-radix digits of a separate
 * seed word. The odd multiplier permutes 16-bit inputs, so every street
 * plan occurs at least once. This consumes no economic random draws. */
static void streets(uint16_t seed)
{
    static const uint8_t avenue[9]={0,5,2,6,4,1,7,3,8};
    memcpy(R.street,avenue,sizeof avenue);
    uint16_t draw=(uint16_t)((seed^0x51a7u)*40503u);
    for (uint8_t n=0;n<7u;++n) {
        uint8_t at=n+(draw%(8u-n)), here=n+(n>=4u);
        if (at>=4u) ++at;
        uint8_t old=R.street[here];
        R.street[here]=R.street[at];
        R.street[at]=old;
        draw/=8u-n;
    }
}

uint8_t campaign_random(uint8_t bound) MINE_BANKED
{
    uint16_t a=R.rng;
    a^=a<<7;
    a^=a>>9;
    a^=a<<8;
    R.rng=a;
    return (uint8_t)(((uint16_t)(a>>8)*bound)>>8);
}

void campaign_start(uint16_t seed) MINE_BANKED
{
    memset(&R,0,sizeof R);
#ifndef MINE_BANKED_ROM
    memset(K,0,sizeof K);
#endif
    R.seed=seed;
    R.rng=seed^0x6d09u;
    if (!R.rng) R.rng=0x31d5u;
    R.map=((seed>>8)^(seed>>4)^seed^12u)&15u;
    streets(seed);
    memcpy(R.posts,itinerary[R.map],PLACES);
    R.sleeper=campaign_random(3);
    R.patron=NONE;
    R.home=R.posts[HOME_PIT];
    R.focus=R.home;
    R.special=campaign_random(3);
    R.month=campaign_random(6);
    R.industry=campaign_random(3);
    R.bonus=campaign_random(3);
    R.deal=campaign_random(4);
    for (uint8_t i=0;i<PITS;++i) {
        R.name[i]=4u*i+campaign_random(4);
        R.mineral[i]=(R.special+i)%RAW;
        R.site[i].product=R.mineral[i];
    }
    uint8_t family=campaign_random(8);
    uint8_t delta=1u+2u*campaign_random(4);
    for (uint8_t i=0;i<WARDS;++i) {
        R.dynasty[i]=(family+delta*i)&7u;
        R.site[DISTRICT+i].product=GLASS+i;
    }
    uint8_t start=campaign_random(12);
    /* Consume the six original offers before the first market draw. */
    for (uint8_t i=0;i<6u;++i) {
        Officer *o=&R.officer[i];
        o->name=i ? 1u+(start+i*5u)%12u : 0u;
        o->trade=i ? (i+R.special)%3u : 0u;
        o->grade=i ? 2u+campaign_random(3) : 3u;
        o->cost=i ? o->grade*4u+campaign_random(5) : H_FEE;
    }
    for (uint8_t i=0;i<GOODS;++i) R.supply[i]=i<RAW ? 4u+campaign_random(4) : 0;
#ifdef MINE_HOURS
    hours_init(0);
#endif
    campaign_market();
}

void campaign_record(uint8_t kind,uint8_t ref,uint8_t value) MINE_BANKED
{
    Chronicle *c=&R.log[R.index];
    uint8_t bit=1u<<R.index;
    if (R.unread&bit) { R.unread^=bit; --R.letters; }
    if (kind==EV_KILLED || kind==EV_ESCALATE || kind==EV_EMPTY || kind==EV_LOST ||
        kind==EV_GUARD || kind==EV_FIX || kind==EV_REPAID || kind==EV_AUDIT ||
        kind==EV_BREACH || kind==EV_BOOM || kind==EV_FAVOUR || kind==EV_WRIT) {
        R.unread|=bit;
        ++R.letters;
    }
    c->tick=R.turn;
    c->kind=kind;
    c->ref=ref;
    c->value=value;
    if (++R.index==LOG_SIZE) R.index=0;
    if (R.notices<LOG_SIZE) ++R.notices;
}

uint8_t campaign_enough(uint16_t price) MINE_BANKED
{
    return R.cash>=price;
}

/* Lifetime figures stop at the largest value the journal can represent.
 * The current purses and the current shift still settle independently. */
uint16_t campaign_total(uint16_t current,uint16_t amount) MINE_BANKED
{
    uint16_t sum=current+amount;
    return sum<current ? 65535u : sum;
}

void campaign_pay(uint16_t price) MINE_BANKED
{
    R.cash-=price;
    R.expenses=campaign_total(R.expenses,price);
}

void campaign_gain(uint16_t amount) MINE_BANKED
{
    if (amount>65535u-R.cash) amount=65535u-R.cash;
    R.cash+=amount;
    R.receipts=campaign_total(R.receipts,amount);
}

uint8_t campaign_at(uint8_t hex) MINE_BANKED
{
    for (uint8_t i=0;i<PLACES;++i) if (R.posts[i]==hex) return i;
    return NONE;
}

static uint8_t mag(int8_t a)
{
    return a<0 ? (uint8_t)-a : (uint8_t)a;
}

uint8_t campaign_distance(uint8_t a,uint8_t b) MINE_BANKED
{
    if (a>=ATLAS_SIZE || b>=ATLAS_SIZE) return NONE;
    uint8_t y=reach_y(a),v=reach_y(b);
    int8_t r=(int8_t)y-(int8_t)v;
    int8_t q=(int8_t)reach_x(a)-(int8_t)(y/2u)-(int8_t)reach_x(b)+(int8_t)(v/2u);
    return (mag(q)+mag(r)+mag(q+r))>>1;
}

uint8_t campaign_turns(uint8_t a, uint8_t b) MINE_BANKED
{
    uint8_t d=campaign_distance(a,b);
    if (d==NONE) return NONE;
    if (R.site[DEPOT_YARD].owned && R.site[DEPOT_YARD].fault==CLEAR && d>2u) d-=2;
    return rail_trip(a,b,(d+1u)>>1);
}

uint8_t campaign_delay(uint8_t id) MINE_BANKED
{
    uint8_t place=id>=DISTRICT ? CITY : id;
    uint8_t dist=campaign_distance(R.posts[place],R.home);
    if (!dist && !R.travelling) return 0;
    uint8_t days=1u+rail_trip(R.posts[place],R.home,(dist+1u)>>1);
    if (R.site[RELAY].owned && R.site[RELAY].fault==CLEAR)
        days=R.site[RELAY].rank>1u ? 1u : days-1u;
    return days ? days : 1;
}

uint8_t campaign_count(uint8_t type) MINE_BANKED
{
    uint8_t n=0, i;
    if (type==N_VOTES || type==N_TRADES || type==N_KNOWN_VOTES) {
        for (i=0;i<WARDS;++i) {
            const Holding *h=&R.site[DISTRICT+i];
            if (type==N_TRADES) n+=R.maturity[i]!=0;
            else if (h->owned) {
                if (type==N_KNOWN_VOTES) n+=h->known.sway>=3 && !h->known.fault;
                else n+=R.votes[i]>=3 && !h->fault;
            }
        }
    } else if (type==N_HIRES) {
        for (i=0;i<STAFF;++i) if (R.officer[i].hired && R.officer[i].dead!=DEAD && (!R.ending || !R.officer[i].dead)) ++n;
    } else if (type==N_STOCK) {
        for (i=0;i<GOODS;++i) if (R.inventory[i]) ++n;
    } else {
        for (i=0;i<TITLES;++i) {
            if (!R.site[i].owned) continue;
            if ((type==N_PITS && i<PITS) || (type==N_WARDS && i>=DISTRICT) ||
                type==N_SITES || (type==N_REPORTS && R.site[i].known.fault)) ++n;
        }
    }
    return n;
}

uint8_t campaign_price(uint8_t id) MINE_BANKED
{
    static const uint8_t base[TITLES]={0,46,67,28,32,29,31,38,44};
    return base[id]+((R.seed^(R.seed>>7)^(id*3u))&7u);
}

uint8_t campaign_cost(uint8_t id) MINE_BANKED
{
#ifdef MINE_HOURS
    return 12u+R.site[id].rank*8u-(hours_office(HO_PURSE)!=0);
#else
    return 12u+R.site[id].rank*8u;
#endif
}

uint8_t campaign_bill(uint8_t id) MINE_BANKED
{
    Holding *h=&R.site[id];
    if (h->fault==DRY) return 23;
    if (!h->fault) return 0;
#ifdef MINE_HOURS
    uint8_t bill=h->strength*2u+3u;
    uint8_t discount=hours_level(HX_ACCOUNTING)+hours_office_talent(HO_PURSE,HS_WAGE_BOOK);
    return bill>discount ? bill-discount : 1u;
#else
    return h->strength*2u+3u;
#endif
}

uint8_t campaign_ability(uint8_t i,uint8_t id) MINE_BANKED
{
#ifdef MINE_HOURS
    return hours_leader_bonus(i,id);
#else
    const Officer *o=&R.officer[i];
    uint8_t area=id<PITS ? 0 : id<DISTRICT ? 1 : 2;
    return o->grade+(o->trade==area)+(o->victories>=4u);
#endif
}

uint8_t campaign_grade(uint8_t id) MINE_BANKED
{
    uint8_t o=R.site[id].officer;
    return o && !R.officer[o-1u].dead ? campaign_ability(o-1u,id) : 0;
}

uint8_t campaign_goal(void) MINE_BANKED
{
    if (R.ending) return G_DONE;
    if (R.route) return G_RITUAL;
    if (R.victory) return G_SUMMIT;
    if (campaign_count(N_PITS)<2) return R.turn ? G_SECOND : G_FIRST;
    if (campaign_count(N_WARDS)<3) return G_WARDS;
    if (campaign_count(N_KNOWN_VOTES)<3) return G_COUNCIL;
    if (R.research<2u && !R.inventory[SEAL]) return G_TECH;
    return R.inventory[SEAL] ? G_ELECT : G_SEAL;
}
