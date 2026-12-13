/* ONO-118. The host makes the market fixtures; only the campaign code
 * quotes and settles orders. No simulation of a menu or a human tap. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "album.h"
#include "streets.h"

#ifdef NDEBUG
#error Keep assertions enabled for Exchange tests
#endif

Album album;
static unsigned matches, limits, refusals;
static const uint8_t action[]={ACT_BUY_GOOD,ACT_SELL_GOOD};

static void fixture(void)
{
    campaign_start(0x51a7);
    R.ready=1;
    R.where=CITY;
    R.home=R.posts[CITY];
    R.turn=64;
    R.crisis=1;
    R.clock=7;
    R.cash=30000;
    R.receipts=30000;
    R.act_cost=11;
    R.act_value=23;
    R.act_good=TONIC;
    memset(R.inventory,10,sizeof R.inventory);
    memset(R.supply,10,sizeof R.supply);
}

/* Use actual contiguous city blocks and one sponsored Exchange frontage.
 * Failing its ward below must revoke the bonus without changing asks. */
static uint8_t sponsor(void)
{
    R.city_stage=2;
    for (uint8_t w=0;w<WARDS;++w) {
        R.site[DISTRICT+w].owned=1;
        R.votes[w]=3;
    }
    uint8_t ward=NONE;
    for (uint8_t cell=0;cell<TOWN_SIZE;++cell) {
        StreetQuote q;
        street_quote(cell,&q);
        if (!q.cost) continue;
        R.blocks[cell>>3]|=1u<<(cell&7u);
        ++R.city_data[q.tile.ward];
        if (q.office==ST_EXCHANGE && ward==NONE) {
            ward=q.tile.ward;
            R.city_data[4+ward]=cell+1u;
        }
    }
    assert(ward<WARDS && street_sane() && street_privilege(ST_EXCHANGE));
    return ward;
}

static void refuse(uint8_t code,uint8_t ware,uint8_t n,uint8_t reason)
{
    Realm before;
    memcpy(&before,&R,sizeof R);
    if (n==1) assert(campaign_lot_limit(code,ware)==0);
    assert(campaign_lot_check(code,ware,n)==reason);
    assert(!memcmp(&before,&R,sizeof R));
    assert(campaign_lot(code,ware,n)==reason);
    assert(!memcmp(&before,&R,sizeof R));
    if (n==1 && (code==ACT_BUY_GOOD || code==ACT_SELL_GOOD)) {
        /* The dispatcher routinely clears the last receipt. Start clear
         * so the same byte-level comparison applies to its single order. */
        Realm clear;
        R.act_value=R.act_cost=0;
        R.act_good=NONE;
        memcpy(&clear,&R,sizeof R);
        assert(campaign_act(code,ware)==reason && !memcmp(&clear,&R,sizeof R));
        memcpy(&R,&before,sizeof R);
    }
    ++refusals;
}

static void invalid(void)
{
    fixture();
    for (unsigned i=0;i<=255;++i) {
        if (i!=ACT_BUY_GOOD && i!=ACT_SELL_GOOD) refuse(i,GLASS,1,BAD_SITE);
        for (unsigned a=0;a<2;++a) {
            if (i>=GOODS) refuse(action[a],i,1,BAD_SITE);
            if (!i || i>99) refuse(action[a],GLASS,i,BAD_SITE);
        }
    }
    uint8_t *closing[]={&R.ready,&R.looking,&R.route,&R.ending,&R.travelling,&R.where};
    for (unsigned f=0;f<sizeof closing/sizeof closing[0];++f) {
        uint8_t old=*closing[f];
        *closing[f]=!old;
        for (unsigned a=0;a<2;++a) refuse(action[a],GLASS,1,f<4 ? CLOSED : BAD_SITE);
        *closing[f]=old;
    }
    R.price[GLASS]=0;
    refuse(ACT_BUY_GOOD,GLASS,1,CLOSED);
    R.price[GLASS]=1;
    assert(!campaign_offer(GLASS) && !campaign_offer(NONE));
    refuse(ACT_SELL_GOOD,GLASS,1,CLOSED);
    R.supply[SALT]=100;
    refuse(ACT_BUY_GOOD,SALT,1,FULL);
    refuse(ACT_SELL_GOOD,SALT,1,FULL);
}

static void series(uint8_t ware,uint8_t sell,uint8_t sponsored)
{
    uint8_t code=action[sell];
    uint8_t ask=R.price[ware],bid=ask-2-(R.heat>=6)+(sponsored && ware>=GLASS);
    assert(bid<ask && campaign_offer(ware)==bid);
    R.inventory[ware]=sell ? 99 : 0;
    R.supply[ware]=sell ? 0 : 99;
    Realm start, singles;
    memcpy(&start,&R,sizeof R);
    assert(campaign_lot_limit(code,ware)==99);
    assert(!memcmp(&start,&R,sizeof R));
    memcpy(&singles,&start,sizeof R);
    for (uint8_t n=1;n<=99;++n) {
        memcpy(&R,&singles,sizeof R);
        assert(campaign_act(code,ware)==OKAY);
        memcpy(&singles,&R,sizeof R);
        memcpy(&R,&start,sizeof R);
        assert(campaign_lot_check(code,ware,n)==OKAY);
        assert(!memcmp(&start,&R,sizeof R));
        assert(campaign_lot(code,ware,n)==OKAY);
        assert(!memcmp(&R,&singles,sizeof R));
        assert(R.inventory[ware]==(sell ? 99-n : n) && R.supply[ware]==99-R.inventory[ware]);
        assert(R.act_good==ware && R.act_cost==(sell ? 0 : ask) && R.act_value==(sell ? bid : 0));
        assert(R.cash==(sell ? start.cash+n*bid : start.cash-n*ask));
        assert(R.receipts==start.receipts+(sell ? n*bid : 0));
        assert(R.expenses==start.expenses+(sell ? 0 : n*ask));
        assert(R.turn==start.turn && R.clock==start.clock && R.rng==start.rng);
        assert(campaign_lot_limit(code,ware)==99-n);
        ++matches;
    }
    refuse(code,ware,1,sell ? NEED_GOODS : NO_STOCK);
    assert(campaign_lot(action[!sell],ware,99)==OKAY);
    assert(R.inventory[ware]==start.inventory[ware] && R.supply[ware]==start.supply[ware]);
    assert(R.cash==start.cash-99*(ask-bid));
    memcpy(&R,&start,sizeof R);
}

/* Walk one unit at a time with ample funds or a budget one dollar
 * shy of the next unit. Exercise every pair of shelf counts. */
static void capacity(uint8_t sell)
{
    fixture();
    uint8_t code=action[sell],unit=sell ? 5 : 7;
    R.price[SALT]=7;
    for (unsigned stock=0;stock<=99;++stock) for (unsigned held=0;held<=99;++held) {
        R.inventory[SALT]=sell ? stock : held;
        R.supply[SALT]=sell ? held : stock;
        for (unsigned budget=0;budget<2;++budget) {
            unsigned funds=budget ? (stock*17+held*29)%100*unit+unit-1 : 65535;
            R.cash=sell ? 65535-funds : funds;
            unsigned n=0;
            while (n<stock && held+n<99 && (n+1)*unit<=funds) ++n;
            uint8_t why=(held+n==99 || sell) ? FULL : SHORT_CASH;
            if (n==stock) why=sell ? NEED_GOODS : NO_STOCK;
            Realm before;
            memcpy(&before,&R,sizeof R);
            assert(campaign_lot_limit(code,SALT)==n && !memcmp(&before,&R,sizeof R));
            if (n<99) refuse(code,SALT,n+1,why);
            if (n) {
                assert(campaign_lot(code,SALT,n)==OKAY);
                assert(!campaign_lot_limit(code,SALT));
                assert(R.cash==(sell ? before.cash+n*unit : before.cash-n*unit));
                memcpy(&R,&before,sizeof R);
            }
            ++limits;
        }
    }
}

/* The shift 64 sale from the 51A7 controller workload, transcribed
 * into a fixture to check the previous fifty sales in three orders. */
static void surplus(void)
{
    static const uint8_t price[]={8,6,13},stock[]={28,20,12},supply[]={8,11,8};
    static const uint8_t keep[]={5,4,1};
    fixture();
    R.cash=116;
    R.receipts=375;
    R.expenses=259;
    uint16_t rng=R.rng;
    for (uint8_t i=0;i<RAW;++i) {
        R.inventory[i]=stock[i];
        R.supply[i]=supply[i];
        R.price[i]=price[i];
        assert(campaign_lot(ACT_SELL_GOOD,i,stock[i]-keep[i])==OKAY);
    }
    assert(!memcmp(R.inventory,keep,RAW) && R.cash==439 && R.receipts==698 && R.expenses==259);
    assert(R.turn==64 && R.rng==rng && R.clock==7);
}

static void boundaries(void)
{
    fixture();
    R.inventory[SEAL]=0;
    R.supply[SEAL]=99;
    R.price[SEAL]=255;
    R.expenses=65530;
    R.receipts=65535;
    R.cash=99u*255u;
    assert(campaign_lot(ACT_BUY_GOOD,SEAL,99)==OKAY && !R.cash && R.expenses==65535);
    R.receipts=65530;
    R.cash=65535u-99u*253u;
    assert(campaign_lot(ACT_SELL_GOOD,SEAL,99)==OKAY && R.cash==65535 && R.receipts==65535);

    fixture();
    uint8_t ward=sponsor();
    R.price[GLASS]=22;
    R.cash=65535u-200u;
    assert(campaign_lot_check(ACT_SELL_GOOD,GLASS,10)==FULL);
    R.heat=6;
    assert(campaign_lot_check(ACT_SELL_GOOD,GLASS,10)==OKAY);
    R.heat=5;
    refuse(ACT_SELL_GOOD,GLASS,10,FULL);
    R.site[DISTRICT+ward].fault=STRIKE;
    assert(!street_privilege(ST_EXCHANGE));
    assert(campaign_lot(ACT_SELL_GOOD,GLASS,10)==OKAY && R.cash==65535);
    assert(campaign_lot_check(ACT_BUY_GOOD,GLASS,20)==OKAY);
    R.supply[GLASS]--;
    refuse(ACT_BUY_GOOD,GLASS,20,NO_STOCK);
    R.cash=21;
    refuse(ACT_BUY_GOOD,GLASS,1,SHORT_CASH);
}

int main(void)
{
    invalid();
    capacity(0);
    capacity(1);
    surplus();
    boundaries();
    fixture();
    for (uint8_t privilege=0;privilege<2;++privilege) {
        if (privilege) sponsor();
        for (uint8_t heat=5;heat<=6;++heat) {
            R.heat=heat;
            for (uint8_t i=0;i<GOODS;++i) {
                series(i,0,privilege);
                series(i,1,privilege);
            }
        }
    }
    printf("PASS Exchange: %u lots match individual actions, %u capacity checks, "
           "%u atomic refusals\n",matches,limits,refusals);
    return 0;
}
