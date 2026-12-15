#include <assert.h>
#include <stdio.h>
#include <string.h>

#define HOUSE_LETTERPRESS_MARKS
#include "type.h"
#include "face.h"
#include "hours/leaders.h"
#include "hours/loyalty.h"
#include "hours/research.h"

static struct { uint8_t line[320], invalid; } v;
#include "letterpress.h"

Album album;
static unsigned widest, widest_option, measured;

static void opening(void)
{
    memset(&house,0,sizeof house);
    sim_init(0x51a7u);
    campaign_start(mine_sim.seed);
    R.ready=1;
    R.where=CITY;
    R.home=R.focus=R.posts[CITY];
    R.cash=1500;
    house.condition=WORKING;
}

static void sign(uint8_t code,uint8_t arg)
{
    uint8_t result=campaign_act(code,arg);
    if (result!=OKAY) fprintf(stderr,"Action %u/%u refused with %u\n",code,arg,result);
    assert(result==OKAY);
}

static void reject(uint8_t code,uint8_t arg,uint8_t reason)
{
    Realm before=R;
    assert(campaign_act(code,arg)==reason);
    assert(!memcmp(&before,&R,sizeof R));
}

static void study(uint8_t tech,uint8_t rank)
{
    while (hours_level(tech)<rank) {
        uint8_t gate=hours_research_prereq(tech);
        if (gate!=NONE) study(gate,hours_research_minimum(tech));
        /* Issue each purchase on a fresh quarter to hold the reports and
         * duty cycle steady across the different-length study paths. */
        HRS.quarter=0;
        sign(ACT_RESEARCH,tech);
    }
}

static unsigned entries(uint8_t kind,uint8_t ref,uint16_t turn)
{
    unsigned count=0;
    for (uint8_t n=0;n<LOG_SIZE;++n)
        count+=R.log[n].kind==kind && R.log[n].ref==ref && R.log[n].tick==turn;
    return count;
}

static void assess(void)
{
    assert(!U.invalid);
    ++measured;
    for (uint8_t y=0;y<18u;++y) {
        unsigned width=measure(U.line[y]);
        unsigned limit=U.style[y]==4u ? 138u : 150u;
        if (width>limit) fprintf(stderr,"Page %u/%u row %u width %u: %s\n",U.page,U.ref,y,width,U.line[y]);
        assert(width<=limit);
        memset(&v,0,sizeof v);
        print(0,U.line[y],3u);
        assert(!v.invalid);
        if (width>widest) widest=width;
        if (U.style[y]==4u && width>widest_option) widest_option=width;
    }
}

static void finance_cards(uint8_t ward,uint8_t expected,uint8_t premium)
{
    Realm before=R;
    char sum[12];
    snprintf(sum,sizeof sum,"$%u",expected);
    memset(&U,0,sizeof U);
    U.page=PG_NOTEBOOK;
    U.ref=ward;
    page_finance();
    assess();
    assert(strstr(U.line[8],sum));
    if (!R.maturity[ward]) {
        assert((strstr(U.line[12],"Banking adds")!=NULL)==!!premium);
        memset(&U,0,sizeof U);
        U.page=PG_CONFIRM;
        U.arg=ward;
        U.code=ACT_LEND;
        page_finance();
        assess();
        assert(strstr(U.line[7],sum));
        assert((strstr(U.line[11],"Banking adds")!=NULL)==!!premium);
    }
    assert(!memcmp(&before,&R,sizeof R));
}

static void collect(uint8_t ward,uint8_t expected)
{
    assert(R.claim[ward]==expected && R.maturity[ward]);
    uint16_t cash=R.cash, receipts=R.receipts;
    uint8_t leverage=R.leverage;
    uint8_t left=R.maturity[ward];
    for (uint8_t i=1;i<left;++i) {
        sign(ACT_WAIT,1);
        assert(R.claim[ward]==expected && R.maturity[ward]==left-i && R.receipts==receipts);
    }
    sign(ACT_WAIT,1);
    assert(!R.claim[ward] && !R.maturity[ward] && (R.loan_terms&(1u<<ward)));
    assert(R.cash==cash+expected && R.receipts==receipts+expected);
    assert(R.leverage==leverage+1u && entries(EV_REPAID,DISTRICT+ward,R.turn)==1u);
    sign(ACT_WAIT,1);
    assert(R.receipts==receipts+expected && !entries(EV_REPAID,DISTRICT+ward,R.turn));
}

static void lending(void)
{
    const uint8_t ward=0;
    for (uint8_t rank=0;rank<=HOURS_LEVELS;++rank) {
        opening();
        study(HX_BANKING,rank);
        uint8_t face=34u+R.dynasty[ward];
        uint8_t renewal=face+rank;
        Ledger *local=&R.site[DISTRICT+ward].known;
        Ledger *pit=&R.site[RED_PIT].known;
        local->units=2u;
        assert(campaign_lending_quote(ward)==face);
        finance_cards(ward,face,0);
        HRS.quarter=0;
        sign(ACT_LEND,ward);
        assert(R.act_cost==26u && R.maturity[ward]==4u);
        reject(ACT_LEND,ward,WAIT_DUE);
        collect(ward,face);

        local->units=0;
        R.site[DISTRICT+ward].units=4u;
        R.site[DISTRICT+1u].known.units=4u;
        assert(campaign_lending_quote(ward)==22u);
        finance_cards(ward,22u,0);
        HRS.quarter=0;
        sign(ACT_LEND,ward);
        assert(R.act_cost==26u);
        collect(ward,22u);
        local->units=2u;
        local->fault=RUIN;
        pit->units=3u;
        pit->fault=RAID;
        assert(campaign_lending_quote(ward)==22u);
        HRS.quarter=0;
        sign(ACT_LEND,ward);
        assert(R.act_cost==26u);
        collect(ward,22u);

        pit->fault=CLEAR;
        assert(campaign_lending_quote(ward)==renewal);
        finance_cards(ward,renewal,rank);
        pit->fault=BELT;
        local->fault=CLEAR;
        assert(campaign_lending_quote(ward)==renewal);
        HRS.quarter=0;
        sign(ACT_LEND,ward);
        assert(R.act_cost==26u && R.claim[ward]==renewal);
        local->fault=RUIN;
        if (rank<HOURS_LEVELS) study(HX_BANKING,rank+1u);
        assert(R.claim[ward]==renewal && R.maturity[ward]==4u);
        finance_cards(ward,renewal,0);
        reject(ACT_LEND,ward,WAIT_DUE);
        uint16_t purse=R.cash;
        collect(ward,renewal);

        local->fault=CLEAR;
        uint8_t next=renewal+(rank<HOURS_LEVELS);
        assert(campaign_lending_quote(ward)==next);
        R.cash=25u;
        reject(ACT_LEND,ward,SHORT_CASH);
        assert(purse>R.cash);
        printf("Banking %u | first $%u, idle or failed $22, backed $%u, signed payout $%u after terms changed\n",
               rank,face,renewal,renewal);
    }
}

static void interview_cards(uint8_t id,uint8_t xp,uint8_t loyalty,uint8_t signed_before)
{
    Realm before=R;
    memset(&U,0,sizeof U);
    U.page=PG_CANDIDATE;
    U.ref=id;
    hours_page_roster();
    assess();
    if (signed_before) assert(!U.line[12][0] && strstr(U.line[13],"signed"));
    else {
        unsigned displayed_xp, displayed_loyalty,duty;
        assert(sscanf(U.line[12],"[i] Starting XP %u Loyalty %u",&displayed_xp,&displayed_loyalty)==2);
        assert(displayed_xp==xp && displayed_loyalty==loyalty);
        assert(sscanf(U.line[9],"[i] Mine %u",&duty)==1);
        assert(duty==hours_candidate_grade(id)+(hours_candidate_vocation(id)==HV_MINE)+(loyalty>=75u));
        uint8_t linked=0;
        for (uint8_t n=0;n<U.choices;++n)
            linked|=U.opcode[n]==PG_MANUAL && U.param[n]==HI_TECH_BASE+HX_RECRUITING;
        assert(linked);

        memset(&U,0,sizeof U);
        U.page=PG_CONFIRM;
        hours_leader_review(ACT_RECRUIT,id);
        assess();
        assert(sscanf(U.line[10],"Starting XP %u Loyalty %u",&displayed_xp,&displayed_loyalty)==2);
        assert(displayed_xp==xp && displayed_loyalty==loyalty);
    }
    assert(!memcmp(&before,&R,sizeof R));
}

static void recruiting(void)
{
    for (uint8_t rank=0;rank<=HOURS_LEVELS;++rank) {
        opening();
        sign(ACT_RECRUIT,0);
        uint8_t incumbent=hours_candidate_seat(0);
        assert(incumbent<STAFF);
        /* Keep one officer at the Council and give both officers the
         * same lesson after sign-on. A regent supplies real service XP. */
        sign(ACT_ASSIGN,HOURS_ASSIGN(CITY_COUNCIL,incumbent+1u));
        HoursLeader old=HRS.leader[incumbent];
        uint8_t id=3u, base_fee=hours_candidate_fee(id);
        study(HX_RECRUITING,rank);
        assert(!memcmp(&old,&HRS.leader[incumbent],sizeof old));
        uint8_t xp=3u*rank, loyalty=60u+xp;
        HRS.quarter=0;
        for (uint8_t candidate=1;candidate<HOURS_CANDIDATES;++candidate)
            interview_cards(candidate,xp,loyalty,0);
        interview_cards(0,0,0,1);
        uint8_t fee=hours_candidate_fee(id);
        assert(fee==base_fee-rank);
        uint16_t purse=R.cash;
        R.cash=fee-1u;
        reject(ACT_RECRUIT,id,SHORT_CASH);
        assert(!hours_candidate_signed(id));
        R.cash=purse;
        sign(ACT_RECRUIT,id);
        uint8_t hired=hours_candidate_seat(id);
        assert(hired<STAFF && hired!=incumbent && R.act_value==hired+1u);
        assert(R.act_cost==fee && R.cash==purse-fee);
        HoursLeader *new=&HRS.leader[hired];
        assert(new->xp==xp && new->loyalty==loyalty && !new->rank && !new->corruption && !new->training);
        reject(ACT_RECRUIT,id,ALREADY);
        sign(ACT_TRAIN,HOURS_TRAIN_ARG(incumbent,HCT_BOOKS));
        sign(ACT_TRAIN,HOURS_TRAIN_ARG(hired,HCT_BOOKS));
        assert(HRS.leader[incumbent].training==new->training);
        assert(!HRS.leader[incumbent].xp && new->xp==xp);
        hours_after_load();
        assert(!HRS.leader[incumbent].xp && new->xp==xp && new->loyalty==loyalty);
        uint8_t gain=1u+hours_level(HX_MENTORING);
        sign(ACT_WAIT,1);
        assert(HRS.leader[incumbent].xp==gain && new->xp==xp);
        HRS.quarter=0;
        if (rank<3u) reject(ACT_RANK,hired,NOT_READY);
        else {
            sign(ACT_RANK,hired);
            assert(new->rank==1u && new->xp==xp && new->loyalty==loyalty+8u);
        }
        HRS.quarter=0;
        sign(ACT_RETIRE_STAFF,hired);
        reject(ACT_RECRUIT,id,ALREADY);
        sign(ACT_RECRUIT,4u);
        assert(hours_candidate_seat(4u)==hired && new->xp==xp && new->loyalty==loyalty);
        printf("Recruiting %u | paid $%u, new XP %u and loyalty %u, same training and no grant to serving officer\n",
               rank,fee,xp,loyalty);
    }
}

int main(void)
{
    lending();
    recruiting();
    printf("%u model-built cards; widest row %u px; widest option %u px\n",measured,widest,widest_option);
    return 0;
}
