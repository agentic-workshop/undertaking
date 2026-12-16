#include "type.h"
#include "ascent.h"
#include "market.h"
#include "regional.h"
#include "security.h"
#include "standing.h"
#include "rail.h"
#include "reach.h"
#include "streets.h"
#include "tenders.h"

enum {
    RELAY_MARK=4u, EXPRESS_FEE=3u, TRANSFER_FEE=7u,
    EXPRESS_PREMIUM=10u, TRANSFER_PREMIUM=7u, SERVICE_PREMIUM=6u
};

/* For each good, the last outbound order leaves a request for further
 * deliveries. Book the incoming shift too, then count down before the
 * Exchange sets that shift's prices. Byte GOODS records workshop dispatch. */
uint8_t hours_freight_demand(uint8_t ware) MINE_BANKED
{
    if (ware>=GOODS) return 0;
    uint8_t demand=HRS.regional[ware];
    return demand>HOURS_PORT_DEMAND ? HOURS_PORT_DEMAND : demand;
}

void hours_freight_signal(uint8_t ware,uint8_t demand) MINE_BANKED
{
    if (ware>=GOODS || !demand || demand>HOURS_PORT_DEMAND) return;
    if (HRS.regional[ware]<demand+1u) HRS.regional[ware]=demand+1u;
}

void hours_workshop_dispatch(uint8_t ward) MINE_BANKED
{
    if (ward<WARDS && R.site[DISTRICT+ward].owned) HRS.regional[GOODS]|=1u<<ward;
}

void hours_region(void) MINE_BANKED
{
    for (uint8_t ware=0;ware<GOODS;++ware)
        if (HRS.regional[ware]) --HRS.regional[ware];
    if (!(R.turn%6u)) HRS.regional[GOODS]=0;
}

/* A working concession advertises the order. The requested service
 * earns the larger return because the buyer can use it for distribution. */
static const uint8_t preferred[WARDS]={ST_GAS,ST_HOSPICE,ST_TRAM,ST_PRINTER};
static const char *const frontage_names[WARDS]={"Gas lamps","Hospice","Tram","Printer"};
static const char *const buyers[WARDS]={"Signal Office","Quarantine Board","Rail Works","Land Registry"};

static uint8_t frontage(const Tender *t)
{
    if (!t->service) return HR_IDLE;
    StreetQuote block;
    street_quote(R.city_data[4u+t->ward]-1u,&block);
    if (!block.tile.held || block.tile.ward!=t->ward || block.tile.stalled) return HR_IDLE;
    return block.service==preferred[t->ward] ? HR_TARGETED : HR_WORKING;
}

static uint8_t available(const Tender *t,const HoursPortQuote *q)
{
    if (!R.ready || R.ending || R.looking || R.route) return CLOSED;
    if (t->distant) return BAD_SITE;
    if (t->done) return ALREADY;
    if (!q->linked) return NOT_READY;
    if (R.inventory[q->good]<HOURS_PORT_LOT) return NEED_GOODS;
    if (R.inventory[q->good]>99u || q->gross>255u) return FULL;
    if (!campaign_enough(q->fee)) return SHORT_CASH;
    if (q->gross-q->fee>65535u-R.cash) return FULL;
    return OKAY;
}

void hours_region_quote(uint8_t ward,uint8_t relay,HoursPortQuote *q) MINE_BANKED
{
    memset(q,0,sizeof *q);
    q->result=BAD_SITE;
    q->station=q->good=NONE;
    if (ward>=WARDS) return;
    Tender t;
    tender_quote(ward,0,&t);
    q->station=t.station;
    q->good=t.good;
    q->left=t.left;
    q->linked=relay ? rail_linked(CITY,RELAY) && rail_linked(RELAY,t.station) : rail_linked(CITY,t.station);
    if (t.distant) return;

    q->charter=t.charter*3u;
    q->logistics=2u*hours_level(HX_LOGISTICS);
    if (R.site[DISTRICT+ward].owned && !t.fault && (HRS.regional[GOODS]&(1u<<ward))) q->batch=3u;
    q->frontage=frontage(&t);
    q->standing=hours_standing(ward);
    q->fee=EXPRESS_FEE;
    q->favour=q->standing<HF_ALLIED_AT;
    q->demand=2;
    uint8_t premium=EXPRESS_PREMIUM;
    if (relay) {
        q->crane=hours_gear_rent(RELAY) ? 4u : 0u;
        q->fee=TRANSFER_FEE-q->crane;
        q->favour=2u+2u*q->frontage;
        q->demand=3u+(q->frontage==HR_TARGETED);
        premium=TRANSFER_PREMIUM+SERVICE_PREMIUM*q->frontage;
    }
    q->after=hours_relation_after(ward,q->favour);
    q->favour=q->after-q->standing;
    HoursLot lot={0};
    hours_market_depth(t.good,0,HOURS_PORT_LOT,65535u,&lot);
    q->gross=lot.total+premium+q->logistics+q->charter+q->batch;
    uint8_t demand=hours_freight_demand(t.good);
    if (demand>q->demand+1u) q->demand=demand-1u;
    q->result=available(&t,q);
}

uint8_t hours_region_order(uint8_t arg) MINE_BANKED
{
    if ((arg>>3)>=STATIONS-PLACES) return BAD_SITE;
    uint8_t ward=arg&3u;
    HoursPortQuote q;
    hours_region_quote(ward,arg&RELAY_MARK,&q);
    if (q.station!=PLACES+(arg>>3)) return WAIT_DUE;
    if (q.result!=OKAY) return q.result;

    R.inventory[q.good]-=HOURS_PORT_LOT;
    R.loan_terms|=0x10u<<ward;
    campaign_pay(q.fee);
    campaign_gain(q.gross);
    hours_repute_for(ward,q.favour,HF_CAUSE_FREIGHT);
    hours_freight_signal(q.good,q.demand);
    campaign_next();
    R.act_value=(uint8_t)q.gross;
    R.act_cost=q.fee;
    R.act_good=q.good;
    return OKAY;
}

static void load_line(uint8_t y,uint8_t ware)
{
    row(y,"Load 2 "); add(y,wares[ware]);
    add(y,"   Held "); num(y,R.inventory[ware]);
}

static void deadline(uint8_t y,uint8_t shifts)
{
    gold(y,"Offer ends in "); num(y,shifts);
    add(y,shifts==1u ? " shift" : " shifts");
}

static void destination(uint8_t y,uint8_t station)
{
    gold(y,"To  "); reach_name(y,station);
}

static const char *refusal(uint8_t result)
{
    switch (result) {
    case BAD_SITE: return "Ship from Saint Orra.";
    case ALREADY: return "Family already shipped.";
    case NOT_READY: return "Rail link missing.";
    case NEED_GOODS: return "Need 2 units in stock.";
    case SHORT_CASH: return "Need cash for the fee.";
    case FULL: return "Purse cannot take payment.";
    default: return "The office is closed.";
    }
}

static void roster(void)
{
    headline(0,"REGIONAL FREIGHT");
    status_line(1);
    Tender t;
    for (uint8_t ward=0;ward<WARDS;++ward) {
        tender_quote(ward,0,&t);
        uint8_t y=4u+2u*ward;
        option(y,PG_PORT,ward,families[R.dynasty[ward]]);
        add(y,"   "); add(y,wares[t.good]);
        if (t.done) add(y,"  Signed");
        hint(y+1u,"    "); reach_name(y+1u,t.station);
    }
    deadline(2,t.left);
    hint(13,"Ship from Saint Orra.");
    option(14,PG_MANUAL,HI_TENDER,"[i] How tenders work");
    option(15,PG_TENDERS,0,"Sixth Bell tenders");
    footer("A Choose    B Back");
}

static void route(uint8_t y,uint8_t ward,uint8_t relay,const HoursPortQuote *q)
{
    const char *name=relay ? "Dove Relay" : "Express";
    uint16_t net=q->gross-q->fee;
    if (q->result==NOT_READY) {
        uint8_t first=relay && rail_linked(CITY,RELAY) ? RELAY : CITY;
        uint8_t last=relay && first==CITY ? RELAY : q->station;
        uint8_t second=last==RELAY && !rail_linked(RELAY,q->station);
        uint16_t price=rail_price(first,last);
        option(y,PG_LINK,rail_pair(first,last),
            !relay ? "Quote Express rail " : last==RELAY ? "Quote rail to Dove " : "Quote rail from Dove ");
        money(y,price);
        row(y+1u,name); add(y+1u," net if linked "); money(y+1u,net);
        if (second) {
            price+=rail_price(RELAY,q->station);
            hint(y+2u,"Two Dove rail links cost "); money(y+2u,price);
        } else hint(y+2u,"Rail purchase is separate.");
        return;
    }
    if (q->result!=OKAY) {
        gold(y,name);
        hint(y+1u,refusal(q->result));
        if (q->result==NEED_GOODS || q->result==SHORT_CASH) {
            row(y+2u,"Fee "); money(y+2u,q->fee);
            add(y+2u,"   Freight net "); money(y+2u,net);
        }
        return;
    }
    review(y,ACT_PORT,HOURS_PORT_ARG(ward,relay,q->station),name);
    add(y," net "); money(y,net);
    row(y+1u,"1 shift. Fee "); money(y+1u,q->fee);
    add(y+1u," included.");
    caption(y+2u,"Standing +",q->favour);
}

static void rates(uint8_t ward)
{
    HoursPortQuote express,relay;
    hours_region_quote(ward,0,&express);
    hours_region_quote(ward,1,&relay);
    headline(0,families[R.dynasty[ward]]);
    row(1,"For the "); add(1,buyers[ward]);
    destination(2,express.station);
    deadline(3,express.left);
    load_line(4,express.good);
    if (express.result==BAD_SITE || express.result==CLOSED) {
        hint(6,refusal(express.result));
        option(8,OP_STATION,CITY,"Show Saint Orra on map");
        return;
    }
    route(6,ward,0,&express);
    route(9,ward,1,&relay);
    option(12,PG_MANUAL,HI_STANDING,"[i] Family standing "); num(12,express.standing); add(12,"/100");
    option(13,PG_MILL,ward,"Workshop "); add(13,wards[ward]);
    option(14,PG_GOOD,express.good,"Market for "); add(14,wares[express.good]);
    option(15,OP_STATION,express.station,"Map "); reach_name(15,express.station);
    option(16,PG_WAYBILL,(express.station-PLACES)*WARDS+ward,"Sixth Bell waybill");
}

static void dollar_option(uint8_t y,uint8_t topic,const char *label,uint8_t bonus)
{
    option(y,PG_MANUAL,topic,label);
    add(y," +"); money(y,bonus);
}

static void conditions(uint8_t ward)
{
    HoursPortQuote q;
    hours_region_quote(ward,1,&q);
    headline(0,"DEPOT TERMS");
    if (R.where!=CITY || R.travelling) {
        hint(2,"Visit Orra for current rates.");
        option(4,OP_STATION,CITY,"Find Saint Orra");
        return;
    }
    uint8_t service=SERVICE_PREMIUM*q.frontage;
    option(2,PG_MANUAL,HI_BID,"[i] Exchange bid for 2 ");
    money(2,q.gross-TRANSFER_PREMIUM-service-q.batch-q.charter-q.logistics);
    row(3,"Express adds "); money(3,EXPRESS_PREMIUM);
    add(3,". Fee "); money(3,EXPRESS_FEE); add(3,".");
    row(4,"Dove Relay adds "); money(4,TRANSFER_PREMIUM);
    add(4,". Fee "); money(4,q.fee); add(4,".");
    dollar_option(5,HI_PORT_BONUS,"[i] Dove ward service",service);
    row(6,"Active adds $6. Match adds $12.");
    row(7,"Buyer wants "); add(7,frontage_names[ward]); add(7,".");
    row(8,"Add these to either route.");
    dollar_option(9,HI_PORT_BONUS,"[i] Workshop batch",q.batch);
    dollar_option(10,HI_CHARTER,"[i] Station charter",q.charter);
    dollar_option(11,HI_TECH_BASE+HX_LOGISTICS,"[i] Logistics",q.logistics);
    option(12,PG_MANUAL,(uint8_t)(HI_GEAR_BASE+HG_CRANE),"[i] Dove crane saves ");
    money(12,q.crane);
    hint(13,"Crane needs Cargo Tally.");
    dollar_option(14,HI_FREIGHT,"[i] Exchange base price",hours_freight_demand(q.good));
    if (R.city_data[4u+ward]) option(16,PG_BLOCK,R.city_data[4u+ward]-1u,"Inspect ward service");
    else option(16,PG_WARD,ward,"Inspect the ward");
}

void hours_page_region(void) MINE_BANKED
{
    if (U.ref>=WARDS) roster();
    else if (U.leaf) conditions(U.ref);
    else rates(U.ref);
}

void hours_region_review(uint8_t code,uint8_t arg) MINE_BANKED
{
    uint8_t ward=arg&3u,relay=arg&RELAY_MARK;
    HoursPortQuote q;
    hours_region_quote(ward,relay,&q);
    if (code!=ACT_PORT || q.station!=PLACES+(arg>>3)) {
        hint(4,"The book has closed.");
        return;
    }
    row(4,relay ? "Freight via Dove Relay" : "Express from Saint Orra");
    row(5,"For the "); add(5,buyers[ward]);
    destination(6,q.station);
    load_line(7,q.good);
    if (q.result!=OKAY) {
        hint(9,refusal(q.result));
        return;
    }
    row(8,"Buyer pays "); money(8,q.gross);
    add(8,". Booking fee "); money(8,q.fee); add(8,".");
    gold(9,"House earns "); money(9,q.gross-q.fee); add(9," after fee.");
    caption(10,"Standing  ",q.standing); add(10," to "); num(10,q.after);
    row(11,"Uses this family's only stamp.");
    HoursLot local;
    if (hours_lot_quote(ACT_SELL_GOOD,q.good,HOURS_PORT_LOT,&local)==OKAY) {
        row(12,"Sell 2 here for "); money(12,local.total); add(12," in 1/4 shift");
    } else hint(12,"Local sale of 2 unavailable.");
    if (q.left==1u) hint(13,"Offer ends at this bell.");
    else deadline(13,q.left);
    hours_last_provision(3,q.good,HOURS_PORT_LOT);
}

void hours_region_receipt(uint8_t arg) MINE_BANKED
{
    uint8_t ward=arg&3u,station=PLACES+(arg>>3);
    gold(4,arg&RELAY_MARK ? "LOADED BY DOVE RELAY" : "LOADED BY EXPRESS");
    row(5,"For the "); add(5,buyers[ward]);
    if (station<STATIONS) destination(6,station);
    if (R.act_good<GOODS) {
        row(7,"Sent 2 "); add(7,wares[R.act_good]);
        row(11,"Exchange base price +"); money(11,hours_freight_demand(R.act_good));
    }
    row(8,"Buyer paid "); money(8,R.act_value);
    add(8,". Booking fee "); money(8,R.act_cost); add(8,".");
    gold(9,"House earned "); money(9,R.act_value-R.act_cost); add(9," after fee.");
    caption(10,"Standing   ",hours_standing(ward)); add(10,"/100");
    hint(12,"Other entries post at the bell.");
    hint(13,R.turn%6u ? "Family's next offer at the bell." : "New tenders are in.");
}
