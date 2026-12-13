/* A fully developed town fixture isolates the five civic privileges.
 * Service sponsorship and all purchases use the real order dispatcher.
 * Geometry and the route to acquire these lots are tested in streets_test. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "album.h"
#include "streets.h"
#include "socket.h"

Album album;

static void fixture(uint16_t seed)
{
    sim_init(seed);
    house_reset();
    campaign_ready();
    house.condition=WORKING;
    house_enter();
    assert(campaign_act(ACT_TRAVEL,R.posts[CITY])==OKAY);
    R.city_stage=2;
    R.research=2;
    R.cash=1000;
    memset(R.inventory,24,sizeof R.inventory);
    for (uint8_t i=0;i<WARDS;++i) {
        Holding *h=R.site+DISTRICT+i;
        h->owned=h->rank=1;
        h->fault=CLEAR;
        h->timer=80;
        R.votes[i]=3;
    }
    for (uint8_t cell=0;cell<TOWN_SIZE;++cell) {
        StreetQuote q;
        street_quote(cell,&q);
        if (!q.cost) continue;
        R.blocks[cell>>3]|=1u<<(cell&7u);
        ++R.city_data[q.tile.ward];
    }
    assert(street_sane());
    for (uint8_t i=4;i<=8;++i) assert(!street_privilege(i));
}

static uint8_t sponsor(uint8_t office)
{
    uint8_t centre=street_address(office);
    static const int8_t edges[]={-1,1,-13,13};
    for (uint8_t j=0;j<4;++j) {
        uint8_t cell=centre+edges[j];
        StreetQuote q;
        street_quote(cell,&q);
        if (!q.cost) continue;
        assert(q.earns==office && q.office==office);
        assert(campaign_act(ACT_IMPROVE,cell)==OKAY);
        assert(street_privilege(office) && street_sane());
        uint8_t w=q.tile.ward;
        R.votes[w]=0;
        assert(!street_privilege(office));
        R.votes[w]=3;
        R.site[DISTRICT+w].fault=RAID;
        assert(!street_privilege(office));
        R.site[DISTRICT+w].fault=CLEAR;
        assert(street_privilege(office));
        return w;
    }
    assert(0 && "no land beside this office");
    return 0;
}

static void withdraw(uint8_t office,uint8_t ward)
{
    for (uint8_t cell=0;cell<TOWN_SIZE;++cell) {
        StreetQuote q;
        street_quote(cell,&q);
        if (q.cost && q.tile.ward==ward && q.office==NONE) {
            assert(q.loses==office && q.earns==NONE);
            assert(campaign_act(ACT_IMPROVE,cell)==OKAY);
            assert(!street_privilege(office) && street_sane());
            return;
        }
    }
    assert(0 && "no alternative service");
}

static void exchange(void)
{
    uint8_t w=sponsor(ST_EXCHANGE);
    for (uint8_t i=0;i<GOODS;i++) for (uint8_t hot=0; hot<2;hot++) {
        R.heat=hot ? 6 : 0;
        uint8_t bid=R.price[i]-2-hot+(i>=GLASS);
        uint16_t cash=R.cash;
        assert(campaign_offer(i)==bid && bid<R.price[i]);
        assert(campaign_act(ACT_SELL_GOOD,i)==OKAY);
        assert(R.cash==cash+bid && R.act_value==bid);
    }
    withdraw(ST_EXCHANGE,w);
    assert(campaign_offer(COIL)==R.price[COIL]-3);
}

static void council(void)
{
    uint8_t w=sponsor(ST_COUNCIL);
    for (uint8_t i=0;i<4;++i) assert(campaign_canvass_price(i)==12);
    R.cash=11;
    assert(campaign_act(ACT_CANVASS,w)==SHORT_CASH && R.cash==11);
    R.cash=12;
    assert(campaign_act(ACT_CANVASS,w)==OKAY && R.act_cost==12);
    R.cash=100;
    withdraw(ST_COUNCIL,w);
    assert(campaign_canvass_price(w)==10u+R.votes[w]*2u);
}

static void college(void)
{
    uint8_t w=sponsor(ST_COLLEGE);
    uint8_t glass=R.inventory[GLASS];
    R.cash=12;
    assert(campaign_act(ACT_FIT,TWIN_MOULD)==SHORT_CASH && R.cash==12);
    assert(R.inventory[GLASS]==glass && !R.press);
    R.cash=13;
    assert(campaign_act(ACT_FIT,TWIN_MOULD)==OKAY && R.act_cost==13);
    assert(R.inventory[GLASS]==glass-1 && !R.cash);
    R.cash=100;
    withdraw(ST_COLLEGE,w);
    assert(campaign_act(ACT_FIT,TWIN_MOULD)==ALREADY);
    assert(campaign_act(ACT_FIT,TWIN_PHIAL)==OKAY && R.act_cost==18);
}

static void bank(void)
{
    uint8_t w=sponsor(ST_BANK);
    assert(campaign_act(ACT_STAND,0)==NEED_MINES);
    R.site[1].owned=1;
    R.site[1].known.fault=RAID;
    R.site[0].known.fault=RAID;
    assert(campaign_surety()==24);
    withdraw(ST_BANK,w);
    assert(campaign_surety()==36);
    sponsor(ST_BANK);
    R.site[0].known.fault=CLEAR;
    assert(campaign_surety()==12);
    R.site[1].known.fault=CLEAR;
    assert(!campaign_surety());
    R.site[1].known.fault=RAID;
    R.cash=11;
    assert(campaign_act(ACT_STAND,0)==SHORT_CASH && !R.victory);
    R.cash=12;
    assert(campaign_act(ACT_STAND,0)==OKAY && R.act_cost==12 && R.victory);
}

static void club(void)
{
    uint8_t w=sponsor(ST_CLUB);
    R.turn=3;
    R.heat=6;
    assert(campaign_act(ACT_WAIT,1)==OKAY && R.heat==5);
    assert(campaign_act(ACT_WAIT,3)==OKAY && R.heat==4);
    withdraw(ST_CLUB,w);
    assert(campaign_act(ACT_WAIT,3)==OKAY && R.heat==4);
    assert(campaign_act(ACT_WAIT,1)==OKAY && R.heat==4);
}

int main(void)
{
    static void (*const tests[])(void)={exchange,council,college,bank,club};
    for (uint16_t i=0;i<256;++i) {
        fixture((uint16_t)(0x51a7u+40503u*i));
        Realm before=R;
        for (uint8_t j=0;j<5;++j) {
            R=before;
            tests[j]();
        }
    }
    puts("Civic privileges: all five live benefits, suspension, transfer and payment on 256 deeds OK.");
    return 0;
}
