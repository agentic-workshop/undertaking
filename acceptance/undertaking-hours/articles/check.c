/* Use the shipped page builder, compositor, controller, model and journal. */
#define main flow_layout_main
#include "../flow/layout.c"
#undef main
#include "hours/articles.h"
#include "hours/risk.h"

typedef struct {
    uint8_t first, second, patent, fee, backer, rival;
    int8_t pressure[HZ_COUNT];
} ArticleTrial;

static const ArticleTrial trials[HOURS_ARTICLE_COUNT]={
    {HO_WORKS,HO_PURSE,HX_METALLURGY,10,HF_UNION,HF_BANK,{-7,0,3,0}},
    {HO_VOICE,HO_PURSE,HX_DIPLOMACY,12,HF_BANK,HF_CHAPEL,{0,0,-8,4}},
    {HO_WORKS,HO_LANTERN,HX_LOGISTICS,8,HF_CHAPEL,HF_UNION,{3,-8,0,0}},
    {HO_VOICE,HO_LANTERN,HX_WATCH,14,HF_CLUB,HF_CHAPEL,{0,4,0,-7}}
};

static void book_order(uint8_t code,uint8_t arg)
{
    HRS.quarter=0;
    assert(campaign_act(code,arg)==OKAY);
    assert(HRS.quarter==1);
}

static void office_order(uint8_t office,uint8_t seat)
{
    book_order(ACT_OFFICE,(uint8_t)((office<<4)|seat));
}

static void appoint(uint8_t id,uint8_t reversed)
{
    opening(0x51a7u);
    at(CITY);
    R.cash=900;
    for (uint8_t candidate=0;candidate<3u;++candidate) book_order(ACT_RECRUIT,candidate);
    HRS.leader[0].xp=8;
    book_order(ACT_RANK,0);
    assert(HRS.leader[0].rank==1);
    const ArticleTrial *t=&trials[id-1u];
    office_order(t->first,1u+reversed);
    office_order(t->second,2u-reversed);
    HRS.science[t->patent]=1;
    HRS.quarter=0;
}

static void refusal(uint8_t arg,uint8_t result)
{
    Realm before=R;
    assert(campaign_act(ACT_OFFICE,arg)==result);
    assert(!memcmp(&before,&R,sizeof R));
    quote(ACT_OFFICE,arg);
    for (uint8_t i=0;i<U.choices;++i) assert(U.opcode[i]!=OP_ACCEPT);
    assert(!memcmp(&before,&R,sizeof R));
}

static void liabilities(uint8_t id)
{
    appoint(id,0);
    const ArticleTrial *t=&trials[id-1u];
    uint8_t arg=HOURS_ARTICLE_ORDER+id;
    refusal(HOURS_ARTICLE_ORDER,ALREADY);
    refusal(HOURS_ARTICLE_ORDER+HOURS_ARTICLE_COUNT+1u,BAD_SITE);
    refusal(255u,BAD_SITE);
    uint8_t second=HRS.office[t->second];
    HRS.office[t->second]=0;
    refusal(arg,NO_OFFICER);
    HRS.office[t->second]=HRS.office[t->first];
    refusal(arg,NO_OFFICER);
    HRS.office[t->second]=second;
    HRS.leader[0].rank=0;
    refusal(arg,NOT_READY);
    HRS.leader[0].rank=1;
    HRS.science[t->patent]=0;
    refusal(arg,NEED_TECH);
    HRS.science[t->patent]=1;
    R.cash=t->fee-1u;
    refusal(arg,SHORT_CASH);
    R.cash=t->fee;
    uint16_t initial_turn=R.turn, expenses=R.expenses;
    HRS.quarter=2;
    assert(campaign_act(ACT_OFFICE,arg)==OKAY);
    assert(!R.cash && R.expenses==expenses+t->fee && R.act_cost==t->fee);
    assert(HRS.article==id && HRS.ratified==(1u<<(id-1u)));
    assert(R.turn==initial_turn && HRS.quarter==3);
    assert(HRS.standing[t->backer]==55 && HRS.standing[t->rival]==46);
    refusal(arg,ALREADY);
    refusal(HOURS_ARTICLE_ORDER+(id%HOURS_ARTICLE_COUNT)+1u,FULL);
    assert(campaign_act(ACT_OFFICE,HOURS_ARTICLE_ORDER)==OKAY);
    assert(!R.cash && !HRS.article && HRS.quarter==3 && R.turn==initial_turn);
    assert(HRS.ratified==(1u<<(id-1u)) && R.act_cost==0 && R.act_value==id);
    assert(HRS.standing[t->backer]==55 && HRS.standing[t->rival]==46);
    refusal(HOURS_ARTICLE_ORDER,ALREADY);
    HRS.quarter=0;
    R.cash=t->fee;
    assert(campaign_act(ACT_OFFICE,arg)==OKAY);
    assert(!R.cash && HRS.quarter==1 && R.act_value==0);
    assert(HRS.standing[t->backer]==55 && HRS.standing[t->rival]==46);
}

static void next_draws(uint16_t seeds[HOURS_CHANCES])
{
    unsigned filled=0;
    for (uint16_t seed=1;seed && filled<HOURS_CHANCES;++seed) {
        R.rng=seed;
        uint8_t draw=campaign_random(HOURS_CHANCES);
        if (!seeds[draw]) {
            seeds[draw]=seed;
            ++filled;
        }
    }
    assert(filled==HOURS_CHANCES);
}

static void incident_matches(uint8_t site,const uint8_t chance[HZ_COUNT],const uint16_t *seeds)
{
    unsigned boundary=chance[0];
    uint8_t cause=0;
    for (uint8_t draw=0;draw<HOURS_CHANCES;++draw) {
        while (cause<HZ_COUNT && draw>=boundary) {
            if (++cause<HZ_COUNT) boundary+=chance[cause];
        }
        hours_clear_risk(site);
        R.rng=seeds[draw];
        uint8_t result=hours_incident(site,0);
        assert((result!=HOURS_QUIET)==(cause<HZ_COUNT));
        assert(hours_hazard(site,0)==(cause<HZ_COUNT ? cause : NONE));
    }
}

static void forecast_matrix(uint8_t id,uint8_t reversed)
{
    const ArticleTrial *t=&trials[id-1u];
    appoint(id,reversed);
    assert(hours_office(t->first)==1u+reversed && hours_office(t->second)==2u-reversed);
    assert(!hours_article_terms(0,HZ_DARK) && !hours_article_terms(255,HZ_DARK));
    assert(!hours_article_terms(id,HZ_COUNT));
    for (uint8_t h=0;h<HZ_COUNT;++h) assert(hours_article_terms(id,h)==t->pressure[h]);
    static const uint8_t holdings[]={HOME_PIT,RED_PIT,DEPOT_YARD,DISTRICT+2u};
    for (uint8_t i=0;i<sizeof holdings;++i) R.site[holdings[i]].owned=1;
    R.agitation=16;
    R.heat=2;
    uint8_t before[sizeof holdings][HZ_COUNT], predicted[sizeof holdings][HZ_COUNT];
    uint16_t seeds[HOURS_CHANCES]={0};
    next_draws(seeds);
    for (uint8_t i=0;i<sizeof holdings;++i) {
        uint8_t site=holdings[i];
        Realm snapshot=R;
        hours_article_forecast(site,0,before[i]);
        hours_article_forecast(site,id,predicted[i]);
        assert(!memcmp(&R,&snapshot,sizeof R));
        incident_matches(site,before[i],seeds);
    }
    book_order(ACT_OFFICE,HOURS_ARTICLE_ORDER+id);
    assert(hours_active_article(0)==id && hours_active_article(1)==id);
    /* The preview isolates the article terms from any first-vote opinions. */
    HRS.standing[t->backer]=HRS.standing[t->rival]=50;
    uint8_t helpful=0, harmful=0;
    for (uint8_t i=0;i<sizeof holdings;++i) {
        uint8_t site=holdings[i];
        for (uint8_t h=0;h<HZ_COUNT;++h) {
            uint8_t actual=hours_risk(site,h);
            assert(actual==predicted[i][h]);
            if (!t->pressure[h]) assert(actual==before[i][h]);
            else if (t->pressure[h]<0) helpful+=(actual<before[i][h]);
            else harmful+=(actual>before[i][h]);
        }
        incident_matches(site,predicted[i],seeds);
    }
    assert(helpful>=2u && harmful>=2u);

    R.agitation=R.heat=255;
    R.strikes=3;
    R.crisis=1;
    for (uint8_t i=0;i<sizeof holdings;++i) {
        uint8_t site=holdings[i], chance[HZ_COUNT];
        unsigned total=0;
        hours_article_forecast(site,id,chance);
        for (uint8_t h=0;h<HZ_COUNT;++h) total+=chance[h];
        assert(total==HOURS_CHANCES);
        incident_matches(site,chance,seeds);
    }
}

static void open_chamber(void)
{
    open_card(PG_CABINET,0);
    page_build();
    press(UI_RIGHT);
    U.cursor=find_choice(PG_OFFICE,NONE);
    press(UI_A);
    assert(U.page==PG_OFFICE && U.ref==NONE && U.tabs==4 && U.leaves==2);
}

static void check_player(void)
{
    appoint(1,0);
    open_chamber();
    card(PG_OFFICE,NONE);
    open_chamber();
    press(UI_RIGHT);
    uint8_t choices=U.choices;
    for (uint8_t i=0;i<choices;++i) press(UI_DOWN);
    assert(U.tab==1 && U.leaf==1 && !U.cursor);
    uint8_t selection=find_choice(PG_MANUAL,HI_TECH_BASE+HX_DIPLOMACY);
    while (U.cursor<selection) press(UI_DOWN);
    uint8_t scroll=U.scroll;
    Realm before=R;
    press(UI_A);
    assert(U.page==PG_MANUAL && U.ref==HI_TECH_BASE+HX_DIPLOMACY);
    press(UI_B);
    assert(U.page==PG_OFFICE && U.tab==1 && U.leaf==1 && U.cursor==selection && U.scroll==scroll);
    assert(!memcmp(&before,&R,sizeof R));
    ++help_returns;
    press(UI_LEFT);
    assert(!U.tab && !U.leaf);
    U.cursor=find_choice(OP_REVIEW+ACT_OFFICE,HOURS_ARTICLE_ORDER+1u);
    press(UI_A);
    assert(U.page==PG_CONFIRM && strstr(U.line[14],"1/4") && strstr(U.line[12],"$10"));
    U.cursor=find_choice(PG_MANUAL,HI_TECH_BASE+HX_METALLURGY);
    selection=U.cursor;
    press(UI_A);
    assert(U.page==PG_MANUAL);
    press(UI_B);
    assert(U.page==PG_CONFIRM && U.ref==HOURS_ARTICLE_ORDER+1u && U.cursor==selection);
    assert(!memcmp(&before,&R,sizeof R));
    ++help_returns;
    U.cursor=find_choice(OP_ACCEPT,0);
    press(UI_A);
    assert(U.page==PG_NEWS && HRS.article==1 && HRS.quarter==1);
    assert(strstr(U.line[4],"ratified") && strstr(U.line[5],"$10"));
    inspect();
    press(UI_B);
    assert(U.page==PG_OFFICE && !U.tab);
    R.cash=0;
    U.cursor=find_choice(OP_REVIEW+ACT_OFFICE,HOURS_ARTICLE_ORDER);
    press(UI_A);
    assert(U.page==PG_CONFIRM && strstr(U.line[14],"No time") && strstr(U.line[12],"$0"));
    U.cursor=find_choice(OP_ACCEPT,0);
    press(UI_A);
    assert(U.page==PG_NEWS && !HRS.article && HRS.quarter==1 && !R.cash);
    assert(strstr(U.line[4],"repealed"));
    inspect();
}

static void check_names(void)
{
    appoint(1,0);
    for (uint8_t candidate=0;candidate<HOURS_CANDIDATES;++candidate) {
        HRS.leader[0].identity=HRS.leader[1].identity=candidate;
        quote(ACT_OFFICE,HOURS_ARTICLE_ORDER+1u);
        for (uint8_t i=0;i<U.choices;++i) assert(measure(U.line[U.row[i]])<=138u);
    }
}

static void check_mail(void)
{
    appoint(1,0);
    book_order(ACT_OFFICE,HOURS_ARTICLE_ORDER+1u);
    book_order(ACT_ASSIGN,HOURS_ASSIGN(HOME_PIT,1));
    Holding *pit=&R.site[HOME_PIT];
    pit->fault=BELT;
    pit->since=4;
    pit->strength=5;
    pit->last=0;
    open_chamber();
    char public[2][18][40];
    for (uint8_t leaf=0;leaf<2u;++leaf) {
        U.leaf=leaf;
        page_build();
        memcpy(public[leaf],U.line,sizeof U.line);
    }
    campaign_incident(HOME_PIT);
    assert(R.officer[0].dead==UNREPORTED && pit->last==EV_KILLED);
    assert(!hours_active_article(0) && hours_active_article(1)==1u && HRS.article==1u);
    for (uint8_t leaf=0;leaf<2u;++leaf) {
        U.leaf=leaf;
        page_build();
        for (uint8_t y=0;y<18u;++y) assert(!strcmp(public[leaf][y],U.line[y]));
    }
    /* A death pending delivery cannot invalidate the public signature. */
    assert(campaign_act(ACT_OFFICE,HOURS_ARTICLE_ORDER)==OKAY);
    book_order(ACT_OFFICE,HOURS_ARTICLE_ORDER+1u);
    assert(!hours_active_article(0) && hours_active_article(1)==1u);
    campaign_report(HOME_PIT,0);
    assert(pit->due && R.officer[0].dead==UNREPORTED);
    campaign_deliver(HOME_PIT);
    assert(R.officer[0].dead==DEAD && !HRS.office[HO_WORKS]);
    assert(!hours_active_article(0) && !hours_active_article(1) && HRS.article==1u);
    U.leaf=0;
    page_build();
    assert(strstr(U.line[2],"suspended"));
    office_order(HO_WORKS,3);
    assert(!hours_active_article(0) && !hours_active_article(1));
    HRS.leader[2].xp=8;
    book_order(ACT_RANK,2);
    assert(hours_active_article(0)==1 && hours_active_article(1)==1);
    page_build();
    assert(strstr(U.line[2],"in force"));
}

static void check_journal(void)
{
    appoint(1,0);
    HRS.standing[HF_UNION]=99;
    HRS.standing[HF_BANK]=1;
    book_order(ACT_OFFICE,HOURS_ARTICLE_ORDER+1u);
    assert(HRS.standing[HF_UNION]==100 && HRS.standing[HF_BANK]==0);
    assert(hours_sane());
    assert(campaign_save()==OKAY);
    campaign_start(97u);
    assert(!HRS.article && !HRS.ratified);
    assert(campaign_restore()==OKAY);
    assert(HRS.article==1 && HRS.ratified==1 && hours_active_article(1)==1);
    assert(HRS.standing[HF_UNION]==100 && HRS.standing[HF_BANK]==0);
    assert(HRS.quarter==1);
    HRS.article=5;
    assert(!hours_sane() && campaign_save()==CANNOT_SAVE);
    HRS.article=1;
    HRS.ratified=0;
    assert(!hours_sane() && campaign_save()==CANNOT_SAVE);
    HRS.ratified=129;
    assert(!hours_sane() && campaign_save()==CANNOT_SAVE);
    HRS.ratified=1;
    R.cash=0;
    assert(campaign_act(ACT_OFFICE,HOURS_ARTICLE_ORDER)==OKAY);
    assert(campaign_save()==OKAY);
    campaign_start(97u);
    assert(campaign_restore()==OKAY);
    assert(!HRS.article && HRS.ratified==1 && !R.cash && HRS.quarter==1);
    HRS.standing[HF_UNION]=HRS.standing[HF_BANK]=50;
    R.cash=10;
    book_order(ACT_OFFICE,HOURS_ARTICLE_ORDER+1u);
    assert(HRS.standing[HF_UNION]==50 && HRS.standing[HF_BANK]==50);
    assert(HRS.ratified==1);
}

static void check_all_signatures(void)
{
    appoint(1,0);
    for (uint8_t id=1;id<=HOURS_ARTICLE_COUNT;++id) {
        const ArticleTrial *t=&trials[id-1u];
        if (hours_office(t->first)!=1u) office_order(t->first,1u);
        if (hours_office(t->second)!=2u) office_order(t->second,2u);
        HRS.science[t->patent]=1;
        book_order(ACT_OFFICE,HOURS_ARTICLE_ORDER+id);
        assert(HRS.article==id && HRS.ratified==(1u<<id)-1u);
        assert(campaign_act(ACT_OFFICE,HOURS_ARTICLE_ORDER)==OKAY);
    }
    assert(!HRS.article && HRS.ratified==15u && hours_sane());
}

static void check_shift_receipt(void)
{
    appoint(1,0);
    HRS.quarter=3u;
    uint16_t turn=R.turn;
    open_chamber();
    U.cursor=find_choice(OP_REVIEW+ACT_OFFICE,HOURS_ARTICLE_ORDER+1u);
    press(UI_A);
    assert(U.page==PG_CONFIRM && strstr(U.line[15],"Closes this shift"));
    U.cursor=find_choice(OP_ACCEPT,0);
    press(UI_A);
    assert(R.turn==turn+1u && HRS.quarter==0 && HRS.article==1);
    assert(U.page==PG_NEWS && strstr(U.line[5],"$10"));
    assert(strstr(U.line[7],"+5") && strstr(U.line[8],"-4"));
    inspect();
}

int main(void)
{
    for (uint8_t id=1;id<=HOURS_ARTICLE_COUNT;++id) {
        liabilities(id);
        forecast_matrix(id,0);
        forecast_matrix(id,1);
    }
    check_player();
    check_names();
    check_mail();
    check_journal();
    check_all_signatures();
    check_shift_receipt();
    assert(!failures && !dropped[PG_OFFICE] && !dropped[PG_CONFIRM] && !dropped[PG_NEWS]);
    printf("PASS four articles, both seating orders, four holdings, all 64 live draws before and after\n");
    printf("PASS %u rendered cards, %u rows, %u Codex returns, %u cancellations\n",
           cards,rows,help_returns,quote_returns);
    printf("PASS filed silence until death dispatch, replacement and promotion, v7 save and zero-cash repeal\n");
    return 0;
}
