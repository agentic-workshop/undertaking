#include <assert.h>
#include <stdio.h>
#include "type.h"
#include "hours/clock.h"
#include "hours/market.h"
#include "hours/regional.h"
#include "hours/standing.h"
#include "streets.h"
#include "face.h"

/* Fixture providers isolate the Exchange, quote pages and clock. The
 * real survey module supplies cash handling and starts each deed. */
Realm realm;
Claim claims[PITS];
Album album;
static uint8_t frontage, close_shift, bill_due;
static unsigned measured, widest_prose, widest_choice;

/* campaign_start now also initialises the field. This price fixture
 * has no active field, people or patents. */
void hours_init(uint8_t legacy)
{
    assert(!legacy);
    R.trial_rules=HOURS_RULES;
    memset(HRS.standing,50,sizeof HRS.standing);
}
uint8_t hours_mix(uint16_t deed,uint8_t key,uint8_t stream)
{
    uint16_t x=(uint16_t)(deed^((uint16_t)key*251u)^((uint16_t)stream*1471u));
    x^=x<<7; x^=x>>9; x^=x<<8;
    return (uint8_t)(x>>8);
}
uint8_t hours_level(uint8_t tech) { return HRS.science[tech]; }
uint8_t hours_standing(uint8_t faction) { return HRS.standing[faction]; }
uint8_t street_privilege(uint8_t office) { return office==ST_EXCHANGE && frontage; }
uint8_t hours_canvass_quote(uint8_t base,uint8_t ward) { (void)ward; return base; }
uint8_t socket_fit(uint8_t arg) { (void)arg; return CLOSED; }
void page_beep(uint8_t sound) { (void)sound; }
uint8_t rail_trip(uint8_t a,uint8_t b,uint8_t foot) { (void)a; (void)b; return foot; }
uint8_t reach_x(uint8_t at) { return at%ATLAS_COLS; }
uint8_t reach_y(uint8_t at) { return at/ATLAS_COLS; }
uint8_t hours_freight_demand(uint8_t ware) { return HRS.regional[ware]; }
void hours_workshop_dispatch(uint8_t ward) { HRS.regional[GOODS]|=1u<<ward; }

uint8_t campaign_next(void)
{
    ++R.turn;
    for (uint8_t i=0;i<GOODS;++i) if (HRS.regional[i]) --HRS.regional[i];
    campaign_market();
    if (bill_due) {
        campaign_pay(13);
        R.inventory[ICHOR]+=2;
    }
    if (close_shift) R.ending=DEVOURED;
    return OKAY;
}

static void fixture(uint16_t deed)
{
    frontage=close_shift=bill_due=0;
    campaign_start(deed);
    R.ready=1;
    R.where=CITY;
    R.home=R.posts[CITY];
    R.cash=30000;
    memset(HRS.standing,50,sizeof HRS.standing);
    memset(&U,0,sizeof U);
}

static uint16_t quote(uint8_t side,uint8_t good,uint8_t units)
{
    Realm before=R;
    HoursLot lot;
    assert(hours_lot_quote(side,good,units,&lot)==OKAY);
    assert(lot.filled==units && lot.first && lot.last);
    assert(!memcmp(&R,&before,sizeof R));
    return lot.total;
}

static void depth(void)
{
    fixture(0x51a7);
    R.inventory[ICHOR]=21;
    uint16_t turn=R.turn, cash=R.cash, shelf=R.supply[ICHOR];
    uint16_t all=quote(ACT_SELL_GOOD,ICHOR,21),first=quote(ACT_SELL_GOOD,ICHOR,11);
    assert(campaign_lot(ACT_SELL_GOOD,ICHOR,11)==OKAY && R.turn==turn);
    uint16_t second=quote(ACT_SELL_GOOD,ICHOR,10);
    assert(all==first+second && second*11u<first*10u);
    assert(campaign_lot(ACT_SELL_GOOD,ICHOR,10)==OKAY);
    assert(R.cash==cash+all && R.supply[ICHOR]==shelf+21 && HRS.quarter==2);
    assert(R.price[ICHOR]==hours_market_ask(ICHOR));
    printf("Ichor at shelf %u: x21 $%u, x11 $%u plus x10 $%u\n",shelf,all,first,second);

    fixture(0x51a7);
    R.supply[ICHOR]=32;
    all=quote(ACT_BUY_GOOD,ICHOR,21); first=quote(ACT_BUY_GOOD,ICHOR,11);
    assert(campaign_lot(ACT_BUY_GOOD,ICHOR,11)==OKAY);
    second=quote(ACT_BUY_GOOD,ICHOR,10);
    assert(all==first+second && second*11u>first*10u);
    printf("Ichor from shelf 32: buy x21 $%u, x11 $%u plus x10 $%u\n",all,first,second);
}

static void guards(void)
{
    fixture(0x51a7);
    Realm before;
    R.supply[SALT]=0;
    before=R;
    assert(campaign_lot(ACT_BUY_GOOD,SALT,1)==NO_STOCK);
    assert(!memcmp(&before,&R,sizeof R));
    R.supply[SALT]=5;
    R.cash=hours_market_ask(SALT)-1u;
    before=R;
    assert(campaign_lot(ACT_BUY_GOOD,SALT,1)==SHORT_CASH);
    assert(!campaign_lot_limit(ACT_BUY_GOOD,SALT) && !memcmp(&before,&R,sizeof R));
    R.inventory[SALT]=1;
    R.cash=65535u;
    before=R;
    assert(campaign_lot(ACT_SELL_GOOD,SALT,1)==FULL);
    assert(!memcmp(&before,&R,sizeof R));
    R.cash=50;
    R.inventory[SALT]=99;
    before=R;
    assert(campaign_lot(ACT_BUY_GOOD,SALT,1)==FULL);
    assert(!memcmp(&before,&R,sizeof R));
    R.inventory[SALT]=0;
    R.cash=quote(ACT_BUY_GOOD,SALT,3)-1u;
    assert(campaign_lot_limit(ACT_BUY_GOOD,SALT)==2);
    printf("Atomic refusal: empty shelf, low cash, full purse, full storage\n");
}

static void reversals(void)
{
    unsigned lots=0;
    for (uint8_t good=0;good<GOODS;++good) {
        fixture(0x51a7);
        frontage=1;
        R.supply[good]=99;
        R.expenses=65530u;
        HRS.science[HX_BROKERAGE]=5u;
        uint16_t max=quote(ACT_BUY_GOOD,good,99);
        assert(campaign_lot_limit(ACT_BUY_GOOD,good)==99);
        R.cash=max;
        assert(campaign_lot(ACT_BUY_GOOD,good,99)==OKAY);
        assert(!R.cash && R.expenses==65535u && R.inventory[good]==99u && HRS.quarter==1u);
        assert(campaign_lot_limit(ACT_SELL_GOOD,good)==99u);
        assert(campaign_lot(ACT_SELL_GOOD,good,99)==OKAY);
        assert(R.cash<max && !R.inventory[good] && R.supply[good]==99u && HRS.quarter==2u);
        for (uint8_t s=1;s<=99u;++s) {
            R.supply[good]=s;
            uint8_t ask=hours_market_ask(good);
            --R.supply[good];
            assert(hours_market_resale_ceiling(good)==ask-1u);
            assert(hours_market_bid(good)<ask);
            ++lots;
        }
    }
    printf("Maximum 99-unit buy and resale on every ware; %u bounded shelf edges at Brokerage V\n",lots);
}

static void drivers(void)
{
    fixture(0x51a7);
    uint8_t quiet=hours_fuel_price(),coal_low=0,coal_high=0,posters=0;
    uint8_t old_notice=NONE,stock[GOODS];
    memcpy(stock,R.supply,GOODS);
    for (uint8_t i=1;i<=28u;++i) {
        campaign_next();
        assert(R.shock<GOODS && R.price[R.shock]==hours_market_ask(R.shock));
        if (R.shock!=old_notice) {
            old_notice=R.shock;
            posters|=1u<<R.shock;
        }
        uint8_t fuel=hours_fuel_price();
        if (fuel<quiet) coal_low=1;
        if (fuel>quiet) coal_high=1;
    }
    assert(posters&(posters-1u));
    assert(coal_low || coal_high);
    assert(memcmp(stock,R.supply,GOODS));
    R.site[DISTRICT].owned=1;
    R.votes[0]=3;
    HRS.standing[HF_GLASS]=65;
    hours_market_refresh();
    assert(R.trade==GLASS);
    uint8_t allied=R.price[GLASS];
    HRS.standing[HF_GLASS]=34;
    hours_market_refresh();
    assert(R.trade==NONE && R.price[GLASS]+4u==allied);
    uint8_t quiet_glass=R.price[GLASS];
    R.site[DISTRICT].units=1;
    hours_market_refresh();
    assert(R.price[GLASS]+2u==quiet_glass);
    R.site[DISTRICT].units=0;
    HRS.regional[GLASS]=4;
    hours_market_refresh();
    assert(R.price[GLASS]==quiet_glass+4u);
    uint8_t base=hours_market_bid(GLASS);
    for (uint8_t rank=1;rank<=5u;++rank) {
        HRS.science[HX_BROKERAGE]=rank;
        assert(hours_market_bid(GLASS)==base+rank);
    }
    fixture(0x51a7);
    R.site[DISTRICT].owned=1;
    HRS.science[HX_METALLURGY]=5;
    R.inventory[CINDER]=R.inventory[SALT]=1;
    assert(campaign_economy(ACT_MAKE,0)==OKAY);
    assert(R.act_value==5 && R.inventory[GLASS]==1 &&
           !R.inventory[CINDER] && !R.inventory[SALT] && HRS.regional[GOODS]==1);
    printf("Observed notice rotation, stock movement, coal change, civic/freight/production prices and patent gains\n");
}

static void measure_card(void)
{
    assert(!U.invalid && U.choices<=12);
    for (uint8_t y=U.start;y<18u;++y) {
        const char *s=U.line[y];
        if (!*s) continue;
        unsigned pixels=0;
        while (*s) {
            uint8_t c=(uint8_t)*s++;
            if (c>=0x80u && c<=0x86u) pixels+=8u;
            else if (c=='[' && s[0]=='i' && s[1]==']') { pixels+=8u; s+=2; }
            else {
                assert(c>=32u && c<32u+sizeof advance);
                pixels+=advance[c-32u];
            }
        }
        --pixels;
        unsigned *width=U.style[y]==4u ? &widest_choice : &widest_prose;
        if (pixels>*width) *width=pixels;
        assert(pixels<=(U.style[y]==4u ? 138u : 150u));
        ++measured;
    }
}

static void clean_card(void)
{
    U.invalid=U.choices=U.start=0;
    memset(U.line,0,sizeof U.line);
    memset(U.style,0,sizeof U.style);
}

static void tickets(void)
{
    fixture(0x51a7);
    R.inventory[ICHOR]=21;
    R.supply[ICHOR]=3;
    HRS.quarter=HOURS_QUARTERS_PER_SHIFT-1u;
    U.ref=ICHOR;
    U.cursor=1;
    uint16_t cash=R.cash, turn=R.turn;
    exchange_key(UI_A);
    assert(U.mark==1 && R.cash==cash && R.turn==turn && HRS.quarter==3);
    exchange_key(UI_UP);
    exchange_key(UI_UP);
    assert(U.mark==21);
    uint16_t gross=quote(ACT_SELL_GOOD,ICHOR,21);
    clean_card();
    page_exchange();
    measure_card();
    char purse[40], total[40], first_last[40];
    strcpy(purse,U.line[12]);
    strcpy(total,U.line[10]);
    strcpy(first_last,U.line[6]);
    exchange_key(UI_B);
    assert(!U.mark && R.cash==cash && R.turn==turn && HRS.quarter==3);
    exchange_key(UI_LEFT);
    assert(U.mark==21);
    bill_due=close_shift=1;
    exchange_key(UI_A);
    assert(U.mark==128u+21u && R.cash==cash+gross-13u && R.ending==DEVOURED);
    assert(R.turn==turn+1u && HRS.quarter==0 && R.inventory[ICHOR]==2u);
    clean_card();
    page_exchange();
    measure_card();
    assert(!strcmp(purse,U.line[12]) && !strcmp(total,U.line[10]) && !strcmp(first_last,U.line[6]));
    exchange_key(UI_A);
    assert(R.turn==turn+1u);
    printf("Last-quarter ticket preserves %s and %s after bill, delivery and crisis\n",total,purse);
}

static void cards(void)
{
    fixture(0x51a7);
    R.cash=65535u;
    R.research=2;
    for (uint8_t shift=0;shift<40u;++shift) {
        for (uint8_t i=0;i<GOODS;++i) {
            U.ref=i;
            R.inventory[i]=99;
            clean_card();
            page_exchange();
            measure_card();
            for (uint8_t tab=0;tab<2u;++tab) {
                U.tab=tab;
                clean_card();
                hours_page_market();
                measure_card();
            }
        }
        campaign_next();
    }
    printf("%u actual Exchange rows measured, prose %u px, choices %u px\n",
           measured,widest_prose,widest_choice);
}

int main(void)
{
    depth();
    guards();
    reversals();
    drivers();
    tickets();
    cards();
    return 0;
}
