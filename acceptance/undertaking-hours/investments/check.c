#include "album.h"
#include "hours/fuel.h"
#include "hours/leaders.h"
#include "hours/regional.h"
#include "hours/risk.h"
#include "hours/security.h"
#include "hours/talents.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

Album album;
#define v house_video
#define HOUSE_LETTERPRESS_MARKS
#include "face.h"
#include "letterpress.h"

static unsigned cards, widest, widest_choice;

static void start(void)
{
    sim_init(0x51a7);
    house_reset();
    campaign_start(mine_sim.seed);
    campaign_ready();
    house.condition=WORKING;
    house_enter();
    assert(R.ready && !R.looking);
    R.where=CITY;
    R.home=R.focus=R.posts[CITY];
    R.cash=1000;
    for (uint8_t id=0;id<TITLES;++id) {
        R.site[id].owned=1;
        R.site[id].rank=1;
        R.site[id].timer=20;
        if (id && id<PITS) campaign_new_pit(id);
    }
    R.press=0xff;
    R.agitation=40;
    R.heat=8;
}

static void width(void)
{
    assert(!U.invalid && U.choices<=8u);
    ++cards;
    for (uint8_t y=0;y<18u;++y) {
        unsigned n=measure(U.line[y]);
        assert(n<=150u);
        if (n>widest) widest=n;
    }
    for (uint8_t o=0;o<U.choices;++o) {
        unsigned n=measure(U.line[U.row[o]]);
        assert(n<=138u);
        if (n>widest_choice) widest_choice=n;
    }
}

static void page(uint8_t id,uint8_t tab)
{
    Realm before=R;
    memset(&U,0,sizeof U);
    U.ref=id;
    U.tab=tab;
    hours_page_security();
    assert(!memcmp(&R,&before,sizeof R));
    width();
}

static void quote(uint8_t code,uint8_t arg)
{
    Realm before=R;
    memset(&U,0,sizeof U);
    hours_secure_review(code,arg);
    assert(!memcmp(&R,&before,sizeof R));
    width();
}

static void refuse(uint8_t code,uint8_t arg,uint8_t why)
{
    Realm before=R;
    assert(campaign_act(code,arg)==why);
    assert(!memcmp(&R,&before,sizeof R));
}

static void work_invoices(void)
{
    start();
    Realm bare=R;
    for (uint8_t id=0;id<TITLES;++id) {
        page(id,0);
        assert(U.choices==8);
        for (uint8_t h=0;h<HZ_COUNT;++h) {
            assert(U.opcode[2u*h]==PG_MANUAL && U.param[2u*h]==HI_DARK+h);
            assert(U.opcode[2u*h+1u]==OP_REVIEW+ACT_SECURE);
            assert(U.param[2u*h+1u]==HOURS_FIT_ARG(id,h));
        }
        for (uint8_t h=0;h<HZ_COUNT;++h) {
            R=bare;
            uint8_t arg=HOURS_FIT_ARG(id,h);
            uint8_t old=hours_risk_with(id,h,0,HG_PLAIN);
            uint8_t next=hours_risk_with(id,h,1u<<h,HG_PLAIN);
            quote(ACT_SECURE,arg);
            unsigned cost, current, projected;
            assert(sscanf(U.line[6],"House pays $%u",&cost)==1);
            for (uint8_t k=0;k<HZ_COUNT;++k) {
                assert(sscanf(U.line[8u+k],"%*s %u > %u",&current,&projected)==2);
                assert(current==hours_risk_with(id,k,0,HG_PLAIN));
                assert(projected==hours_risk_with(id,k,1u<<h,HG_PLAIN));
            }
            assert(next<=old && cost>=16u && cost<=24u);
            R.cash=cost-1u;
            quote(ACT_SECURE,arg);
            assert(strstr(U.line[13],"too low"));
            refuse(ACT_SECURE,arg,SHORT_CASH);
            R.cash=cost;
            assert(campaign_act(ACT_SECURE,arg)==OKAY);
            assert(HRS.security[id]==(1u<<h) && R.press==0xff);
            assert(R.cash==0 && R.expenses==bare.expenses+cost && R.act_cost==cost);
            assert(R.site[id].spent==bare.site[id].spent+cost);
            assert(HRS.quarter==1 && R.turn==bare.turn);
            refuse(ACT_SECURE,arg,ALREADY);
            refuse(ACT_SECURE,HOURS_FIT_ARG(id,h^1u),FULL);
            quote(ACT_SECURE,HOURS_FIT_ARG(id,h^1u));
            assert(strstr(U.line[12],"other work"));
            page(id,0);
            assert(U.choices==6);
        }
        R=bare;
    }
    refuse(ACT_SECURE,HOURS_FIT_ARG(TITLES,0),BAD_SITE);
    refuse(ACT_SECURE,HOURS_FIT_ARG(0,HZ_COUNT),BAD_SITE);
    R.site[RELAY].owned=0;
    refuse(ACT_SECURE,HOURS_FIT_ARG(RELAY,HZ_DARK),NEED_TITLES);
    puts("Works: signed all 36 site/hazard pairs; price, forecast, refusal, exclusivity and sockets agree.");
}

static void draws(uint8_t site,uint8_t *observed)
{
    uint16_t draw_seed[HOURS_CHANCES]={0};
    unsigned found=0;
    for (uint16_t n=1;found<HOURS_CHANCES;++n) {
        assert(n);
        R.rng=n;
        uint8_t ticket=campaign_random(HOURS_CHANCES);
        if (!draw_seed[ticket]) { draw_seed[ticket]=n; ++found; }
    }
    memset(observed,0,HZ_COUNT+1u);
    for (uint8_t ticket=0;ticket<HOURS_CHANCES;++ticket) {
        hours_clear_risk(site);
        R.rng=draw_seed[ticket];
        uint8_t incident=hours_incident(site,0);
        uint8_t hazard=hours_hazard(site,0);
        if (incident==HOURS_QUIET) {
            assert(hazard==NONE);
            ++observed[HZ_COUNT];
        } else {
            assert(hazard<HZ_COUNT);
            ++observed[hazard];
        }
    }
    for (uint8_t h=0;h<HZ_COUNT;++h) assert(observed[h]==hours_risk(site,h));
}

static void protection(void)
{
    start();
    const uint8_t titles[]={DEEP_PIT,DEPOT_YARD,DISTRICT};
    const uint8_t dangers[]={HZ_DARK,HZ_CRIME,HZ_POLITICS};
    const char *const names[]={"Deep pit","Depot","Glassworks"};
    for (uint8_t n=0;n<sizeof titles;++n) {
        uint8_t site=titles[n], h=dangers[n];
        uint8_t bare[HZ_COUNT+1u], built[HZ_COUNT+1u], opposing[HZ_COUNT+1u];
        Realm before=R;
        draws(site,bare);
        R=before;
        assert(campaign_act(ACT_SECURE,HOURS_FIT_ARG(site,h))==OKAY);
        draws(site,built);
        R=before;
        assert(campaign_act(ACT_SECURE,HOURS_FIT_ARG(site,h^1u))==OKAY);
        draws(site,opposing);
        assert(built[h]<bare[h] && opposing[h^1u]<bare[h^1u]);
        assert(built[h]<opposing[h] && opposing[h^1u]<built[h^1u]);
        printf("%s paired draws: hazard %u bare/built/other %u/%u/%u; hazard %u %u/%u/%u.\n",
               names[n],h,bare[h],built[h],opposing[h],h^1u,bare[h^1u],built[h^1u],opposing[h^1u]);
        R=before;
    }
}

static void gear_invoices(void)
{
    start();
    Realm bare=R;
    for (uint8_t id=0;id<TITLES;++id) {
        page(id,1);
        assert(U.choices==7);
        for (uint8_t g=HG_CRANE;g<HG_COUNT;++g) {
            R=bare;
            uint8_t arg=HOURS_FIT_ARG(id,g);
            quote(ACT_BUREAU,arg);
            unsigned cost;
            assert(sscanf(U.line[7],"House pays $%u",&cost)==1);
            assert(cost==(g==HG_CRANE ? 16u : g==HG_LAMPS ? 10u : 12u));
            for (uint8_t h=0;h<HZ_COUNT;++h) {
                unsigned current, proposed;
                assert(sscanf(U.line[8u+h],"%*s %u > %u",&current,&proposed)==2);
                assert(current==hours_risk_with(id,h,0,HG_PLAIN));
                assert(proposed==hours_risk_with(id,h,0,g));
            }
            R.cash=cost-1u;
            refuse(ACT_BUREAU,arg,SHORT_CASH);
            R.cash=cost+3u;
            assert(campaign_act(ACT_BUREAU,arg)==OKAY && R.act_cost==cost);
            assert(HRS.gear[id]==g && R.cash==3u && HRS.quarter==1);
            assert(!HRS.security[id] && R.press==0xff);
            refuse(ACT_BUREAU,arg,ALREADY);
            arg=HOURS_FIT_ARG(id,HG_PLAIN);
            assert(campaign_act(ACT_BUREAU,arg)==OKAY && R.act_cost==3);
            assert(!HRS.gear[id] && !R.cash && HRS.quarter==2);
        }
        R=bare;
    }
    uint8_t id=DEEP_PIT, bare_draw[HZ_COUNT+1u], protected_draw[HZ_COUNT+1u];
    draws(id,bare_draw);
    assert(campaign_act(ACT_BUREAU,HOURS_FIT_ARG(id,HG_LAMPS))==OKAY);
    draws(id,protected_draw);
    assert(protected_draw[HZ_DARK]<bare_draw[HZ_DARK] && protected_draw[HZ_WILDS]>bare_draw[HZ_WILDS]);
    printf("Gear: 27 fitted orders and removals. Deep-pit lamps changed Darkness %u to %u and Wilds %u to %u.\n",
           bare_draw[HZ_DARK],protected_draw[HZ_DARK],bare_draw[HZ_WILDS],protected_draw[HZ_WILDS]);
}

static void working_gear(void)
{
    start();
    uint8_t candidate=0;
    while (candidate<HOURS_CANDIDATES && hours_candidate_vocation(candidate)!=HV_RAIL) ++candidate;
    assert(candidate<HOURS_CANDIDATES && campaign_act(ACT_RECRUIT,candidate)==OKAY);
    uint8_t seat=hours_candidate_seat(candidate);
    assert(seat<STAFF);
    HRS.leader[seat].rank=2;
    HRS.leader[seat].xp=48;
    HRS.science[HX_LOGISTICS]=2;
    assert(campaign_act(ACT_BUREAU,HOURS_FIT_ARG(RELAY,HG_CRANE))==OKAY);
    assert(!hours_gear_rent(RELAY));
    R.site[RELAY].officer=seat+1u;
    assert(!hours_gear_rent(RELAY));
    HoursPortQuote full, reduced, express;
    hours_region_quote(0,1,&full);
    assert(full.fee==7 && full.crane==0);
    assert(campaign_act(ACT_POLICY,HOURS_KIT_ARG(seat,HS_CARGO_TALLY))==OKAY);
    assert(hours_gear_rent(RELAY)==2);
    hours_region_quote(0,1,&reduced);
    hours_region_quote(0,0,&express);
    assert(reduced.fee==3 && reduced.crane==4 && express.fee==3 && !express.crane);
    Realm with_crane=R;

    campaign_industry();
    uint8_t staffed=R.site[RELAY].gross;
    R=with_crane;
    HRS.kit[seat]=0;
    campaign_industry();
    uint8_t plain=R.site[RELAY].gross;
    assert(plain==2 && staffed==4);
    R=with_crane;
    R.site[RELAY].fault=STRIKE;
    assert(!hours_gear_rent(RELAY));
    R=with_crane;
    R.officer[seat].dead=UNREPORTED;
    assert(!hours_gear_rent(RELAY));
    printf("Loading crane: paired Relay gross $%u vs $%u; Port transfer fee $%u vs $%u.\n",
           plain,staffed,full.fee,reduced.fee);
}

static void journal(void)
{
    start();
    assert(campaign_act(ACT_SECURE,HOURS_FIT_ARG(HOME_PIT,HZ_DARK))==OKAY);
    assert(campaign_act(ACT_SECURE,HOURS_FIT_ARG(HOME_PIT,HZ_CRIME))==OKAY);
    assert(campaign_act(ACT_BUREAU,HOURS_FIT_ARG(DISTRICT,HG_LOCKS))==OKAY);
    assert(campaign_save()==OKAY && !campaign_volatile());
    Realm saved=R;
    memset(HRS.security,0,sizeof HRS.security);
    memset(HRS.gear,0,sizeof HRS.gear);
    R.press=0;
    assert(campaign_restore()==OKAY);
    assert(!memcmp(HRS.security,saved.hours.security,sizeof HRS.security));
    assert(!memcmp(HRS.gear,saved.hours.gear,sizeof HRS.gear));
    assert(R.press==saved.press && R.press==0xff && R.cash==saved.cash);
    assert(HRS.quarter==3 && HRS.quarter==saved.hours.quarter);
    HRS.security[HOME_PIT]|=1u<<HZ_WILDS;
    assert(!hours_sane() && campaign_save()==CANNOT_SAVE);
    assert(campaign_restore()==OKAY);
    HRS.gear[RELAY]=HG_COUNT;
    assert(!hours_sane() && campaign_save()==CANNOT_SAVE);
    assert(campaign_restore()==OKAY);
    puts("v7 battery restore retained both works, exchanged gear, all eight press bits, purse and time.");
}

int main(void)
{
    (void)print;
    work_invoices();
    protection();
    gear_invoices();
    working_gear();
    journal();
    printf("%u production cards sampled. Widest prose %u px and option %u px.\n",
           cards,widest,widest_choice);
    return 0;
}
