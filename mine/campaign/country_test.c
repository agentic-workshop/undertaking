/* Linked only into the host model test. The ROM and the page layout test
 * use the album in navigation.c. Exercise orders through campaign_act. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "album.h"
#include "country.h"

Album album;

static void card(uint8_t news)
{
    memset(&U,0,sizeof U);
    if (news) country_news();
    else country_page();
    assert(!U.invalid && U.choices && U.art);
}

/* Each atlas offers the same 27 distinct witnesses, in different places.
 * The geographic constraint still allows nine addresses per witness per
 * chart. Check that every one actually occurs, even on the zero deed. */
static void addresses(void)
{
    enum { WILD=HEXES-PLACES };
    char label[WILD][40];
    uint64_t located[CHARTS][WILD]={{0}};
    unsigned names=0;
    for (uint32_t seed=0;seed<=65535u;++seed) {
        campaign_start((uint16_t)seed);
        uint16_t rng=R.rng;
        uint32_t seen=0;
        for (uint8_t h=0;h<HEXES;++h) {
            if (campaign_at(h)!=NONE) continue;
            country_label(15,h);
            assert(!U.invalid && strcmp(U.line[15],"Wild country"));
            unsigned i=0;
            while (i<names && strcmp(label[i],U.line[15])) ++i;
            if (i==names) {
                assert(!seed && names<WILD);
                strcpy(label[names++],U.line[15]);
            }
            assert(!(seen&(1u<<i)));
            seen|=1u<<i;
            located[R.map][i]|=UINT64_C(1)<<h;
        }
        assert(seen==(1u<<WILD)-1u && R.rng==rng);
    }
    for (unsigned i=0;i<CHARTS;++i) for (unsigned n=0;n<WILD;++n) {
        unsigned count=0;
        for (uint64_t v=located[i][n];v;v>>=1) count+=v&1u;
        assert(count==9);
    }
    puts("PASS 65536 deeds, 27 unique wild sites per deed, 9 addresses per witness per chart");
}

static uint8_t known(const uint8_t *bits,uint8_t h)
{
    return !!(bits[h>>3]&(1u<<(h&7u)));
}

static void choose(uint8_t offer)
{
    uint8_t h=R.home;
    uint16_t turn=R.turn;
    card(0);
#ifdef MINE_HOURS
    assert(U.opcode[offer]==OP_REVIEW+ACT_SURVEY && U.param[offer]==offer);
#else
    assert(U.opcode[offer]==OP_ACTION+ACT_SURVEY && U.param[offer]==offer);
#endif
    assert(campaign_act(ACT_SURVEY,offer)==OKAY);
    assert(R.turn==turn+1 && known(R.found,h) && known(R.bargain,h)==offer);
    card(1);
    char line[40];
    strcpy(line,U.line[7]);
    card(0);
    assert(!strcmp(line,U.line[7]));
    for (uint8_t i=0;i<U.choices;++i) {
        assert(U.opcode[i]!=OP_REVIEW+ACT_SURVEY);
        assert(U.opcode[i]!=OP_ACTION+ACT_SURVEY);
        if (U.opcode[i]==PG_RIDE) {
            assert(campaign_at(U.param[i])==NONE && !known(R.found,U.param[i]));
            country_label(15,U.param[i]);
            assert(!strncmp(U.line[15],U.line[5],strcspn(U.line[5]," ")));
        }
    }
}

static void blocked(uint8_t offer,uint8_t why)
{
    Realm before=R;
    before.act_cost=before.act_value=0;
    before.act_good=NONE;
    assert(campaign_act(ACT_SURVEY,offer)==why);
    assert(!memcmp(&before,&R,sizeof R));
}

static void walk(uint16_t seed)
{
    campaign_start(seed);
    R.ready=1;
    blocked(0,BAD_SITE);
    unsigned count=0;
    for (uint8_t h=0;h<HEXES;++h) {
        if (campaign_at(h)!=NONE) continue;
        assert(campaign_act(ACT_TRAVEL,h)==OKAY);
        blocked(2,BAD_SITE);
        uint16_t cash=R.cash;
        uint8_t bag[RAW];
        memcpy(bag,R.inventory,sizeof bag);
        choose(0);
        assert(R.cash==cash+R.act_value && R.act_value>=6u && !R.act_cost);
        assert(R.act_good<RAW && R.inventory[R.act_good]==bag[R.act_good]+2u);
        assert(R.insight==(++count>9u ? 9u : count));
        blocked(0,ALREADY);
        blocked(1,ALREADY);
    }
    assert(count==27 && R.leverage==9u);
}

/* Isolate the local price from mail, automatic production and collection.
 * Private deals are fixtures with a funded House and an unmatured note. */
static void fixture(uint8_t h)
{
    campaign_start(0);
    R.ready=1;
    R.home=R.focus=h;
    R.where=NONE;
    R.cash=100;
    R.agitation=20;
    R.creditor=3;
    R.debt=30;
    R.deadline=12;
}

static void offers(void)
{
    unsigned kinds=0;
    for (uint8_t h=0;h<HEXES;++h) {
        fixture(h);
        if (campaign_at(h)!=NONE) continue;
        choose(1);
        assert(!R.insight && R.cash==100+R.act_value-R.act_cost);
        assert(R.log[0].kind==EV_FOUND && R.log[0].ref==h && R.log[0].value==R.act_value);
        uint8_t cost=R.act_cost;
        if (cost==10) {
            kinds|=1;
            assert(R.leverage==1);
        } else if (cost==8) {
            kinds|=2;
            assert(R.site[HOME_PIT].patrol==2);
        } else if (cost==5) {
            kinds|=4;
            assert(R.inventory[TONIC]==1 && R.act_good==TONIC);
        } else if (cost==7) {
            kinds|=8;
            assert(R.agitation==3);
            fixture(h);
            R.crisis=1; R.clock=10;
            choose(1);
            assert(R.clock==12);
        } else if (R.debt!=30u) {
            kinds|=16;
            assert(R.heat==4 && R.debt==6);
            fixture(h);
            R.creditor=R.debt=0;
            blocked(1,NOT_READY);
            R.creditor=3; R.debt=11;
            choose(1);
            assert(!R.debt && !R.creditor && !R.deadline);
        } else if (R.act_value==26) {
            kinds|=32;
            assert(R.heat==3);
        } else {
            assert(R.agitation==33);
            if (R.act_value==22) kinds|=64;
            else {
                kinds|=128;
                assert(R.inventory[COIL]==1 && R.act_good==COIL);
                fixture(h);
                R.inventory[COIL]=99;
                blocked(1,FULL);
            }
            fixture(h);
            R.crisis=1; R.clock=3;
            blocked(1,RISK);
            R.clock=4;
            choose(1);
            assert(R.clock==1);
        }
        blocked(0,ALREADY);
        if (cost) {
            fixture(h);
            R.cash=cost-1u;
            blocked(1,SHORT_CASH);
            choose(0);
        }
    }
    assert(kinds==255u);
}

static void contacts(void)
{
    /* Seed zero. A quote must not consume a random draw or change when
     * reread. The best matching officer earns their exact posted rate. */
    uint8_t h=0;
    campaign_start(0);
    while (campaign_at(h)!=NONE) ++h;
    fixture(h);
    Realm state=R;
    card(0);
    char quote[40];
    strcpy(quote,U.line[11]);
    card(0);
    assert(!memcmp(&R,&state,sizeof R) && !strcmp(quote,U.line[11]));
    choose(0);
    uint8_t base=R.act_value;
    fixture(h);
    for (uint8_t i=0;i<3;++i) {
        Officer *o=R.officer+i;
        o->trade=i; o->hired=1; o->grade=3; o->victories=4;
    }
    choose(0);
    assert(R.act_value==base+5);
    fixture(h);
    R.insight=9;
    R.cash=65534;
    memset(R.inventory,99,sizeof R.inventory);
    choose(0);
    assert(R.insight==9 && R.inventory[R.act_good]==99 && R.cash==65535 && R.act_value==1);
}

static void restore_case(void)
{
    sim_init(0);
    house_reset();
    campaign_ready();
    campaign_open();
    uint8_t h=0;
    while (campaign_at(h)!=NONE) ++h;
    assert(campaign_act(ACT_TRAVEL,h)==OKAY);
    R.cash=100;
    R.agitation=20;
    R.creditor=3; R.deadline=12; R.debt=30;
    choose(1);
    uint8_t next[2],n=0;
    for (uint8_t i=0;i<U.choices;++i) if (U.opcode[i]==PG_RIDE) next[n++]=U.param[i];
    assert(n==2 && next[0]!=next[1]);
    assert(campaign_save()==OKAY);
    assert(campaign_act(ACT_TRAVEL,next[0])==OKAY);
    choose(0);
    assert(campaign_restore()==OKAY && R.home==h && R.where==NONE);
    assert(known(R.bargain,h) && !known(R.found,next[0]));
    blocked(0,ALREADY);
    blocked(1,ALREADY);
    uint8_t leverage=R.leverage;
    for (uint8_t i=0;i<2;++i) {
        assert(campaign_act(ACT_TRAVEL,next[i])==OKAY);
        choose(0);
    }
    assert(R.leverage==leverage);
}

void country_test(void)
{
    addresses();
    for (uint16_t i=0;i<32;++i) walk((uint16_t)(i*40503u));
    offers();
    contacts();
    restore_case();
    puts("PASS public surveys, eight private terms, bounded stock, fees, leads, saved and spent sites");
}
