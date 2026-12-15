#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "album.h"
#include "hours/leaders.h"
#include "hours/market.h"
#include "hours/regional.h"
#include "hours/security.h"
#include "hours/standing.h"
#include "hours/talents.h"
#include "rail.h"
#include "reach.h"
#include "streets.h"
#include "tenders.h"

#define HOUSE_LETTERPRESS_MARKS
#include "hours/marks.h"
#include "face.h"

Realm realm;
Claim claims[PITS];
Album album;

uint8_t campaign_bank(uint8_t bank,uint8_t mirror)
{
    (void)bank;
    (void)mirror;
    return BOOK_BANK;
}

/* This fixture isolates the signature, bell and real Exchange from
 * unrelated mine, mail, disaster and political ticks. */
uint8_t campaign_next(void)
{
    assert(R.ready && !R.ending);
    ++R.turn;
    tender_bell();
    campaign_market();
    return OKAY;
}

static void fixture(uint16_t seed)
{
    campaign_start(seed);
    R.ready=1;
    R.where=CITY;
    R.home=R.posts[CITY];
    R.cash=3000;
    R.loan_terms=5;
    R.turn=18;
    R.research=2;
    HRS.quarter=3;
    memset(HRS.standing,50,sizeof HRS.standing);
    memset(R.inventory,5,sizeof R.inventory);
    R.site[DISTRICT].owned=1;
    R.votes[0]=2;
    hours_market_refresh();
}

static void link(uint8_t from,uint8_t to)
{
    assert(rail_order(ACT_CONNECT,rail_pair(from,to))==OKAY);
    assert(rail_sane());
}

static uint8_t add_service(uint8_t ward,uint8_t service)
{
    for (uint8_t cell=0;cell<TOWN_SIZE;++cell) {
        StreetQuote block;
        street_quote(cell,&block);
        if (block.tile.ward!=ward || !block.cost || block.service!=service || block.tile.active) continue;
        if (!block.tile.held) {
            StreetRoute access;
            street_approach(cell,&access);
            if (!access.count) continue;
            for (uint8_t i=0;i<access.count;++i) assert(street_order(ACT_BLOCK,access.lots[i])==OKAY);
        }
        assert(street_order(ACT_IMPROVE,cell)==OKAY);
        assert(street_sane());
        return cell;
    }
    assert(!"No available parcel for the test service");
    return NONE;
}

static void refuse(uint8_t arg,uint8_t result)
{
    Realm before=R;
    assert(hours_region_order(arg)==result);
    assert(!memcmp(&before,&R,sizeof R));
}

static void measure_routes(void)
{
    fixture(0x51a7);
    HoursPortQuote x,r;
    Realm before=R;
    hours_region_quote(0,0,&x);
    assert(!memcmp(&before,&R,sizeof R));
    uint8_t station=x.station;
    uint8_t express=HOURS_PORT_ARG(0,0,station),relay=HOURS_PORT_ARG(0,1,station);
    assert(x.result==NOT_READY && !x.linked);
    refuse(express,NOT_READY);
    refuse(relay,NOT_READY);
    link(CITY,RELAY);
    refuse(relay,NOT_READY);
    link(RELAY,station);
    assert(rail_service(CITY,station)==2u);
    refuse(express,NOT_READY);
    hours_region_quote(0,1,&r);
    assert(r.linked && r.result==OKAY);
    link(CITY,station);
    hours_region_quote(0,0,&x);
    hours_region_quote(0,1,&r);
    assert(x.result==OKAY && r.result==OKAY && x.station==r.station);
    assert(x.fee==3u && r.fee==7u && x.gross-x.fee>r.gross-r.fee);
    assert(x.favour==1u && r.favour==2u);
    printf("51A7 idle ward: express net $%u / standing +%u, relay net $%u / standing +%u\n",
           x.gross-x.fee,x.favour,r.gross-r.fee,r.favour);

    /* Fit a real matching concession, then close and reopen the works. */
    uint8_t service=add_service(0,ST_GAS);
    R.turn=21;
    hours_market_refresh();
    hours_region_quote(0,0,&x);
    hours_region_quote(0,1,&r);
    assert(r.frontage==HR_TARGETED && r.favour==6u && r.demand==4u);
    assert(r.gross-r.fee>x.gross-x.fee && r.gross-x.gross==9u);
    printf("51A7 gas lamps: express net $%u / standing +%u, relay net $%u / standing +%u\n",
           x.gross-x.fee,x.favour,r.gross-r.fee,r.favour);
    R.site[DISTRICT].fault=STRIKE;
    hours_region_quote(0,1,&r);
    assert(r.frontage==HR_IDLE && r.favour==2u && r.demand==3u);
    assert(x.gross-x.fee>r.gross-r.fee);
    R.site[DISTRICT].fault=CLEAR;
    add_service(0,ST_ARCADE);
    R.turn=21;
    hours_region_quote(0,1,&r);
    assert(r.frontage==HR_WORKING && r.favour==4u && r.demand==3u);
    assert(R.city_data[4]!=service+1u);

    assert(!(HRS.regional[GOODS]&1u));
    assert(campaign_economy(ACT_MAKE,0)==OKAY);
    assert(HRS.regional[GOODS]&1u);
    hours_region_quote(0,1,&r);
    assert(r.batch==3u);
    uint16_t base=r.gross;
    for (uint8_t rank=1;rank<=HOURS_LEVELS;++rank) {
        HRS.science[HX_LOGISTICS]=rank;
        hours_region_quote(0,1,&r);
        assert(r.gross==base+2u*rank);
    }

    /* The live fitting needs a qualified, equipped employee posted here. */
    R.site[RELAY].owned=1;
    assert(hours_gear(HOURS_FIT_ARG(RELAY,HG_CRANE))==OKAY);
    hours_region_quote(0,1,&r);
    assert(!r.crane && r.fee==7u);
    R.officer[0].hired=1;
    R.officer[0].trade=HV_RAIL;
    HRS.leader[0].rank=2;
    HRS.leader[0].xp=48;
    assert(hours_equip(HOURS_KIT_ARG(0,HS_CARGO_TALLY))==OKAY);
    hours_region_quote(0,1,&r);
    assert(!r.crane && r.fee==7u);
    R.site[RELAY].officer=1;
    hours_region_quote(0,1,&r);
    assert(r.crane==4u && r.fee==3u);
    R.officer[0].dead=DEAD;
    hours_region_quote(0,1,&r);
    assert(!r.crane && r.fee==7u);
    puts("PASS same deed, absent routes, one change, direct express, targeted frontage, strike, workshop stamp, five Logistics upgrades and live staffed crane");
}

static void settle(void)
{
    fixture(0x51a7);
    add_service(0,ST_GAS);
    R.turn=18;
    HoursPortQuote q;
    hours_region_quote(0,0,&q);
    uint8_t station=q.station;
    link(CITY,RELAY);
    link(RELAY,station);
    link(CITY,station);
    uint8_t relay=HOURS_PORT_ARG(0,1,station);
    uint8_t express=HOURS_PORT_ARG(0,0,station);
    R.inventory[GLASS]=0;
    refuse(relay,NEED_GOODS);
    R.inventory[GLASS]=1;
    refuse(relay,NEED_GOODS);
    R.inventory[GLASS]=2;
    uint16_t cash=R.cash;
    R.cash=0;
    refuse(relay,SHORT_CASH);
    R.cash=65535u;
    refuse(relay,FULL);
    R.cash=cash;
    R.route=1;
    refuse(relay,CLOSED);
    R.route=0;
    R.where=RELAY;
    refuse(relay,BAD_SITE);
    R.where=CITY;
    R.travelling=1;
    refuse(relay,BAD_SITE);
    R.travelling=0;
    refuse(255u,BAD_SITE);

    hours_region_quote(0,1,&q);
    Realm before=R;
    assert(hours_region_order(relay)==OKAY);
    assert(R.turn==before.turn+1u && HRS.quarter==3);
    assert(R.inventory[GLASS]==0u && R.site[DISTRICT].owned);
    assert(R.cash==before.cash+q.gross-q.fee);
    assert(R.receipts==before.receipts+q.gross && R.expenses==before.expenses+q.fee);
    assert(R.act_good==GLASS && R.act_cost==q.fee && R.act_value==q.gross);
    assert(HRS.standing[0]==56 && HRS.standing[1]==50);
    assert(HRS.audience[0]>>HF_CAUSE_SHIFT==HF_CAUSE_FREIGHT);
    assert(hours_freight_demand(GLASS)==4 && !hours_freight_demand(TONIC));
    assert((R.loan_terms&0x1fu)==0x15u);
    refuse(relay,ALREADY);
    refuse(express,ALREADY);
    assert(tender_order(ACT_INVOICE,0)==ALREADY && tender_order(ACT_SPONSOR,0)==ALREADY);

    /* Remove only the memo from the same market state to measure its role. */
    uint8_t high=hours_market_ask(GLASS);
    HRS.regional[GLASS]=0;
    hours_market_refresh();
    assert(high==hours_market_ask(GLASS)+4u);
    HRS.regional[GLASS]=4;
    assert(campaign_next()==OKAY && hours_freight_demand(GLASS)==3);

    /* The sixth shift settles the old station exactly once before the
     * next destination takes its place in the book. */
    R=before;
    R.turn=23;
    hours_workshop_dispatch(0);
    hours_region_quote(0,1,&q);
    assert(q.left==1 && q.batch==3);
    assert(hours_region_order(relay)==OKAY && R.turn==24);
    assert(!R.inventory[GLASS] && HRS.standing[0]==56 && HRS.regional[GLASS]==4);
    assert(!HRS.regional[GOODS] && R.loan_terms==5 && R.act_value==q.gross);
    refuse(relay,WAIT_DUE);

    R=before;
    assert(tender_order(ACT_INVOICE,0)==OKAY && hours_freight_demand(GLASS)==1);
    assert(R.inventory[GLASS]==1);
    refuse(relay,ALREADY);
    puts("PASS paid totals, real ask uplift and fade, ward standing, sixth-bell settlement, stock, funds, address and route guards, no duplicate payment across counters");
}

static uint8_t measure(const char *s)
{
    uint8_t width=0;
    while (*s) {
        uint8_t c=(uint8_t)*s++;
        if (c=='[' && s[0]=='i' && s[1]==']') {
            width+=mark_advance[INFO_MARK-WARE_MARK];
            s+=2;
        } else if (c>=WARE_MARK && c<=CLOSE_MARK) width+=mark_advance[c-WARE_MARK];
        else { assert(c>=32u && c<32u+sizeof advance); width+=advance[c-32u]; }
    }
    return width ? width-1u : 0;
}

static void check_lines(void)
{
    assert(!U.invalid && U.choices<=8);
    for (uint8_t i=0;i<18u;++i) {
        uint8_t width=measure(U.line[i]);
        if (width>(U.style[i]==4 ? 138u : 150u)) fprintf(stderr,"%u px at row %u: %s\n",width,i,U.line[i]);
        assert(width<=(U.style[i]==4 ? 138u : 150u));
    }
}

static void cards(void)
{
    unsigned checked=0;
    for (uint16_t seed=0x51a7;seed<0x51d7;++seed) {
        fixture(seed);
        memset(&U,0,sizeof U);
        U.ref=NONE;
        hours_page_region(); check_lines(); ++checked;
        for (uint8_t w=0;w<WARDS;++w) {
            R.turn=18;
            HRS.standing[w]=100;
            HoursPortQuote q;
            hours_region_quote(w,0,&q);
            uint8_t station=q.station;
            uint8_t express=HOURS_PORT_ARG(w,0,station),relay=HOURS_PORT_ARG(w,1,station);
            memset(&U,0,sizeof U); U.ref=w;
            hours_page_region(); check_lines(); ++checked;
            if (!rail_linked(CITY,RELAY)) link(CITY,RELAY);
            if (!rail_linked(CITY,station)) link(CITY,station);
            if (!rail_linked(RELAY,station)) link(RELAY,station);
            memset(&U,0,sizeof U); U.ref=w;
            hours_page_region(); check_lines(); ++checked;
            memset(&U,0,sizeof U); U.ref=w; U.leaf=1;
            hours_page_region(); check_lines(); ++checked;
            memset(&U,0,sizeof U);
            R.turn=23; R.crisis=1; R.clock=1;
            hours_region_review(ACT_PORT,express); check_lines(); ++checked;
            memset(&U,0,sizeof U);
            hours_region_review(ACT_PORT,relay); check_lines(); ++checked;
            assert(hours_region_order(relay)==OKAY);
            memset(&U,0,sizeof U);
            hours_region_receipt(relay); check_lines(); ++checked;
            memset(&U,0,sizeof U);
            hours_region_review(ACT_PORT,relay); check_lines(); ++checked;
        }
    }
    printf("PASS %u Consignment Office layouts with native glyph widths\n",checked);
}

int main(void)
{
    measure_routes();
    settle();
    cards();
    return 0;
}
