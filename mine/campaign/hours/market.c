#include "type.h"
#include "market.h"
#include "regional.h"
#include "streets.h"

enum { NOTICE_LENGTH=4, FRONTAGE_BONUS=1, SPREAD=7 };
static const uint8_t opening[GOODS]={5,6,8,14,17,25,49};
static const char *const bidders[GOODS]={
    "Public boilers","Street masons","Dye works","The waterworks",
    "The infirmary","Bridge engineers","Hall of Records"
};

static uint8_t open_tables(uint16_t shift)
{
    if (shift>=24u) return 3;
    if (shift>=13u) return 2;
    return shift>=5u;
}

static uint8_t notice(uint16_t shift)
{
    if (!shift) return NONE;
    uint16_t book=(shift-1u)/NOTICE_LENGTH;
    uint8_t tables=open_tables(book*NOTICE_LENGTH+1u);
    uint8_t span=tables==3u ? GOODS : tables ? tables+4u : RAW;
    uint8_t first=hours_mix(R.seed,tables,29)%span;
    return (uint8_t)((book+first)%span);
}

static uint8_t council_order(uint16_t shift)
{
    if (!shift) return NONE;
    uint8_t start=(uint8_t)((shift>>2)+R.dynasty[0])&3u;
    for (uint8_t i=0;i<WARDS;++i) {
        uint8_t w=(start+i)&3u;
        const Holding *h=&R.site[DISTRICT+w];
        if (h->owned && !h->fault && R.votes[w]>=3u && hours_standing(w)>=35u)
            return GLASS+w;
    }
    return NONE;
}

static uint8_t production(uint8_t ware)
{
    if (ware>=GLASS) {
        const Holding *h=&R.site[DISTRICT+ware-GLASS];
        return h->owned && !h->fault && h->units;
    }
    for (uint8_t i=0;i<PITS;++i) {
        const Holding *h=&R.site[i];
        if (R.mineral[i]==ware && h->owned && !h->fault && h->units) return 1;
    }
    return 0;
}

static uint8_t market_base(uint8_t ware,uint8_t bidder,uint8_t civic,uint8_t freight)
{
    uint8_t base=opening[ware]+(hours_mix(R.seed,ware,19)>>6)+2u*(R.heat>=6u);
    if (ware==R.sleeper) base+=2u;
    if (ware==R.industry) base-=2u;
    if (ware==bidder) base+=ware<RAW ? 4u : 7u;
    if (ware==civic) base+=hours_standing(ware-GLASS)>=65u ? 4u : 3u;
    if (production(ware)) base-=2u;
    return base+freight;
}

static uint8_t shelf_target(uint8_t ware,uint8_t tables)
{
    if (ware<RAW) return ware==R.industry ? 11u : 8u;
    if (ware<COIL) return tables ? 4u : 0u;
    if (ware==COIL) return tables>=2u ? 3u : 0u;
    return tables>=3u && R.research ? 2u : 0u;
}

static uint8_t next_shelf(uint8_t ware,uint16_t shift,uint8_t tables,uint8_t bidder,uint8_t civic)
{
    uint8_t shelf=R.supply[ware],target=shelf_target(ware,tables);
    /* Reported output brings more merchants to the district. Their ordinary
     * stock is separate from the House cargo already in transit. */
    if (target && production(ware)) target+=2u;
    if (shelf && (ware==bidder || (ware==civic && !(shift&1u)))) --shelf;
    if (shelf<target && (ware<RAW || !(shift&1u))) {
        ++shelf;
        if (shelf<target && production(ware)) ++shelf;
    }
    return shelf;
}

/* Shelf means the abundance at the edge between s and s+1. A sale from
 * s to s+1 uses that edge; a purchase from s+1 to s uses the same edge.
 * Thus stock pressure cannot reward an immediate reversal at any size. */
static uint8_t price_on_edge(uint8_t ware,uint8_t base,uint8_t shelf)
{
    uint8_t anchor=shelf_target(ware,3u);
    if (!anchor) anchor=2;
    if (shelf<anchor) return base+((anchor-shelf+1u)>>1);
    uint8_t band=(shelf-anchor)>>(ware<RAW ? 2u : 3u);
    switch (band) {
    case 0: return base;
    case 1: return base-(base>>2);
    case 2: return base>>1;
    default: return base>>2;
    }
}

static uint8_t bid_bonus(uint8_t ware)
{
    uint8_t bonus=hours_level(HX_BROKERAGE);
    if (ware>=GLASS && street_privilege(ST_EXCHANGE)) bonus+=FRONTAGE_BONUS;
    return bonus;
}

static uint8_t marginal(uint8_t ware,uint8_t base,uint8_t shelf,uint8_t premium)
{
    uint8_t edge=price_on_edge(ware,base,shelf);
    return (edge>3u ? edge-3u : 1u)+premium;
}

static uint8_t basis(uint8_t ware)
{
    if (HRS.pressure[ware]) return HRS.pressure[ware];
    return market_base(ware,notice(R.turn),council_order(R.turn),hours_freight_demand(ware));
}

uint8_t hours_market_ask(uint8_t ware) MINE_BANKED
{
    if (ware>=GOODS) return 0;
    uint8_t shelf=R.supply[ware];
    return marginal(ware,basis(ware),shelf ? shelf-1u : 0u,SPREAD);
}

uint8_t hours_market_bid(uint8_t ware) MINE_BANKED
{
    if (ware>=GOODS) return 0;
    return marginal(ware,basis(ware),R.supply[ware],bid_bonus(ware));
}

/* Cap a side order against the last unit taken from this shelf. The
 * displayed ask applies to the next unit, which can cost more. */
uint8_t hours_market_resale_ceiling(uint8_t ware) MINE_BANKED
{
    if (ware>=GOODS) return 0;
    return marginal(ware,basis(ware),R.supply[ware],SPREAD-1u);
}

void hours_market_depth(uint8_t ware,uint8_t buy,uint8_t cap,uint16_t funds,HoursLot *lot) MINE_BANKED
{
    lot->total=lot->first=lot->last=lot->filled=0;
    if (ware>=GOODS) return;
    uint8_t base=basis(ware),shelf=R.supply[ware];
    uint8_t premium=buy ? SPREAD : bid_bonus(ware);
    if (buy && cap>shelf) cap=shelf;
    while (lot->filled<cap) {
        if (buy) --shelf;
        uint8_t unit=marginal(ware,base,shelf,premium);
        if (unit>funds) break;
        funds-=unit;
        lot->total+=unit;
        if (!lot->filled) lot->first=unit;
        lot->last=unit;
        ++lot->filled;
        if (!buy) ++shelf;
    }
}

void hours_market_reprice(uint8_t ware) MINE_BANKED
{
    R.price[ware]=hours_market_ask(ware);
}

void hours_market_refresh(void) MINE_BANKED
{
    R.shock=notice(R.turn);
    R.trade=council_order(R.turn);
    for (uint8_t ware=0;ware<GOODS;++ware) {
        HRS.pressure[ware]=market_base(ware,R.shock,R.trade,hours_freight_demand(ware));
        hours_market_reprice(ware);
    }
}

void hours_market(void) MINE_BANKED
{
    uint8_t tables=open_tables(R.turn);
    if (R.markets<tables) R.markets=tables;
    hours_market_refresh();
    if (!R.turn) return;
    for (uint8_t ware=0;ware<GOODS;++ware) {
        R.supply[ware]=next_shelf(ware,R.turn,R.markets,R.shock,R.trade);
        hours_market_reprice(ware);
    }
}

uint8_t hours_fuel_price(void) MINE_BANKED
{
    return 1u+(basis(CINDER)>=7u)+(R.supply[CINDER]<3u)+(R.turn && R.shock==CINDER);
}

static void forecast(uint8_t ware)
{
    uint8_t left=R.turn ? NOTICE_LENGTH-(uint8_t)((R.turn-1u)%NOTICE_LENGTH) : 1u;
    uint8_t following=notice(R.turn+left),freight=hours_freight_demand(ware);
    uint16_t next=R.turn+1u;
    uint8_t bidder=notice(next),civic=council_order(next),tables=open_tables(next);
    if (tables<R.markets) tables=R.markets;
    uint8_t arriving=next_shelf(ware,next,tables,bidder,civic);
    uint8_t base=market_base(ware,bidder,civic,freight ? freight-1u : 0u);
    headline(1,"Exchange price forecast");
    option(2,PG_GOOD,ware,wares[ware]); add(2," counter");
    option(3,PG_MANUAL,HI_PRICE,"[i] Ask now "); money(3,hours_market_ask(ware));
    add(3,"   Next "); money(3,marginal(ware,base,arriving ? arriving-1u : 0u,SPREAD));
    option(4,PG_MANUAL,HI_SUPPLY,"[i] Shelf "); num(4,R.supply[ware]);
    add(4," now, "); num(4,arriving); add(4," next");
    row(5,"Bid now "); money(5,hours_market_bid(ware));
    add(5,"   Next "); money(5,marginal(ware,base,arriving,bid_bonus(ware)));
    option(6,PG_MANUAL,HI_BULLETIN,"[i] ");
    if (R.shock<GOODS) {
        add(6,bidders[R.shock]); add(6," buy "); add(6,wares[R.shock]);
        caption(7,"Bulletin ends in ",left); add(7,left==1u ? " shift" : " shifts");
    } else add(6,"First buyers due next shift");
    if (following<GOODS) { row(8,"Next call   "); add(8,wares[following]); }
    option(10,PG_MANUAL,HI_COUNCIL_ORDER,"[i] Council order   ");
    add(10,R.trade<GOODS ? wares[R.trade] : "None");
    option(11,PG_MANUAL,HI_FREIGHT,"[i] Freight adds "); money(11,freight);
    option(12,PG_MANUAL,HI_PRODUCTION,production(ware) ? "[i] Working sites ease rates" : "[i] No output reported");
    option(13,PG_MANUAL,HI_COAL,"[i] Coal per sack "); money(13,hours_fuel_price());
    row(15,"Estimate uses today's reports.");
    if (R.industry==ware) gold(16,"A local speciality.");
    else if (ware==R.sleeper) gold(16,"Private buyers lift demand.");
    else if (R.heat>=6u) gold(16,"High Heat lifts prices.");
}

void hours_page_market(void) MINE_BANKED
{
    if (!U.tab) {
        forecast(U.ref<GOODS ? U.ref : R.industry);
        return;
    }
    headline(1,"Current Exchange rates");
    hint(3,"Ask   Bid   Shelf");
    for (uint8_t i=0;i<GOODS;++i) {
        uint8_t y=5u+i;
        option(y,PG_GOOD,i,wares[i]);
        add(y,"   "); money(y,hours_market_ask(i));
        add(y,"   "); money(y,hours_market_bid(i));
        add(y,"   "); num(y,R.supply[i]);
    }
    option(13,PG_MANUAL,HI_COAL,"[i] Coal per sack "); money(13,hours_fuel_price());
    hint(15,"Prices move as you trade.");
    hint(16,"Open a counter to see a lot.");
}
