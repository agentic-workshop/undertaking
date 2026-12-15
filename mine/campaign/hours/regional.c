#include "type.h"
#include "market.h"
#include "regional.h"
#include "security.h"
#include "standing.h"
#include "rail.h"
#include "reach.h"
#include "streets.h"
#include "tenders.h"

enum { RELAY_MARK=4u, EXPRESS_FEE=3u, TRANSFER_FEE=7u };

/* For each good, the last outbound order leaves a request for further
 * deliveries. Book the incoming shift too, then count down before the
 * Exchange sets that shift's prices. Byte GOODS is the workshop seal. */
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
    uint8_t premium=10;
    if (relay) {
        q->crane=hours_gear_rent(RELAY) ? 4u : 0u;
        q->fee=TRANSFER_FEE-q->crane;
        q->favour=2u+2u*q->frontage;
        q->demand=3u+(q->frontage==HR_TARGETED);
        premium=7u+6u*q->frontage;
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
    gold(y,"Closes in "); num(y,shifts);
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
    case ALREADY: return "The family seal is spent.";
    case NOT_READY: return "Rail link missing.";
    case NEED_GOODS: return "Put 2 pieces in stock.";
    case SHORT_CASH: return "Cash needed to book.";
    case FULL: return "Purse cannot take payment.";
    default: return "The office is closed.";
    }
}

static void roster(void)
{
    headline(0,"CONSIGNMENT OFFICE");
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
    hint(13,"One seal per family each book.");
    option(14,PG_MANUAL,HI_TENDER,"[i] Night Mail terms");
    option(15,PG_TENDERS,0,"Sixth Bell tenders");
    footer("A Choose    B Back");
}

static void route(uint8_t y,uint8_t ward,uint8_t relay,const HoursPortQuote *q)
{
    const char *name=relay ? "Dove Relay" : "Express";
    if (q->result==NOT_READY) {
        uint8_t first=relay && rail_linked(CITY,RELAY) ? RELAY : CITY;
        uint8_t last=relay && first==CITY ? RELAY : q->station;
        uint8_t second=last==RELAY && !rail_linked(RELAY,q->station);
        uint16_t price=rail_price(first,last);
        option(y,PG_LINK,rail_pair(first,last),name);
        add(y,"   Rail "); money(y,price);
        if (second) {
            price+=rail_price(RELAY,q->station);
            hint(y+1u,"Both "); money(y+1u,price); add(y+1u,"   Pays +");
        } else hint(y+1u,"Once linked   +");
        money(y+1u,q->gross-q->fee);
        return;
    }
    if (q->result!=OKAY) {
        gold(y,name);
        hint(y+1u,refusal(q->result));
        if (q->result==SHORT_CASH) { add(y+1u," "); money(y+1u,q->fee); }
        return;
    }
    review(y,ACT_PORT,HOURS_PORT_ARG(ward,relay,q->station),name);
    add(y,"   +"); money(y,q->gross-q->fee);
    row(y+1u,"Fee "); money(y+1u,q->fee);
    add(y+1u,"   Standing +"); num(y+1u,q->favour);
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
        option(8,OP_STATION,CITY,"Find Saint Orra");
        return;
    }
    route(6,ward,0,&express);
    route(9,ward,1,&relay);
    option(11,PG_MANUAL,HI_STANDING,"[i] Family standing "); num(11,express.standing); add(11,"/100");
    option(12,PG_MILL,ward,"Visit "); add(12,wards[ward]);
    option(13,PG_GOOD,express.good,"Market for "); add(13,wares[express.good]);
    option(14,OP_STATION,express.station,"Find "); reach_name(14,express.station);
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
        hint(2,"Read live terms at Saint Orra.");
        option(4,OP_STATION,CITY,"Find Saint Orra");
        return;
    }
    dollar_option(2,HI_PORT_BONUS,"[i] Relay frontage",6u*q.frontage);
    row(3,q.frontage==HR_TARGETED ? "The buyer uses this service." :
          q.frontage==HR_WORKING ? "Ward service is running." : "Ward service is idle.");
    row(4,"Buyer seeks "); add(4,frontage_names[ward]);
    option(5,PG_MANUAL,HI_BID,"[i] Base is the bid for 2");
    dollar_option(6,HI_PORT_BONUS,"[i] Made this book",q.batch);
    dollar_option(7,HI_CHARTER,"[i] Local charter",q.charter);
    dollar_option(8,HI_TECH_BASE+HX_LOGISTICS,"[i] Logistics",q.logistics);
    dollar_option(9,(uint8_t)(HI_GEAR_BASE+HG_CRANE),"[i] Crane saves",q.crane);
    hint(10,"    Requires Cargo Tally.");
    dollar_option(11,HI_FREIGHT,"[i] Current demand",hours_freight_demand(q.good));
    if (R.city_data[4u+ward]) option(14,PG_BLOCK,R.city_data[4u+ward]-1u,"Inspect ward service");
    else option(14,PG_WARD,ward,"Inspect the ward");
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
    row(4,relay ? "Change at Dove Relay" : "Send by express");
    row(5,"For the "); add(5,buyers[ward]);
    destination(6,q.station);
    load_line(7,q.good);
    if (q.result!=OKAY) {
        hint(9,refusal(q.result));
        return;
    }
    row(8,"Gross "); money(8,q.gross); add(8,"   Fee "); money(8,q.fee);
    gold(9,"Paid to House +"); money(9,q.gross-q.fee);
    caption(10,"Standing  ",q.standing); add(10," to "); num(10,q.after);
    row(11,"Freight demand +"); money(11,q.demand);
    if (q.left==1u) hint(12,"The Sixth Bell rings after this.");
    if (R.crisis && R.clock<=1u) gold(13,"The crisis clock runs out.");
}

void hours_region_receipt(uint8_t arg) MINE_BANKED
{
    uint8_t ward=arg&3u,station=PLACES+(arg>>3);
    gold(4,arg&RELAY_MARK ? "LOADED BY DOVE RELAY" : "LOADED BY EXPRESS");
    row(5,"For the "); add(5,buyers[ward]);
    if (station<STATIONS) destination(6,station);
    if (R.act_good<GOODS) {
        row(7,"Sent 2 "); add(7,wares[R.act_good]);
        row(11,"Freight demand +"); money(11,hours_freight_demand(R.act_good));
    }
    row(8,"Gross "); money(8,R.act_value); add(8,"   Fee "); money(8,R.act_cost);
    gold(9,"Paid to House +"); money(9,R.act_value-R.act_cost);
    caption(10,"Standing   ",hours_standing(ward)); add(10,"/100");
    hint(13,R.turn%6u ? "Family seal spent for this book." : "New tenders are in.");
}
