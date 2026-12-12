/* Host only. country_test.c supplies the album shared by the two readers. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "album.h"
#include "socket.h"

static const uint8_t costs[FITTINGS]={16,9,18,9,12,14,10,12};
static const uint8_t parts[FITTINGS]={GLASS,TONIC,GLASS,COIL,GLASS,COIL,SEAL,COIL};
static const uint8_t ranks[FITTINGS]={0,1,0,1,1,2,2,2};

/* The action dispatcher clears its receipt before quoting a new order.
 * Once that is done, a refusal must leave the entire House untouched. */
static void refused(uint8_t index,uint8_t why)
{
    Realm before;
    R.act_cost=R.act_value=0;
    R.act_good=NONE;
    memcpy(&before,&R,sizeof R);
    assert(campaign_act(ACT_FIT,index)==why);
    assert(!memcmp(&before,&R,sizeof R));
}

static void inspect(uint8_t index,uint8_t installed)
{
    char price[12];
    snprintf(price,sizeof price,"$%u + 1 ",costs[index]);
    uint8_t side=index&1u;
    memset(&U,0,sizeof U);
    U.page=PG_SOCKET;
    U.ref=index>>1;
    page_socket();
    assert(!U.invalid && U.art==I_SOCKET && U.choices==2);
    assert(U.opcode[side]==OP_REVIEW+ACT_FIT && U.param[side]==index);
    assert(strstr(U.line[U.row[side]],installed ? "Fitted" : price));
    U.page=PG_CONFIRM;
    U.code=ACT_FIT;
    U.arg=index;
    U.choices=0;
    page_socket();
    assert(!U.invalid && strstr(U.line[8],price));
    assert(U.opcode[0]==(installed ? OP_BACK : OP_ACCEPT));
}

static void safeguards(void)
{
    for (uint8_t i=0;i<FITTINGS;++i) {
        campaign_start(0x51a7);
        R.ready=1;
        R.where=CITY;
        Holding *h=&R.site[DISTRICT+(i>>1)];
        for (unsigned bad=FITTINGS;bad<256;++bad) refused(bad,BAD_SITE);
        refused(i,NEED_TITLES);
        h->owned=1;
        R.where=HOME_PIT;
        refused(i,BAD_SITE);
        R.where=CITY;
        h->fault=RUIN;
        refused(i,CLOSED);
        h->fault=CLEAR;
        if (ranks[i]) {
            R.research=ranks[i]-1u;
            refused(i,NEED_TECH);
        }
        R.research=ranks[i];
        refused(i,NEED_GOODS);
        R.inventory[parts[i]]=1;
        R.cash=costs[i]-1u;
        refused(i,SHORT_CASH);
        ++R.cash;
        inspect(i,0);
        assert(campaign_act(ACT_FIT,i)==OKAY);
        assert(!R.turn && !R.cash && R.expenses==costs[i] && h->spent==costs[i]);
        assert(h->known.stock==costs[i] && R.press==(1u<<i) && !R.inventory[parts[i]]);
        assert(R.act_cost==costs[i] && R.act_good==parts[i]);
        inspect(i,1);
        refused(i,ALREADY);
    }
    puts("PASS eight workshop quotes, component, study, lease, cash and duplicate protections");
}

/* Isolate a single lease. A grade one ward earns $2 rent per shift. */
static Holding *workshop(uint8_t w,uint8_t mask,uint8_t automatic)
{
    campaign_start(0);
    R.ready=1;
    R.where=CITY;
    R.home=R.posts[CITY];
    R.press=mask;
    R.cash=30;
    R.research=2;
    Holding *h=&R.site[DISTRICT+w];
    h->owned=h->rank=1;
    h->timer=20;
    R.inventory[campaign_supplies(GLASS+w,0)]=1;
    R.inventory[campaign_supplies(GLASS+w,1)]=1;
    if (automatic) {
        R.officer[0].hired=1;
        assert(campaign_act(ACT_ASSIGN,(DISTRICT+w)*8u+1u)==OKAY);
        assert(campaign_act(ACT_AUTOMATE,w)==OKAY);
    }
    return h;
}

static void batches(void)
{
    for (unsigned mask=0;mask<=255;++mask)
    for (uint8_t w=0;w<WARDS;++w)
    for (uint8_t staffed=0;staffed<2;++staffed) {
        Holding *h=workshop(w,mask,staffed);
        uint8_t bits=(mask>>(w*2u))&3u,ware=GLASS+w;
        uint8_t units=1u+(w<2 && (bits&1));
        uint8_t quiet=(w==1 && (bits&2)) || (w==2 && (bits&1));
        uint8_t premium=!(bits&2) ? 0 : w==0 ? 4 : w==2 ? 6 : w==3 ? 10 : 0;
        uint8_t fee=staffed && !quiet;
        uint8_t income=2u*staffed+premium;
        uint8_t bid=campaign_offer(ware);
        assert(bid==R.price[ware]-2u);
        assert((staffed ? campaign_act(ACT_WAIT,1) : campaign_act(ACT_MAKE,w))==OKAY);
        assert(!R.inventory[campaign_supplies(ware,0)] && !R.inventory[campaign_supplies(ware,1)]);
        assert(R.inventory[ware]==units && R.crafted==units);
        assert(R.press==mask && R.agitation==staffed+(quiet ? 0 : units));
        assert(R.leverage==(!staffed && w==3 && (bits&1)));
        assert(R.cash==30u+income-fee && R.receipts==income && R.expenses==fee);
        assert(h->spent==fee && h->earned==income && h->known.till==income);
        if (staffed) {
            assert(h->known.units==units && h->known.cargo==units);
            assert(h->known.gross==income && h->known.cost==fee);
        }
    }
    puts("PASS all 256 fitting combinations across 2048 hand and standing batches");
}

static void boundaries(void)
{
    for (uint8_t w=0;w<WARDS;++w) {
        uint8_t ware=GLASS+w;
        workshop(w,255,0);
        R.inventory[ware]=99;
        assert(campaign_act(ACT_MAKE,w)==FULL && !R.crafted && R.cash==30);
        R.inventory[ware]=98;
        R.leverage=99;
        R.agitation=249;
        assert(campaign_act(ACT_MAKE,w)==OKAY && R.inventory[ware]==99);
        assert(R.crafted==1 && R.leverage==99 && R.agitation<=250);
        assert(campaign_act(ACT_MAKE,w)==NEED_GOODS && R.crafted==1);
        for (uint8_t failure=0;failure<6;++failure) {
            Holding *h=workshop(w,255,1);
            if (!failure) h->fault=RUIN;
            if (failure==1) h->officer=0;
            if (failure==2) R.officer[0].dead=UNREPORTED;
            if (failure==3) R.inventory[ware]=99;
            if (failure==4) R.inventory[campaign_supplies(ware,1)]=0;
            if (failure==5) h->cargo=99;
            assert(campaign_act(ACT_WAIT,1)==OKAY && !R.crafted);
            assert(!h->known.units && !R.expenses && R.receipts<=2u);
            assert(R.inventory[campaign_supplies(ware,0)]==1);
        }
        Holding *h=workshop(w,255,1);
        R.where=HOME_PIT;
        R.home=R.posts[HOME_PIT];
        assert(campaign_act(ACT_WAIT,1)==OKAY);
        uint8_t due=h->due,units=w<=1 ? 2 : 1;
        uint8_t paid=w==0 ? 6 : w==1 ? 2 : w==2 ? 8 : 12;
        assert(due && !R.inventory[ware] && !R.receipts);
        assert(h->bag==paid && h->letter.cargo==units && !h->known.units);
        do { assert(campaign_act(ACT_WAIT,1)==OKAY); } while (--due);
        assert(R.inventory[ware]==units && R.receipts==paid && h->known.units==units);
    }
    Holding *h=workshop(0,255,0);
    R.cash=R.crafted=h->earned=65534u;
    R.agitation=249;
    assert(campaign_act(ACT_MAKE,0)==OKAY && R.inventory[GLASS]==2);
    assert(R.cash==65535u && h->earned==65535u && R.receipts==1);
    assert(R.crafted==65535u && R.agitation==250);
    h=workshop(0,255,0);
    h->owned=0;
    assert(campaign_act(ACT_MAKE,0)==OKAY && R.crafted==1 && !R.receipts && R.expenses==4);
    for (uint8_t w=0;w<WARDS;++w) {
        workshop(w,255,1);
        R.cash=0;
        assert(campaign_act(ACT_WAIT,1)==OKAY);
        /* Rent arrives after the order. Only a quiet machine can run. */
        assert(R.crafted==(w==1 ? 2 : w==2 ? 1 : 0));
    }
    puts("PASS capped stock and leverage, blocked batches, delayed output and premiums");
}

static void journal(void)
{
    sim_init(0x51a7);
    house_reset();
    campaign_ready();
    campaign_open();
    R.cash=500;
    assert(campaign_act(ACT_TRAVEL,R.posts[CITY])==OKAY);
    for (uint8_t w=0;w<WARDS;++w) assert(campaign_act(ACT_BUY,DISTRICT+w)==OKAY);
    R.research=2;
    memset(R.inventory,8,sizeof R.inventory);
    assert(!R.press);
    for (uint8_t i=0;i<=FITTINGS;++i) {
        if (i) assert(campaign_act(ACT_FIT,i-1u)==OKAY);
        uint8_t expected=(1u<<i)-1u,stock[GOODS];
        uint16_t cash=R.cash;
        memcpy(stock,R.inventory,sizeof stock);
        assert(R.press==expected && campaign_save()==OKAY);
        campaign_start(9);
        campaign_files();
        assert(campaign_restore()==OKAY && R.press==expected);
        assert(R.cash==cash && !memcmp(stock,R.inventory,sizeof stock));
        if (i) refused(i-1u,ALREADY);
    }
    uint8_t glass=R.inventory[GLASS];
    assert(campaign_act(ACT_MAKE,0)==OKAY && R.inventory[GLASS]==glass+2u);
    puts("PASS signed journal from empty sockets through eight successive installations");
}

/* Fill the last three shelves with a distant double mould. The second
 * batch has to share one mail slot with two panes already on the road. */
static void post(void)
{
    sim_init(0);
    house_reset();
    campaign_ready();
    campaign_open();
    R.cash=40;
    R.press=3;
    R.research=1;
    R.inventory[GLASS]=96;
    R.inventory[SALT]=R.inventory[CINDER]=12;
    Holding *h=&R.site[DISTRICT];
    h->owned=h->rank=h->autonomous=1;
    R.site[0].timer=h->timer=30;
    assert(campaign_act(ACT_HIRE,0)==OKAY);
    assert(campaign_act(ACT_ASSIGN,DISTRICT*8u+1u)==OKAY);
    assert(campaign_act(ACT_WAIT,1)==OKAY);
    uint8_t delay=h->due;
    assert(delay>=2 && h->letter.cargo==2 && h->bag==6);
    assert(campaign_act(ACT_WAIT,1)==OKAY);
    assert(R.crafted==3 && R.inventory[GLASS]==96 && h->cargo==1 && h->remitted==6);
    assert(campaign_save()==OKAY);
    Realm finished;
    for (uint8_t run=0;run<2;++run) {
        if (run) {
            campaign_files();
            assert(campaign_restore()==OKAY && R.press==3);
            assert(h->letter.cargo==2 && h->cargo==1 && h->bag==6 && h->remitted==6);
        }
        for (uint8_t i=0;i<delay*2u;++i) assert(campaign_act(ACT_WAIT,1)==OKAY);
        assert(R.inventory[GLASS]==99 && R.crafted==3);
        assert(h->spent==2 && h->earned==R.turn*2u+8u);
        if (!run) memcpy(&finished,&R,sizeof R);
        else assert(!memcmp(&finished,&R,sizeof R));
    }
    /* If the player fills those shelves before arrival, the existing
     * overflow discount and both premiums must still settle just once. */
    assert(campaign_restore()==OKAY);
    R.inventory[GLASS]=99;
    uint16_t before=R.cash;
    campaign_report(DISTRICT,1);
    assert(R.inventory[GLASS]==99 && R.cash==before+12u+6u);
    campaign_report(DISTRICT,1);
    assert(R.cash==before+18u && !h->cargo && !h->due && !h->bag && !h->remitted);
    puts("PASS reserved final three shelves, reload in transit, one settlement on overflow");
}

void socket_test(void)
{
    safeguards();
    batches();
    boundaries();
    journal();
    post();
}
