#include "socket.h"
#include "streets.h"
#ifdef MINE_HOURS
#include "type.h"
#include "hours/clock.h"
#include "hours/market.h"
#include "hours/regional.h"
#include "hours/standing.h"
#endif

/* Each ward owns a different transformation. Craft by hand for a fee,
 * or put an appointed officer in charge of a standing instruction. */
static const uint8_t recipe[WARDS][2]={
    {CINDER,SALT}, {SALT,ICHOR}, {GLASS,CINDER}, {COIL,TONIC}
};
static const uint8_t study[WARDS]={0,0,1,2};
#ifndef MINE_HOURS
static const uint8_t worth[GOODS]={6,7,9,16,19,27,51};
#endif

uint8_t campaign_supplies(uint8_t ware,uint8_t side) MINE_BANKED
{
    return recipe[ware-GLASS][side];
}

uint8_t campaign_need(uint8_t ware) MINE_BANKED
{
    return study[ware-GLASS];
}

#ifdef MINE_TRIAL
static uint8_t flat_offer(uint8_t id)
#else
uint8_t campaign_offer(uint8_t id) MINE_BANKED
#endif
{
    if (id>=GOODS) return 0;
    uint8_t spread=2u+(R.heat>=6u);
    if (id>=GLASS && street_privilege(ST_EXCHANGE)) --spread;
    return R.price[id]>spread ? R.price[id]-spread : 0;
}

#ifdef MINE_TRIAL
#include "trial/market.inc"

uint8_t campaign_offer(uint8_t id) MINE_BANKED
{
#ifdef MINE_HOURS
    return hours_market_bid(id);
#else
    uint8_t base=flat_offer(id);
    if (!base || !TRIAL_ON(T_MARKET)) return base;
    uint8_t anchor=market_anchor(id),shelf=R.supply[id];
    uint8_t excess=shelf>anchor ? shelf-anchor : 0;
    return market_bid(base,excess>>market_shift(id));
#endif
}
#endif

/* A double mould makes a single piece if there is just one shelf left.
 * Full shelves still refuse the entire order before the inputs are spent. */
uint8_t socket_output(uint8_t ward) MINE_BANKED
{
    if (ward>1u || !R.site[DISTRICT+ward].owned || R.inventory[GLASS+ward]>=98u) return 1;
    return R.press&(1u<<(ward ? TWIN_PHIAL : TWIN_MOULD)) ? 2 : 1;
}

uint8_t socket_quiet(uint8_t ward) MINE_BANKED
{
    if ((ward!=1 && ward!=2) || !R.site[DISTRICT+ward].owned) return 0;
    return (R.press&(1u<<(ward==1 ? COLD_STILL : GOVERNOR)))!=0;
}

/* A buyer pays for the work, once per batch. Raising the Exchange bid
 * instead would reward buying its stock and selling it straight back. */
static uint8_t premium(uint8_t ward)
{
    if (ward==0 && (R.press&(1u<<CUTTING_WHEEL))) return 4;
    if (ward==2 && (R.press&(1u<<SCRAP_PRESS))) return 6;
    if (ward==3 && (R.press&(1u<<CROWN_STAMP))) return 10;
    return 0;
}

#ifdef MINE_HOURS
static uint8_t refine_terms(uint8_t ward,uint16_t stored,uint8_t toll)
{
    if (study[ward]>R.research) return NEED_TECH;
    if (R.site[DISTRICT+ward].fault) return CLOSED;
    if (!R.inventory[recipe[ward][0]] || !R.inventory[recipe[ward][1]]) return NEED_GOODS;
    if (stored>=99u) return FULL;
    return campaign_enough(toll) ? OKAY : SHORT_CASH;
}

static uint8_t standing_terms(uint8_t ward)
{
    const Holding *h=&R.site[DISTRICT+ward];
    if (!h->owned) return NEED_TITLES;
    if (!h->autonomous && !h->officer) return NO_OFFICER;
    if (!h->autonomous && R.research<study[ward]) return NEED_TECH;
    return OKAY;
}

uint8_t campaign_workshop_check(uint8_t code,uint8_t ward) MINE_BANKED
{
    if (ward>=WARDS || R.where!=CITY) return BAD_SITE;
    if (code==ACT_AUTOMATE) return standing_terms(ward);
    return refine_terms(ward,R.inventory[GLASS+ward],R.site[DISTRICT+ward].owned ? 0 : 4u);
}
#endif

static uint8_t refine(uint8_t ward,uint8_t staffed)
{
    Holding *h=&R.site[DISTRICT+ward];
    uint8_t left=recipe[ward][0],right=recipe[ward][1],ware=GLASS+ward;
#ifndef MINE_HOURS
    if (study[ward]>R.research) return NEED_TECH;
    if (h->fault) return CLOSED;
    if (!R.inventory[left] || !R.inventory[right]) return NEED_GOODS;
#endif
    /* Reserve space for unattended production until its mail arrives.
     * A purchase in town can still fill that space before delivery, in
     * which case the normal warehouse overflow rule applies. */
    uint16_t stored=R.inventory[ware];
    if (staffed) {
        stored+=h->cargo;
        if (h->due) stored+=h->letter.cargo;
    }
#ifdef MINE_HOURS
    uint8_t quiet=socket_quiet(ward);
    uint8_t toll=h->owned ? (staffed && !quiet) : 4u;
    uint8_t result=refine_terms(ward,stored,toll);
    if (result!=OKAY) return result;
    uint8_t units=stored==98u ? 1 : socket_output(ward);
#else
    if (stored>=99u) return FULL;
    uint8_t quiet=socket_quiet(ward),units=socket_output(ward);
    if (stored==98u) units=1;
    uint8_t toll=h->owned ? (staffed && !quiet) : 4u;
    if (!campaign_enough(toll)) return SHORT_CASH;
#endif
    uint8_t extra=h->owned ? premium(ward) : 0;
#ifdef MINE_HOURS
    if (h->owned && (ware==GLASS || ware==COIL)) extra+=hours_level(HX_METALLURGY);
#endif
    campaign_pay(toll);
    h->spent=h->spent>65535u-toll ? 65535u : h->spent+toll;
    --R.inventory[left];
    --R.inventory[right];
#ifdef MINE_HOURS
    hours_workshop_dispatch(ward);
#endif
    R.crafted=R.crafted>65535u-units ? 65535u : R.crafted+units;
    if (!quiet && R.agitation<250u) {
        R.agitation+=units;
        if (R.agitation>250u) R.agitation=250u;
    }
    h->earned=h->earned>65535u-extra ? 65535u : h->earned+extra;
    if (staffed) {
        /* Both goods and premiums wait for the ordinary signed report. */
        h->cost+=toll;
        h->gross+=extra;
        h->remitted+=extra;
        h->cargo+=units;
        h->units=units;
    } else {
        R.inventory[ware]+=units;
        if (extra) {
            campaign_gain(extra);
            h->known.till=h->earned;
        }
        if (ward==3 && h->owned && (R.press&(1u<<PROOF_DIE)) && R.leverage<99u)
            ++R.leverage;
        R.act_good=ware;
        R.act_cost=toll;
        R.act_value=extra;
    }
    return OKAY;
}

void campaign_market(void) MINE_BANKED
{
#ifndef MINE_HOURS
    /* The Sleeper creates excess demand for one raw material. Public
     * workshops gradually bring the other products to market. */
    if (R.turn && !(R.turn%6u)) {
        R.shock=campaign_random(GOODS);
        R.trade=campaign_random(GOODS);
    }
    if (R.turn>=5u) R.markets=1;
    if (R.turn>=13u) R.markets=2;
    if (R.turn>=24u) R.markets=3;
    for (uint8_t i=0;i<GOODS;++i) {
        uint8_t wave=(uint8_t)((R.seed>>(i&7u))+R.turn/3u+i*3u)%6u;
        uint8_t ask=worth[i]+wave;
        if (i==R.sleeper) ask+=4;
        if (i==R.industry) ask-=2;
        if (R.turn>=6u && R.shock==i) ask+=i<RAW ? 4u : 8u;
        if (R.supply[i]<=2) ask+=2;
        if (R.heat>=6u) ask+=2;
        R.price[i]=ask;
        if (!R.turn) continue;
        uint8_t cap=0;
        if (i<RAW) cap=8u+(i==R.industry ? 3u : 0u);
        else if (i<=TONIC && R.markets) cap=3;
        else if (i==COIL && R.markets>=2u) cap=2;
        else if (i==SEAL && R.markets>=3u && R.research) cap=1;
        if (R.supply[i]<cap && (i<RAW || !(R.turn&1u))) ++R.supply[i];
        if (i==R.trade && R.supply[i]>1u && R.turn%3u==0u) --R.supply[i];
    }
#endif
    if (R.turn) {
        for (uint8_t i=0;i<WARDS;++i) {
            Holding *h=&R.site[DISTRICT+i];
            if (h->owned && h->autonomous && h->officer && !R.officer[h->officer-1u].dead && !h->fault) refine(i,1);
        }
    }
#ifdef MINE_HOURS
    hours_market();
#endif
}

#ifdef MINE_HOURS
/* Build a whole-lot quote before moving any stock or cash. Stock and
 * storage still take precedence over cash when both stop the same unit. */
uint8_t hours_lot_quote(uint8_t code,uint8_t ware,uint8_t count,HoursLot *lot) MINE_BANKED
{
    lot->total=lot->first=lot->last=lot->filled=0;
    if (!count || count>99u) return BAD_SITE;
    if (!R.ready || R.ending || R.looking || R.route) return CLOSED;
    uint8_t buy=code==ACT_BUY_GOOD;
    if (R.where!=CITY || R.travelling || ware>=GOODS || (!buy && code!=ACT_SELL_GOOD))
        return BAD_SITE;
    uint8_t stock=buy ? R.supply[ware] : R.inventory[ware];
    uint8_t held=buy ? R.inventory[ware] : R.supply[ware];
    if (stock>99u || held>99u) return FULL;
    uint8_t limit=stock,why=buy ? NO_STOCK : NEED_GOODS;
    if (99u-held<limit) {
        limit=99u-held;
        why=FULL;
    }
    if (count<limit) limit=count;
    uint16_t funds=buy ? R.cash : 65535u-R.cash;
    hours_market_depth(ware,buy,limit,funds,lot);
    if (lot->filled==count) return OKAY;
    if (lot->filled<limit) return buy ? SHORT_CASH : FULL;
    return why;
}

uint8_t campaign_lot_limit(uint8_t code,uint8_t ware) MINE_BANKED
{
    HoursLot lot;
    hours_lot_quote(code,ware,99,&lot);
    return lot.filled;
}

uint8_t campaign_lot_check(uint8_t code,uint8_t ware,uint8_t count) MINE_BANKED
{
    HoursLot lot;
    return hours_lot_quote(code,ware,count,&lot);
}

uint8_t campaign_lot(uint8_t code,uint8_t ware,uint8_t count) MINE_BANKED
{
    HoursLot lot;
    uint8_t why=hours_lot_quote(code,ware,count,&lot);
    if (why!=OKAY) return why;
    if (code==ACT_BUY_GOOD) {
        campaign_pay(lot.total);
        R.supply[ware]-=count;
        R.inventory[ware]+=count;
        R.act_cost=lot.last;
        R.act_value=0;
    } else {
        campaign_gain(lot.total);
        R.inventory[ware]-=count;
        R.supply[ware]+=count;
        R.act_value=lot.last;
        R.act_cost=0;
    }
    R.act_good=ware;
    hours_market_reprice(ware);
    hours_spend_time(HOURS_LOT_QUARTERS);
    return OKAY;
}
#else
typedef struct {
    uint8_t unit, limit;
} Lot;

/* Return the first refusal a trader would meet *after* moving limit
 * units. Equal bounds keep the single-order priority: stock, room, cash. */
static uint8_t quote(uint8_t code,uint8_t ware,Lot *q)
{
    q->limit=0;
    if (!R.ready || R.ending || R.looking || R.route) return CLOSED;
    uint8_t buy=code==ACT_BUY_GOOD;
    if (R.where!=CITY || R.travelling || ware>=GOODS || (!buy && code!=ACT_SELL_GOOD))
        return BAD_SITE;
    uint8_t stock=buy ? R.supply[ware] : R.inventory[ware];
    uint8_t held=buy ? R.inventory[ware] : R.supply[ware];
    if (stock>99u || held>99u) return FULL;
#ifdef MINE_TRIAL
    /* Keep the full bid here. Each run discounts it against its own shelf. */
    q->unit=buy ? R.price[ware] : flat_offer(ware);
#else
    q->unit=buy ? R.price[ware] : campaign_offer(ware);
#endif
    if (!q->unit) return CLOSED;

    uint8_t why=buy ? NO_STOCK : NEED_GOODS;
    q->limit=stock;
    if (99u-held<stock) {
        q->limit=99u-held;
        why=FULL;
    }
    /* The purse must settle in full. Lifetime receipt and expense totals
     * still saturate independently, as they do for every single trade. */
    uint16_t funds=buy ? R.cash : 65535u-R.cash;
#ifdef MINE_TRIAL
    if (!buy && TRIAL_ON(T_MARKET)) {
        uint8_t filled,last;
        market_depth(ware,q->unit,held,q->limit,funds,&filled,&last);
        if (filled==q->limit) return why;
        q->limit=filled;
        return FULL;
    }
#endif
    if ((uint16_t)q->limit*q->unit>funds) {
        q->limit=(uint8_t)(funds/q->unit);
        why=buy ? SHORT_CASH : FULL;
    }
    return why;
}

uint8_t campaign_lot_limit(uint8_t code,uint8_t ware) MINE_BANKED
{
    Lot q;
    quote(code,ware,&q);
    return q.limit;
}

static uint8_t check_lot(uint8_t code,uint8_t ware,uint8_t count,Lot *q)
{
    if (!count || count>99u) return BAD_SITE;
    uint8_t why=quote(code,ware,q);
    return count>q->limit ? why : OKAY;
}

uint8_t campaign_lot_check(uint8_t code,uint8_t ware,uint8_t count) MINE_BANKED
{
    Lot q;
    return check_lot(code,ware,count,&q);
}

uint8_t campaign_lot(uint8_t code,uint8_t ware,uint8_t count) MINE_BANKED
{
    Lot q;
    uint8_t why=check_lot(code,ware,count,&q);
    if (why!=OKAY) return why;
    uint16_t total=(uint16_t)count*q.unit;
#ifdef MINE_TRIAL
    if (code==ACT_SELL_GOOD && TRIAL_ON(T_MARKET)) {
        uint8_t filled;
        total=market_depth(ware,q.unit,R.supply[ware],count,65535u,&filled,&q.unit);
    }
#endif
    if (code==ACT_BUY_GOOD) {
        campaign_pay(total);
        R.supply[ware]-=count;
        R.inventory[ware]+=count;
        R.act_cost=q.unit;
        R.act_value=0;
    } else {
        campaign_gain(total);
        R.inventory[ware]-=count;
        R.supply[ware]+=count;
        R.act_value=q.unit;
        R.act_cost=0;
    }
    R.act_good=ware;
    return OKAY;
}
#endif

uint8_t campaign_canvass_price(uint8_t ward) MINE_BANKED
{
    if (ward>=WARDS) return 0;
    uint8_t base=(street_privilege(ST_COUNCIL) ? 6u : 10u)+R.votes[ward]*2u;
#ifdef MINE_HOURS
    return hours_canvass_quote(base,ward);
#else
    return base;
#endif
}

#ifdef MINE_HOURS
static uint8_t canvass_terms(uint8_t ward,uint8_t cost)
{
    const Holding *h=&R.site[DISTRICT+ward];
    if (!h->owned) return NEED_TITLES;
    if (h->fault) return CLOSED;
    if (R.votes[ward]>=5) return FULL;
    return campaign_enough(cost) ? OKAY : SHORT_CASH;
}

uint8_t hours_canvass_review(uint8_t ward) MINE_BANKED
{
    if (ward>=WARDS || R.where!=CITY) return BAD_SITE;
    gold(4,wards[ward]);
    uint8_t cost=campaign_canvass_price(ward);
    uint8_t result=canvass_terms(ward,cost);
    if (result==NEED_TITLES || result==CLOSED || result==FULL) {
        gold(6,result==NEED_TITLES ? "Lease this ward first." :
            result==CLOSED ? "Restore service first." : "This ward has full support.");
        return result;
    }
    gold(5,"Canvass for support");
    row(6,"House pays  "); money(6,cost);
    if (result==SHORT_CASH) gold(7,"House cash is too low.");
    else { row(7,"Before bell  "); money(7,R.cash-cost); add(7," left"); }
    caption(8,"Election votes  ",campaign_count(N_VOTES)); add(8,"/3");
    caption(9,"Support  ",R.votes[ward]); add(9,"/5 to ");
    num(9,R.votes[ward]+1u); add(9,"/5");
    hint(10,"The bell can change support.");
    if (R.crisis && R.clock==1u) gold(12,"The last shift will end.");
    else if (R.crisis) {
        caption(12,"After bell  ",R.clock-1u);
        add(12,R.clock==2u ? " shift left" : " shifts left");
    } else {
        caption(11,"Tremors  ",R.agitation); add(11,"/95 to wake");
        hint(12,"Wake also needs 4 leases, 2 votes.");
        if (R.agitation>=93u && R.chartered>=4u &&
            campaign_count(N_VOTES)+(R.votes[ward]==2u)>=2u)
            gold(13,"Sleeper may wake at the bell.");
    }
    if (result==OKAY) row(14,"Time  1 shift  (one bell)");
    return result;
}
#endif

static uint8_t canvass(uint8_t ward)
{
#ifdef MINE_HOURS
    uint8_t cost=campaign_canvass_price(ward);
    uint8_t result=canvass_terms(ward,cost);
    if (result!=OKAY) return result;
#else
    Holding *h=&R.site[DISTRICT+ward];
    if (!h->owned) return NEED_TITLES;
    if (h->fault) return CLOSED;
    if (R.votes[ward]>=5) return FULL;
    uint8_t cost=campaign_canvass_price(ward);
    if (!campaign_enough(cost)) return SHORT_CASH;
#endif
    campaign_pay(cost);
    ++R.votes[ward];
    R.act_cost=cost;
    campaign_record(EV_VOTE,ward,R.votes[ward]);
    return campaign_next();
}

/* The first advance earns the family rate. Further notes are backed by
 * the latest signed evidence of a shipment or by this ward's standing order.
 * With neither, a patron may still spend $4 to secure a future favour.
 * Prices lock at signature, even across a change of reports or a save. */
uint8_t campaign_lending_quote(uint8_t ward) MINE_BANKED
{
    uint8_t face=34u+R.dynasty[ward];
    if (!(R.loan_terms&(1u<<ward))) return face;
#ifdef MINE_HOURS
    face+=hours_level(HX_BANKING);
#endif
    const Ledger *local=&R.site[DISTRICT+ward].known;
    if (local->units && !local->fault) return face;
    for (uint8_t i=0;i<PITS;++i) {
        const Ledger *pit=&R.site[i].known;
        if (!pit->fault && pit->units) return face;
    }
    return 22;
}

static uint8_t advance(uint8_t ward)
{
    if (R.maturity[ward]) return WAIT_DUE;
    if (!campaign_enough(26)) return SHORT_CASH;
    campaign_pay(26);
    R.maturity[ward]=4;
    R.claim[ward]=campaign_lending_quote(ward);
    R.act_cost=26;
    campaign_record(EV_LENT,ward,R.claim[ward]);
    return OKAY;
}

static uint8_t leverage(uint8_t ward)
{
    if (!R.site[DISTRICT+ward].owned) return NEED_TITLES;
    if (!R.leverage) return NEED_BOOKS;
    if (R.votes[ward]>=5) return FULL;
    --R.leverage;
    R.votes[ward]+=R.votes[ward]==4 ? 1 : 2;
    R.site[DISTRICT+ward].known.sway=R.votes[ward];
    campaign_record(EV_VOTE,ward,R.votes[ward]);
    return OKAY;
}

uint8_t campaign_economy(uint8_t code,uint8_t arg) MINE_BANKED
{
    if (R.where!=CITY) return BAD_SITE;
    if (code==ACT_FIT) return socket_fit(arg);
    if (code==ACT_BUY_GOOD || code==ACT_SELL_GOOD) return campaign_lot(code,arg,1);
    if (code==ACT_STUDY) {
        if (R.research>=2u) return FULL;
        uint8_t cost=R.research ? 35 : 20;
        if (R.markets>R.research) cost-=6;
        if (R.insight) cost-=4;
        if (!campaign_enough(cost)) return SHORT_CASH;
        if (R.insight) --R.insight;
        campaign_pay(cost);
        R.act_cost=cost;
        ++R.research;
        campaign_record(EV_STUDY,R.research,cost);
        return campaign_next();
    }
    if (arg>=WARDS) return BAD_SITE;
    if (code==ACT_MAKE) return refine(arg,0);
    if (code==ACT_CANVASS) return canvass(arg);
    if (code==ACT_LEND) return advance(arg);
    if (code==ACT_MERCY) return leverage(arg);
    if (code==ACT_AUTOMATE) {
        Holding *h=&R.site[DISTRICT+arg];
#ifdef MINE_HOURS
        uint8_t result=standing_terms(arg);
        if (result!=OKAY) return result;
#else
        if (!h->owned) return NEED_TITLES;
        if (!h->autonomous && !h->officer) return NO_OFFICER;
        if (!h->autonomous && R.research<study[arg]) return NEED_TECH;
#endif
        h->autonomous^=1;
        return OKAY;
    }
    return BAD_SITE;
}
