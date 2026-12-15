/* Model plays of the production campaign from a fresh repaired deed. */
#include "album.h"
#include "cases.h"
#include "market.h"
#include "research.h"
#include "rail.h"
#include "relics.h"
#include "standing.h"
#include "ui.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

Album album;

static unsigned reached[HOURS_CASES][CASE_STEPS];
static uint8_t aid_seen[HOURS_CASES][CASE_STEPS];
static unsigned refusals, rank_terms, verdict_terms, pure_settlements;
static unsigned journeys, work_shifts, orders, case_fees, market_units;

static void play(uint8_t action,uint8_t arg)
{
    uint8_t result=campaign_act(action,arg);
    if (result!=OKAY)
        fprintf(stderr,"Deed %04x, shift %u.%u, station %u, $%u: action %u/%u refused (%u)\n",
                R.seed,R.turn,HRS.quarter,R.where,R.cash,action,arg,result);
    assert(result==OKAY);
    assert(!R.crisis && !R.ending && hours_sane());
    ++orders;
}

static void open_deed(uint16_t seed)
{
    sim_init(seed);
    house_reset();
    assert(house.page==H_DEED && !R.ready);
    house_act(UI_A);
    for (unsigned tick=0;tick<H_FIRST_BREAK+16u && house.page==H_TOWN;++tick) house_tick();
    assert(house.page==H_DISPATCH && !mine_sim.lift.hp);
    house_act(UI_A);
    house_act(UI_UP);
    house_act(UI_A);
    house_act(UI_A);
    assert(house.page==H_OFFER && house.offer==REPAIR_NOTE);
    house_act(UI_A);
    house_act(UI_A);
    assert(house.page==H_FIELD && house.loan==REPAIR_NOTE);
    assert(sim_repair(SHAFT_X,WORLD_SURFACE_Y)==P_OK);
    house_enter();
    assert(house.page==H_CAMPAIGN && R.ready && !R.looking && !R.travelling);
    assert(campaign_count(N_PITS)==1 && !campaign_count(N_VOTES));
    assert(R.turn==0 && HRS.quarter==0 && R.where==HOME_PIT && rail_count()==0);
    assert(hours_sane() && hours_relic_sane());
    for (uint8_t i=0;i<HOURS_CASES;++i) assert(!HRS.cases[i] && !hours_relic(i));
}

static void travel(uint8_t at)
{
    if (R.where==at) return;
    uint16_t turn=R.turn;
    uint8_t start=R.home, dest=R.posts[at], quarter=HRS.quarter;
    assert(start!=dest && campaign_at(dest)==at);
    uint8_t time=campaign_turns(start,dest);
    assert(time>0 && time!=NONE);
    play(ACT_TRAVEL,dest);
    assert(R.where==at && R.home==dest && !R.travelling);
    assert(R.turn==turn+time && HRS.quarter==quarter);
    ++journeys;
}

static void fund(uint16_t amount)
{
    for (unsigned i=0;R.cash<amount && i<64;++i) {
        play(ACT_WORK,0);
        ++work_shifts;
    }
    assert(R.cash>=amount);
}

static void study(uint8_t tech,uint8_t rank)
{
    /* A patent's own purchase rules specify its preparation. */
    while (hours_level(tech)<rank) {
        uint8_t need=hours_research_prereq(tech);
        if (need!=NONE) study(need,hours_research_minimum(tech));
        fund(hours_research_cost(tech));
        play(ACT_RESEARCH,tech);
    }
}

static void supply(uint8_t good,uint8_t amount)
{
    if (R.inventory[good]>=amount) return;
    travel(CITY);
    if (good==SEAL && !R.research) study(HX_METALLURGY,1);
    for (unsigned i=0;R.inventory[good]<amount && i<32u;++i) {
        HoursLot quote;
        uint8_t result=hours_lot_quote(ACT_BUY_GOOD,good,1,&quote);
        if (result==NO_STOCK) {
            play(ACT_WAIT,1);
        } else if (result==SHORT_CASH) {
            fund((uint16_t)R.cash+1u);
        } else {
            assert(result==OKAY && quote.filled==1);
            play(ACT_BUY_GOOD,good);
            assert(R.act_cost==quote.total && R.act_good==good);
            ++market_units;
        }
    }
    assert(R.inventory[good]>=amount);
}

static void reject_action(uint8_t code,uint8_t arg,uint8_t reason)
{
    Realm before=R;
    if (code==ACT_CASE) {
        uint8_t check=hours_case_check(arg);
        if (check!=reason) fprintf(stderr,"Unexpected refusal for %u.%u. Expected %u, got %u\n",
                                  arg&31u,arg>>5,reason,check);
        assert(check==reason);
    }
    assert(!memcmp(&before,&R,sizeof R));
    assert(campaign_act(code,arg)==reason && !memcmp(&before,&R,sizeof R));
    ++refusals;
}

static void get_vote(void)
{
    assert(R.where==CITY && campaign_count(N_VOTES)==0);
    uint8_t ward=HF_SEAL, site=DISTRICT+ward;
    if (!R.site[site].owned) {
        fund(campaign_price(site));
        play(ACT_BUY,site);
    }
    while (R.site[site].rank<3) {
        fund(campaign_cost(site));
        play(ACT_UPGRADE,site);
    }
    for (uint8_t tries=0;tries<12u && !campaign_count(N_VOTES);++tries) {
        if (R.site[site].fault) {
            fund(campaign_bill(site));
            play(ACT_REPAIR,site);
        } else {
            fund(campaign_canvass_price(ward));
            play(ACT_CANVASS,ward);
        }
    }
    assert(campaign_count(N_VOTES)==1);
}

static void recover_standing(uint8_t faction,uint8_t target)
{
    for (uint8_t tries=0;tries<20u && hours_standing(faction)<target;++tries) {
        HoursFavour terms;
        hours_favour_quote(faction,&terms);
        if (terms.wait) {
            play(ACT_WAIT,1);
            continue;
        }
        fund(terms.cash);
        if (terms.good!=NONE) supply(terms.good,1);
        travel(faction==HF_CHAPEL ? CHAPEL : CITY);
        play(ACT_FAVOUR,faction);
    }
    assert(hours_standing(faction)>=target);
}

static void antagonise_seal_court(void)
{
    assert(R.where==CITY);
    for (uint8_t tries=0;tries<50u && hours_standing(HF_SEAL)>=42u;++tries) {
        HoursFavour terms;
        hours_favour_quote(HF_PHYSIC,&terms);
        if (terms.wait) {
            play(ACT_WAIT,1);
            continue;
        }
        if (terms.good!=NONE) supply(terms.good,1);
        play(ACT_FAVOUR,HF_PHYSIC);
    }
    assert(hours_standing(HF_SEAL)<42u);
}

static void witnesses(uint8_t arg,const HoursCaseRule *rule)
{
    switch (rule->world) {
    case CASE_FREE: return;
    case CASE_OWNED:
        if (R.site[rule->evidence].owned) return;
        reject_action(ACT_CASE,arg,NOT_READY);
        assert(R.where==rule->evidence);
        fund(campaign_price(rule->evidence));
        play(ACT_BUY,rule->evidence);
        return;
    case CASE_TECH:
        if (hours_level(rule->evidence)) return;
        reject_action(ACT_CASE,arg,NOT_READY);
        study(rule->evidence,1);
        return;
    case CASE_VOTES:
        if (campaign_count(N_VOTES)>=rule->evidence) return;
        reject_action(ACT_CASE,arg,NOT_READY);
        assert(rule->evidence==1);
        get_vote();
        return;
    case CASE_ROUTE: {
        if (rail_count() || R.freight[0] || R.freight[1]) return;
        reject_action(ACT_CASE,arg,NOT_READY);
        uint8_t pair=rail_pair(CITY,DEPOT_YARD);
        RailQuote quote;
        assert(rail_quote(pair,&quote) && quote.new_train);
        fund(quote.price);
        play(ACT_CONNECT,pair);
        assert(rail_linked(CITY,DEPOT_YARD) && rail_service(CITY,DEPOT_YARD));
        return;
    }
    case CASE_PITS:
        if (campaign_count(N_PITS)>=rule->evidence) return;
        reject_action(ACT_CASE,arg,NOT_READY);
        assert(campaign_count(N_PITS)==1 && rule->evidence==2 && !R.site[RED_PIT].owned);
        travel(RED_PIT);
        fund(campaign_price(RED_PIT));
        play(ACT_BUY,RED_PIT);
        travel(rule->at);
        return;
    default: assert(!"Uncovered world requirement");
    }
}

static void check_standing(const Realm *before,const HoursCaseRule *rule)
{
    uint8_t expected[HOURS_FACTIONS];
    memcpy(expected,before->hours.standing,sizeof expected);
    for (uint8_t i=0;i<2u;++i) if (rule->change[i]) {
        int16_t after=expected[rule->patron[i]]+rule->change[i];
        expected[rule->patron[i]]=after>100 ? 100 : after<0 ? 0 : (uint8_t)after;
    }
    assert(!memcmp(expected,HRS.standing,sizeof expected));
}

static void step(uint8_t id,uint8_t index)
{
    HoursCaseRule rule;
    uint8_t arg=HOURS_CASE_ARG(id,index);
    int verdict=index>=CASE_FIRST_VERDICT;
    hours_case_rule(id,index,&rule);
    if (rule.amount) supply(rule.good,rule.amount);
    travel(rule.at);
    witnesses(arg,&rule);
    if (rule.faction!=NONE && hours_standing(rule.faction)<rule.standing) {
        reject_action(ACT_CASE,arg,INSUFFICIENT);
        recover_standing(rule.faction,rule.standing);
        travel(rule.at);
    }

    uint8_t aid=rule.aid!=NONE && HRS.cases[rule.aid]==rule.verdict ? rule.discount : 0;
    uint8_t archive=rule.archives ? hours_level(HX_ARCHIVES) : 0;
    uint8_t price=rule.cash>aid+archive ? rule.cash-aid-archive : 1;
    assert(hours_case_price(&rule)==price);
    fund(price);
    Realm before=R;
    assert(!hours_relic(id) && !hours_relic_used(id));
    assert(hours_case_check(arg)==OKAY && !memcmp(&before,&R,sizeof R));
    play(ACT_CASE,arg);
    assert(HRS.cases[id]==index+1 && !!hours_relic(id)==verdict && !hours_relic_used(id));
    assert(R.act_cost==price && R.act_good==rule.good && R.act_value==rule.amount);
    assert(R.where==rule.at && R.expenses>=before.expenses+price);
    assert(HRS.quarter==(before.hours.quarter+1u)%4u);
    if (HRS.quarter) {
        assert(R.turn==before.turn && R.cash==before.cash-price && R.expenses==before.expenses+price);
        for (uint8_t ware=0;ware<GOODS;++ware)
            assert(R.inventory[ware]==before.inventory[ware]-(rule.good==ware ? rule.amount : 0));
        check_standing(&before,&rule);
        ++pure_settlements;
    } else assert(R.turn==before.turn+1u);
    for (uint8_t other=0;other<HOURS_CASES;++other)
        if (other!=id) assert(HRS.cases[other]==before.hours.cases[other]);
    reject_action(ACT_CASE,arg,ALREADY);
    if (verdict) {
        reject_action(ACT_CASE,HOURS_CASE_ARG(id,index==CASE_FIRST_VERDICT ?
                      CASE_FIRST_VERDICT+1u : CASE_FIRST_VERDICT),ALREADY);
        Realm closed=R;
        assert(!hours_award(id,index-CASE_FIRST_VERDICT) && !memcmp(&closed,&R,sizeof R));
    }
    ++reached[id][index];
    if (rule.aid!=NONE) aid_seen[id][index]|=aid ? 2u : 1u;
    case_fees+=price;
    rank_terms+=archive>0;
    verdict_terms+=aid>0;
    static const char *const wares[]={"Cinder","Salt","Ichor","Glass","Tonic","Coil","Seal"};
    printf("%02u.%c  shift %3u.%u  station %u  $%2u",
        id,verdict ? (index==CASE_FIRST_VERDICT ? 'A' : 'B') : '1'+index,
        R.turn,HRS.quarter,R.where,price);
    if (rule.amount) printf(" + %u %s",rule.amount,wares[rule.good]);
    if (archive) printf("  archives -$%u",archive);
    if (aid) printf("  testimony -$%u",aid);
    if (verdict) {
        char name[CASE_TEXT_BYTES];
        hours_case_relic_name(id,name);
        printf("  earned %s",name);
    }
    putchar('\n');
}

static void dossier(uint8_t id,uint8_t choice)
{
    for (uint8_t i=0;i<CASE_STAGES;++i) step(id,i);
    step(id,CASE_FIRST_VERDICT+choice);
}

static void begin(uint16_t seed,const char *label)
{
    open_deed(seed);
    journeys=work_shifts=orders=case_fees=market_units=0;
    printf("\n%s, deed %04x\n",label,seed);
}

static void finish(unsigned awarded)
{
    unsigned count=0;
    for (uint8_t id=0;id<HOURS_CASES;++id) count+=hours_relic(id);
    assert(count==awarded && hours_relic_sane() && !R.crisis && !R.victory);
    printf("Closed %u cases at shift %u.%u. %u orders, %u journeys, %u work shifts, "
           "%u market units, $%u in case fees.\n",
           awarded,R.turn,HRS.quarter,orders,journeys,work_shifts,market_units,case_fees);
}

static void all_first(void)
{
    begin(0x51a7,"All first verdicts");
    study(HX_ARCHIVES,2);
    for (uint8_t id=0;id<HOURS_CASES;++id) dossier(id,0);
    finish(HOURS_CASES);
}

static void all_second(void)
{
    begin(0x51a7,"All second verdicts, staggered Bell files");
    travel(DEPOT_YARD);
    reject_action(ACT_CASE,HOURS_CASE_ARG(1,0),NEED_BOOKS);
    step(0,0);
    step(0,1);
    step(1,0); /* Two earlier stages suffice. */
    step(0,2);
    step(0,4);
    step(1,1);
    step(1,2);
    step(2,0); /* Three earlier stages suffice. */
    step(2,1);
    step(3,0); /* This file also opens on two. */
    step(1,4);
    step(2,2);
    step(2,4);
    step(3,1);
    step(3,2);
    step(3,4);
    step(4,0);
    step(4,1);
    step(4,2);
    step(5,0); /* The court does not have to rule while the file is pending. */
    step(4,4);
    step(5,1);
    step(5,2);
    step(5,4);
    for (uint8_t id=6;id<HOURS_CASES;++id) dossier(id,1);
    finish(HOURS_CASES);
}

static void private_petitions(void)
{
    begin(0x51a6,"Private petitions with an otherwise empty Casebook");
    for (uint8_t id=18;id<22;++id) dossier(id,1);
    for (uint8_t id=22;id<24;++id) {
        for (uint8_t j=0;j<CASE_STAGES;++j) step(id,j);
        travel(CITY);
        reject_action(ACT_CASE,HOURS_CASE_ARG(id,CASE_FIRST_VERDICT),NEED_BOOKS);
        step(id,CASE_FIRST_VERDICT+1u);
    }
    for (uint8_t id=0;id<18;++id) assert(!HRS.cases[id] && !hours_relic(id));
    finish(6);
}

static void counteroffers(void)
{
    begin(0x51a7,"Mixed verdicts at full filing fees");
    for (uint8_t id=0;id<HOURS_CASES;++id) {
        uint8_t choice=id==2 || id==11 || id==14;
        if (id!=21) {
            dossier(id,choice);
            continue;
        }
        for (uint8_t j=0;j<CASE_STAGES;++j) step(id,j);
        antagonise_seal_court();
        printf("Seal Court standing %u before the public suit.\n",hours_standing(HF_SEAL));
        step(id,CASE_FIRST_VERDICT);
    }
    finish(HOURS_CASES);
}

static void stations(void)
{
    unsigned charts=0;
    static const uint8_t stops[]={CITY,DEPOT_YARD,RELAY,RED_PIT,CHAPEL,HOME_PIT};
    for (uint16_t seed=0;seed<CHARTS;++seed) {
        open_deed(seed);
        charts|=1u<<R.map;
        for (uint8_t i=0;i<sizeof stops;++i) travel(stops[i]);
    }
    assert(charts==(1u<<CHARTS)-1u);
    puts("Travelled to all six case stations on all sixteen chart layouts.");
}

int main(void)
{
    stations();
    all_first();
    all_second();
    private_petitions();
    counteroffers();
    unsigned aid_covered=0;
    for (uint8_t id=0;id<HOURS_CASES;++id) {
        for (uint8_t step=0;step<CASE_STEPS;++step) {
            HoursCaseRule rule;
            hours_case_rule(id,step,&rule);
            assert(reached[id][step]);
            if (rule.aid!=NONE) {
                assert(aid_seen[id][step]==3u);
                ++aid_covered;
            }
        }
    }
    assert(rank_terms && verdict_terms && pure_settlements);
    printf("\nPASS 120 unique legal commitments; %u refused without mutation; "
           "%u exact settlements without a closing shift; %u Archives terms; "
           "%u verdict terms, exercising all %u rates with and without aid.\n",
           refusals,pure_settlements,rank_terms,verdict_terms,aid_covered);
    return 0;
}
