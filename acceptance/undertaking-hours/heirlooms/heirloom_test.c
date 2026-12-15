#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "album.h"
#include "hours/cases.h"
#include "hours/relics.h"
#include "hours/regional.h"
#include "hours/standing.h"
#include "streets.h"
#include "rail.h"
#include "face.h"
#define HOUSE_LETTERPRESS_MARKS
#include "hours/marks.h"

Realm realm;
Album album;
static unsigned cards,rows,wide;
static uint8_t widest;

/* Route travel, disbursement and crisis ticks are fixed fixtures.
 * The authored dossiers, reconciliations, relics and views are game code. */
uint8_t campaign_slot(void) { return 0; }
uint8_t rail_count(void) { return 1; }
uint8_t street_privilege(uint8_t id) { (void)id; return 0; }
const char *hours_person(uint8_t id) { (void)id; return "Inez Shaw"; }
uint8_t hours_level(uint8_t tech) { return HRS.science[tech]; }
uint8_t campaign_next(void) { ++R.turn; return OKAY; }

static void card(uint8_t page,uint8_t ref)
{
    memset(&U,0,sizeof U);
    U.page=page;
    U.ref=ref;
}

static void measure(void)
{
    ++cards;
    assert(!U.invalid && U.choices<=12u);
    for (uint8_t i=0;i<U.choices;++i) {
        assert(U.row[i]<17u && U.row[i]>=U.start);
        assert(!i || U.row[i]>U.row[i-1u]);
    }
    for (uint8_t y=U.start;y<18u;++y) {
        if (!U.line[y][0]) continue;
        ++rows;
        unsigned width=0;
        for (const uint8_t *p=(const uint8_t *)U.line[y];*p;++p) {
            if (*p=='[' && p[1]=='i' && p[2]==']') {
                width+=mark_advance[INFO_MARK-WARE_MARK];
                p+=2;
            } else if (*p>=WARE_MARK && *p<=CLOSE_MARK) {
                width+=mark_advance[*p-WARE_MARK];
            } else {
                assert(*p>=32u && *p<32u+sizeof advance);
                width+=advance[*p-32u];
            }
        }
        --width;
        if (width>widest) widest=width;
        unsigned limit=U.style[y]==4u ? 138u : 150u;
        if (width>limit) {
            fprintf(stderr,"page %u.%u tab %u row %u width %u/%u [%s]\n",
                    U.page,U.ref,U.tab,y,width,limit,U.line[y]);
            ++wide;
        }
    }
}

static void restore_copy(void)
{
    /* Serialize the Realm payload as bytes. This is a host snapshot,
     * while the installed cartridge journal is tested separately. */
    uint8_t bytes[sizeof R];
    memcpy(bytes,&R,sizeof bytes);
    memset(&R,0,sizeof R);
    memcpy(&R,bytes,sizeof bytes);
    assert(hours_relic_sane());
}

static void reset(void)
{
    memset(&R,0,sizeof R);
    R.ready=1;
    R.victory=1;
    R.crisis=1;
    R.clock=26;
    R.chartered=TITLES;
    R.where=CITY;
    R.trial_chapel=TRIAL_CHAPEL_MAX;
    for (uint8_t i=0;i<TITLES;++i) R.site[i].owned=1;
    for (uint8_t i=0;i<WARDS;++i) R.site[DISTRICT+i].known.sway=R.votes[i]=3;
    memset(HRS.science,5,sizeof HRS.science);
    memset(HRS.standing,50,sizeof HRS.standing);
}

static void settlement(uint8_t id,uint8_t step)
{
    HoursCaseRule rule;
    hours_case_rule(id,step,&rule);
    R.where=rule.at;
    R.cash=100;
    memset(R.inventory,10,sizeof R.inventory);
    if (rule.faction!=NONE && HRS.standing[rule.faction]<rule.standing)
        HRS.standing[rule.faction]=rule.standing;
    uint8_t cost=hours_case_price(&rule);
    uint8_t arg=HOURS_CASE_ARG(id,step);
    Realm before=R;
    assert(hours_case_check(arg)==OKAY && !memcmp(&R,&before,sizeof R));
    assert(hours_case_order(arg)==OKAY && HRS.cases[id]==step+1u);
    assert(R.cash==100-cost);
    if (rule.amount) assert(R.inventory[rule.good]==10-rule.amount);
    for (uint8_t i=0;i<2u;++i) {
        if (!rule.change[i]) continue;
        uint8_t faction=rule.patron[i];
        int after=before.hours.standing[faction]+rule.change[i];
        assert(HRS.standing[faction]==(after<0 ? 0 : after>100 ? 100 : after));
    }
    assert(hours_relic(id)==(step>=CASE_FIRST_VERDICT));
    restore_copy();
    before=R;
    assert(hours_case_order(arg)==ALREADY && !memcmp(&R,&before,sizeof R));
    if (step>=CASE_FIRST_VERDICT) assert(!hours_award(id,(step-CASE_FIRST_VERDICT)^1u));
}

static void benefit(uint8_t id,uint8_t verdict)
{
    HoursRelicTerms q;
    hours_relic_quote(id,&q);
    if (q.kind==HR_BOND) {
        assert(hours_relic_surety(0)==0 && hours_relic_surety(18)==(verdict ? 10u : 6u));
        hours_relic_elect(0);
        assert(!hours_relic_used(id));
        hours_relic_elect(18);
        assert(hours_relic_surety(18)==18);
    } else if (q.kind==HR_RITE) {
        assert(hours_relic_voice(q.target)==id);
        assert(hours_relic_resolve(q.target)==(verdict ? 2u : 3u));
        assert(hours_relic_rite(q.target)==(verdict ? 2u : 3u));
        assert(!hours_relic_rite(q.target));
        R.route=q.target;
        card(PG_CLASH,0);
        assert(hours_relic_parley(12));
        measure();
        R.route=0;
    } else {
        R.where=q.at==HR_ANY_PIT ? (id==HR_BRASS_WEIGHT ? RED_PIT : HOME_PIT) : q.at;
        R.leverage=2;
        R.hearing=2;
        R.creditor=1;
        R.debt=23;
        R.fine=12;
        R.loan_terms|=0x20u;
        Realm before=R;
        hours_relic_quote(id,&q);
        assert(q.result==OKAY && !memcmp(&R,&before,sizeof R));
        card(PG_RELIC,id);
        hours_page_relic();
        measure();
        card(PG_HOURS_REVIEW,id);
        hours_relic_review(ACT_RELIC,id);
        measure();
        assert(!memcmp(&R,&before,sizeof R));
        assert(hours_relic_order(id)==OKAY && !R.act_cost);
        switch (q.kind) {
        case HR_CASH: assert(R.cash==before.cash+18u); break;
        case HR_CLOCK: assert(R.clock==before.clock+6u); break;
        case HR_STOCK: assert(R.inventory[q.target]==before.inventory[q.target]+q.value); break;
        case HR_WORK: assert(HRS.security[q.target] && !before.hours.security[q.target]); break;
        case HR_LEVERAGE: assert(R.leverage==5u); break;
        case HR_HEARING: assert(!R.hearing); break;
        case HR_STANDING: assert(hours_standing(q.target)==before.hours.standing[q.target]+q.value); break;
        case HR_SUPPORT: assert(R.votes[q.target]==before.votes[q.target]+q.value); break;
        case HR_WAYBILL: assert(!(R.loan_terms&0x20u) && hours_freight_demand(TONIC)==4u); break;
        case HR_DEBT: assert(R.debt==3u); break;
        case HR_FINE: assert(!R.fine); break;
        default: assert(0);
        }
        card(PG_HOURS_RECEIPT,id);
        hours_relic_receipt(id);
        measure();
    }
    assert(hours_relic(id) && hours_relic_used(id));
    restore_copy();
    Realm spent=R;
    assert(hours_relic_order(id)==ALREADY && !hours_award(id,verdict));
    assert(!memcmp(&R,&spent,sizeof R));
    card(PG_RELIC,id);
    hours_page_relic();
    measure();
}

static void rejects(void)
{
    reset();
    for (uint16_t id=0;id<=255u;++id) {
        assert(!hours_award(id,0));
        assert(hours_relic_order(id)==(id<HOURS_CASES ? NEED_BOOKS : BAD_SITE));
        assert(!hours_relic(id) && !hours_relic_used(id));
    }
    HRS.case_flags[0]=1u;
    assert(!hours_relic_sane());
    HRS.case_flags[0]=0;
    HRS.cases[HR_FERRY_SIXPENCE]=CASE_CLOSED;
    assert(!hours_relic_sane() && hours_award(HR_FERRY_SIXPENCE,0));
    R.where=RELAY;
    R.cash=65530u;
    Realm before=R;
    assert(hours_relic_order(HR_FERRY_SIXPENCE)==FULL);
    assert(!memcmp(&R,&before,sizeof R));
    R.where=CITY;
    assert(hours_relic_order(HR_FERRY_SIXPENCE)==BAD_SITE);
    assert(!hours_relic_used(HR_FERRY_SIXPENCE));
}

static void award_fixture(uint8_t id,uint8_t choice)
{
    HRS.cases[id]=CASE_CLOSED+choice;
    assert(hours_award(id,choice));
}

static void council_and_summit(uint8_t choice)
{
    static const uint8_t heirloom[]={HR_NAME_CLAPPER,HR_PASSING_RING,HR_PEARL_LOCKET};
    uint8_t story=choice<2u;
    for (uint8_t route=SEALED;route<=ASCENDED;++route) {
        reset();
        R.victory=0;
        HRS.science[HX_BANKING]=0;
        R.site[RED_PIT].known.fault=R.site[DEEP_PIT].known.fault=BELT;
        assert(campaign_surety()==18u);
        if (story) {
            award_fixture(HR_DEAD_STAMP,choice);
            award_fixture(heirloom[route-SEALED],choice);
        }
        assert(campaign_surety()==(story ? (choice ? 10u : 6u) : 18u));
        assert(campaign_ritual(ACT_STAND,0)==NEED_SEAL && !R.victory);
        memset(R.inventory,5,sizeof R.inventory);
        assert(campaign_ritual(ACT_STAND,0)==SHORT_CASH && !R.victory);
        assert(!hours_relic_used(HR_DEAD_STAMP));
        R.cash=20u;
        uint8_t bond=campaign_surety();
        assert(campaign_ritual(ACT_STAND,0)==OKAY && R.victory);
        assert(R.act_cost==bond && R.cash==20u-bond);
        assert(hours_relic_used(HR_DEAD_STAMP)==story);
        assert(campaign_ritual(ACT_STAND,0)==BAD_SITE);
        R.where=CHAPEL;
        R.trial_rules=T_CHAPEL;
        R.clock=28u;
        card(PG_CHAPEL,0);
        page_conclusion();
        assert(strstr(U.line[14],"10 shifts"));
        measure();
        assert(campaign_ritual(ACT_WARD,0)==OKAY && R.clock==38u);
        R.where=PEAK;
        if (route==USURPED) {
            assert(campaign_ritual(ACT_RITE,route)==NEED_PACT);
            assert(!hours_relic_used(HR_PASSING_RING));
            R.pact=1;
            R.patron=SALT;
        }
        card(PG_MOUNT,0);
        page_conclusion();
        assert((strstr(U.line[11u+route],"resolve")!=NULL)==story);
        measure();
        card(PG_PATHS,0);
        page_conclusion();
        measure();
        assert(campaign_ritual(ACT_RITE,route)==OKAY);
        assert(R.strength==13u+(story ? 3u-choice : 0u));
        assert(hours_relic_used(heirloom[route-SEALED])==story);
        uint8_t after_entry=R.strength;
        assert(campaign_ritual(ACT_FLEE,0)==OKAY);
        restore_copy();
        assert(campaign_ritual(ACT_RITE,route)==OKAY && R.strength==13u);
        assert(!story || R.strength<after_entry);
        for (uint8_t i=0;i<3u;++i) {
            card(PG_CLASH,0);
            page_conclusion();
            measure();
            assert(campaign_ritual(ACT_ADVANCE,0)==OKAY);
        }
        assert(R.ending==route);
        card(PG_END,0);
        page_conclusion();
        measure();
    }
}

int main(void)
{
    rejects();
    for (uint8_t choice=0;choice<3u;++choice) council_and_summit(choice);
    for (uint8_t verdict=0;verdict<2u;++verdict) {
        reset();
        for (uint8_t id=0;id<HOURS_CASES;++id) {
            card(PG_MANUAL,HI_RELIC_BASE+id);
            hours_relic_article(id);
            assert(strstr(U.line[4],"unknown"));
            measure();
            for (uint8_t step=0;step<CASE_STAGES;++step) settlement(id,step);
            card(PG_MANUAL,HI_RELIC_BASE+id);
            hours_relic_article(id);
            assert(!strcmp(U.line[3],"Verdict due"));
            measure();
            settlement(id,CASE_FIRST_VERDICT+verdict);
        }
        for (uint8_t tab=0;tab<CASE_CYCLES;++tab) {
            card(PG_TREASURY,0);
            U.tab=tab;
            hours_page_treasury();
            assert(U.choices==CASE_PER_CYCLE+1u);
            for (uint8_t i=0;i<CASE_PER_CYCLE;++i)
                assert(U.opcode[i]==PG_RELIC && U.param[i]==tab*CASE_PER_CYCLE+i);
            measure();
        }
        for (uint8_t id=0;id<HOURS_CASES;++id) benefit(id,verdict);
        R.route=SEALED;
        R.ending=SEALED;
        card(PG_SCORE,0);
        page_conclusion();
        measure();
        assert(U.opcode[1]==PG_SHEET && U.param[1]==SHEET_OWNER);
        card(PG_SCORE,1);
        page_conclusion();
        assert(!strcmp(U.line[13],"Name Clapper"));
        measure();
    }
    assert(!wide);
    printf("Passed 48 authored verdicts, 144 stages, 48 privileges, nine election and summit paths, and %u menu cards (%u rows, %u px widest).\n",
           cards,rows,widest);
}
