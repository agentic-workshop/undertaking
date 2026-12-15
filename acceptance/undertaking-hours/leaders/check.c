#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "album.h"
#include "hours/leaders.h"
#include "hours/orders.h"
#include "face.h"
#define HOUSE_LETTERPRESS_MARKS
#include "hours/marks.h"

Album album;
static unsigned cards,widest;
static unsigned portrait_cards;

static unsigned measure(const char *line)
{
    unsigned width=0;
    while (*line) {
        unsigned char ch=*line++;
        if (ch=='[' && line[0]=='i' && line[1]==']') {
            line+=2;
            width+=mark_advance[INFO_MARK-WARE_MARK];
        } else if (ch=='[' || ch==']') {
            width+=mark_advance[(ch=='[' ? OPEN_MARK : CLOSE_MARK)-WARE_MARK];
        } else {
            assert(ch>=32u && ch<32u+sizeof advance);
            width+=advance[ch-32u];
        }
    }
    return width ? width-1u : 0;
}

static void check_layout(void)
{
    assert(!U.invalid && U.choices<=12u);
    for (uint8_t i=0;i<U.choices;++i) {
        assert(U.row[i]>=U.start && U.row[i]<17u && U.style[U.row[i]]==4u);
        assert(!i || U.row[i]>U.row[i-1u]);
    }
    for (uint8_t y=U.start;y<18u;++y) {
        unsigned width=measure(U.line[y]);
        if (width>widest) widest=width;
        if (width>(U.style[y]==4u ? 138u : 150u)) {
            fprintf(stderr,"Page %u ref %u row %u is %u pixels: %s\n",U.page,U.ref,y,width,U.line[y]);
            assert(!"row outside width budget");
        }
    }
    ++cards;
    portrait_cards+=U.art>=I_HOURS_FACE && U.art<=I_HOURS_FACE_LAST;
}

static void page(uint8_t kind,uint8_t ref,uint8_t tab,uint8_t chunk)
{
    Realm before=R;
    memset(&U,0,sizeof U);
    U.page=kind;
    U.ref=ref;
    U.tab=tab;
    U.leaf=chunk;
    hours_page_roster();
    check_layout();
    assert(memcmp(&R,&before,sizeof R)==0);
}

static void quote(uint8_t code,uint8_t arg)
{
    Realm before=R;
    memset(&U,0,sizeof U);
    U.page=PG_CONFIRM;
    U.ref=code;
    hours_leader_review(code,arg);
    check_layout();
    assert(memcmp(&R,&before,sizeof R)==0);
}

static uint8_t option_with(uint8_t kind,uint8_t ref)
{
    for (uint8_t i=0;i<U.choices;++i)
        if (U.opcode[i]==kind && U.param[i]==ref) return 1;
    return 0;
}

static void deeds(void)
{
    static const uint16_t seeds[]={0x18EF,0x51A7,0xA867};
    uint8_t catalog[HOURS_CANDIDATES],previous[HOURS_CANDIDATES];
    unsigned signatures=0;
    for (uint8_t s=0;s<sizeof seeds/sizeof seeds[0];++s) {
        sim_init(seeds[s]);
        house_reset();
        campaign_ready();
        campaign_open();
        R.cash=65535u;
        uint16_t rng=R.rng;
        char names[HOURS_CANDIDATES][HOURS_NAME_LENGTH];
        uint8_t seen[HOURS_CANDIDATES]={0};
        for (uint8_t trade=0;trade<HV_COUNT;++trade) {
            for (uint8_t chunk=0;chunk<4u;++chunk) {
                page(PG_CANDIDATES,0,trade,chunk);
                for (uint8_t row=0;row<4u;++row) {
                    uint8_t pos=4u*chunk+row;
                    uint8_t id=hours_candidate_at(trade,pos);
                    assert(id<HOURS_CANDIDATES && hours_candidate_vocation(id)==trade);
                    assert(!seen[id]++);
                    assert(U.opcode[row]==PG_CANDIDATE && U.param[row]==id);
                    catalog[trade*16u+pos]=id;
                }
            }
        }
        assert(catalog[0]==0);
        if (s) assert(memcmp(catalog,previous,sizeof catalog)!=0);
        memcpy(previous,catalog,sizeof catalog);
        uint32_t hash=0;
        for (uint8_t id=0;id<HOURS_CANDIDATES;++id) {
            hours_candidate_name(id,names[id]);
            for (uint8_t j=0;j<id;++j) assert(strcmp(names[id],names[j]));
            uint8_t candidate_fee=hours_candidate_fee(id);
            assert(candidate_fee>=8u && candidate_fee<=20u);
            hash=hash*31u+candidate_fee*8u+hours_candidate_quirk(id);
            page(PG_CANDIDATE,id,0,0);
            assert(U.art==I_HOURS_FACE+id && U.start==5u);
            assert(option_with(PG_MANUAL,HI_AUTHORITY));
            assert(option_with(PG_MANUAL,HI_QUIRK));
            assert(option_with(OP_REVIEW+ACT_RECRUIT,id));
            assert(U.line[6][0] && U.line[7][0]);
            quote(ACT_RECRUIT,id);
        }
        assert(!strcmp(names[0],"Inez Shaw"));
        assert(campaign_save()==OKAY && !campaign_volatile());
        campaign_start(seeds[s]^0xFFFFu);
        assert(R.seed!=seeds[s] && campaign_restore()==OKAY && R.seed==seeds[s]);
        for (uint8_t i=0;i<HOURS_CANDIDATES;++i)
            assert(hours_candidate_at(i/16u,i%16u)==catalog[i]);
        assert(R.rng==rng);
        uint32_t restored=0;
        for (uint8_t id=0;id<HOURS_CANDIDATES;++id)
            restored=restored*31u+hours_candidate_fee(id)*8u+hours_candidate_quirk(id);
        assert(restored==hash);
        assert(campaign_act(ACT_RECRUIT,0)==OKAY);
        assert(HRS.quarter==1u && R.act_cost==H_FEE && hours_candidate_seat(0)==0u);
        Realm signed_book=R;
        assert(campaign_act(ACT_RECRUIT,0)==ALREADY && memcmp(&R,&signed_book,sizeof R)==0);
        assert(campaign_act(ACT_ASSIGN,HOURS_ASSIGN(HOME_PIT,1))==OKAY);
        assert(HRS.quarter==2u && hours_appointment(0)==HOME_PIT && house.foreman);
        signatures+=HOURS_CANDIDATES;
        printf("Deed %04X: 48 distinct offers, terms %08lX\n",seeds[s],(unsigned long)hash);
    }
    assert(signatures==144u);
}

static void strength_candidates(void)
{
    campaign_start(0x51A7);
    R.ready=1;
    R.cash=0;
    assert(hours_leader_order(ACT_RECRUIT,0)==SHORT_CASH);
    assert(!hours_candidate_signed(0));
    R.cash=1000;
    for (uint8_t id=0;id<STAFF;++id) {
        uint16_t cash=R.cash;
        uint8_t fee=hours_candidate_fee(id);
        assert(hours_leader_order(ACT_RECRUIT,id)==OKAY);
        assert(R.act_value==id+1u && R.act_cost==fee && R.cash==cash-fee);
        assert(hours_candidate_seat(id)==id);
    }
    assert(hours_free_seats()==0 && hours_leader_order(ACT_RECRUIT,12)==FULL);
    Realm full=R;
    for (uint8_t repeat=0;repeat<2u;++repeat) assert(hours_leader_order(ACT_RECRUIT,0)==ALREADY);
    assert(memcmp(&R,&full,sizeof R)==0);

    R.where=CITY;
    R.home=R.posts[CITY];
    for (uint8_t i=0;i<TITLES;++i) R.site[i].owned=1;
    for (uint8_t i=0;i<=CITY_COUNCIL;++i) {
        assert(campaign_manage(ACT_ASSIGN,HOURS_ASSIGN(i,i+1u))==OKAY);
        assert(hours_appointment(i)==i);
    }
    uint8_t seat=STAFF;
    assert(campaign_manage(ACT_ASSIGN,HOURS_ASSIGN(HOME_PIT,seat))==OKAY);
    assert(!hours_is_shaw(seat));
    assert(campaign_manage(ACT_ASSIGN,HOURS_ASSIGN(RELAY,seat))==OKAY);
    assert(!R.site[HOME_PIT].officer && hours_appointment(seat-1u)==RELAY);
    assert(campaign_manage(ACT_ASSIGN,HOURS_ASSIGN(RELAY,0))==OKAY);
    assert(hours_appointment(seat-1u)==NONE);
    assert(campaign_manage(ACT_ASSIGN,HOURS_ASSIGN(RELAY,seat))==OKAY);
    assert(hours_leader_order(ACT_OFFICE,(HO_WORKS<<4)|seat)==OKAY);
    for (uint8_t i=0;i<3u;++i) page(PG_OFFICERS,0,0,i);
    for (uint8_t i=0;i<STAFF;++i) {
        page(PG_OFFICER,i,0,0);
        page(PG_WATCH,i,0,0);
        page(PG_WATCH,i,0,1);
        page(PG_OFFICE,i,0,0);
        quote(ACT_RANK,i);
    }
    for (uint8_t id=0;id<=CITY_COUNCIL;++id) {
        for (uint8_t leaf=0;leaf<4u;++leaf) page(PG_POST,id,0,leaf);
        quote(ACT_ASSIGN,HOURS_ASSIGN(id,seat));
    }

    Holding *h=&R.site[RELAY];
    h->fault=STRIKE; h->strength=5; h->since=4;
    campaign_incident(RELAY);
    assert(R.officer[seat-1u].dead==UNREPORTED && h->last==EV_KILLED);
    campaign_report(RELAY,0);
    assert(h->due && h->letter.incident==EV_KILLED && h->letter.charge==seat);
    uint8_t filed=hours_leader_filed(seat-1u,RELAY);
    assert(filed && !campaign_ability(seat-1u,RELAY));
    assert(!hours_office(HO_WORKS) && hours_office_filed(HO_WORKS)==seat);
    assert(hours_leader_order(ACT_RECRUIT,12)==FULL && !hours_free_seats());
    assert(campaign_manage(ACT_ASSIGN,HOURS_ASSIGN(RELAY,0))==OKAY);
    assert(campaign_manage(ACT_ASSIGN,HOURS_ASSIGN(CITY_COUNCIL,seat))==OKAY);
    assert(R.regent==seat);

    /* Deliver the sealed telegram after the recall and new appointment. */
    campaign_deliver(RELAY);
    assert(R.officer[seat-1u].dead==DEAD && !R.regent && !hours_office_filed(HO_WORKS));
    assert(hours_free_seats()==1u);
    page(PG_OFFICER,seat-1u,0,0);
    assert(strstr(U.line[7],"Lost"));
    uint8_t notice=(R.index+LOG_SIZE-1u)%LOG_SIZE;
    assert(R.log[notice].kind==EV_KILLED && R.log[notice].value==seat);
    HRS.kit[seat-1u]=0x31;
    assert(hours_leader_order(ACT_RECRUIT,12)==OKAY);
    assert(R.act_value==seat && !R.officer[seat-1u].dead && HRS.kit[seat-1u]==0u);
    assert(R.log[notice].value==(HOURS_ARCHIVED_NAME|11u));
    assert(hours_candidate_seat(11)==NONE && hours_leader_order(ACT_RECRUIT,11)==ALREADY);
    memset(&U,0,sizeof U);
    U.page=PG_LETTERS;
    page_directory();
    check_layout();
    assert(strstr(U.line[4],"Mme. Arno"));
    printf("Filled twelve seats, moved seat 12, delivered its death and retained the old name in dispatch.\n");
}

static void migration(void)
{
    static const uint8_t old[]={0,2,11,6,3,8};
    memset(&R,0,sizeof R);
    for (uint8_t i=0;i<6u;++i) {
        R.officer[i]=(Officer){old[i],i%3u,2,14,1,ALIVE,4};
    }
    hours_leaders_init(1);
    for (uint8_t i=0;i<6u;++i) {
        char actual[HOURS_NAME_LENGTH],expected[HOURS_NAME_LENGTH];
        assert(hours_candidate_seat(old[i])==i);
        hours_candidate_name(old[i],expected);
        hours_name(i,actual);
        assert(!strcmp(actual,expected));
        assert(R.officer[i].trade==2u && HRS.leader[i].xp==24u);
    }
    assert(hours_free_seats()==6u && hours_is_shaw(1u));
}

static void retirement_refused(uint8_t slot,uint8_t expected)
{
    Realm before=R;
    assert(hours_retirement_check(slot)==expected);
    assert(campaign_act(ACT_RETIRE_STAFF,slot)==expected);
    assert(memcmp(&R,&before,sizeof R)==0);
}

static void retirement(void)
{
    sim_init(0x51A7);
    house_reset();
    campaign_ready();
    campaign_open();
    R.cash=100;
    assert(hours_leader_order(ACT_RECRUIT,0)==OKAY);
    retirement_refused(STAFF,NO_OFFICER);
    retirement_refused(1,NO_OFFICER);
    assert(campaign_manage(ACT_ASSIGN,HOURS_ASSIGN(CITY_COUNCIL,1))==OKAY);
    retirement_refused(0,NOT_READY);
    assert(campaign_manage(ACT_ASSIGN,HOURS_ASSIGN(CITY_COUNCIL,0))==OKAY);
    assert(hours_leader_order(ACT_OFFICE,(HO_VOICE<<4)|1u)==OKAY);
    retirement_refused(0,NOT_READY);
    assert(hours_leader_order(ACT_OFFICE,HO_VOICE<<4)==OKAY);
    assert(campaign_manage(ACT_ASSIGN,HOURS_ASSIGN(HOME_PIT,1))==OKAY);
    retirement_refused(0,NOT_READY);
    R.where=CITY;
    R.home=R.posts[CITY];
    campaign_report(HOME_PIT,0);
    assert(R.site[HOME_PIT].due && R.site[HOME_PIT].letter.officer==1u);
    assert(campaign_manage(ACT_ASSIGN,HOURS_ASSIGN(HOME_PIT,0))==OKAY);
    retirement_refused(0,WAIT_DUE);
    quote(ACT_RETIRE_STAFF,0);
    assert(strstr(U.line[12],"mail"));
    campaign_deliver(HOME_PIT);
    HRS.plan[HOME_PIT]=(HoursPlanData){HP_THRIFT,1,48,0,0,0,HPO_SIGNED,0};
    retirement_refused(0,NOT_READY);
    HRS.plan[HOME_PIT].result=HPO_DONE;
    R.officer[0].dead=UNREPORTED;
    retirement_refused(0,NO_OFFICER);
    R.officer[0].dead=ALIVE;

    page(PG_OFFICER,0,0,0);
    assert(option_with(OP_REVIEW+ACT_RETIRE_STAFF,0));
    quote(ACT_RETIRE_STAFF,0);
    assert(strstr(U.line[8],"for good") && strstr(U.line[9],"Refund $0"));
    HRS.kit[0]=0x21u;
    uint16_t cash=R.cash;
    assert(campaign_act(ACT_RETIRE_STAFF,0)==OKAY);
    assert(!R.act_cost && R.act_value==0u && R.cash==cash && HRS.quarter==1u);
    assert(!R.officer[0].hired && !HRS.kit[0] && hours_free_seats()==STAFF);
    assert(hours_candidate_signed(0) && hours_candidate_seat(0)==NONE);
    assert(HRS.plan[HOME_PIT].officer==HOURS_ARCHIVED_NAME);
    assert(campaign_act(ACT_RECRUIT,0)==ALREADY);
    assert(campaign_act(ACT_RECRUIT,13)==OKAY && hours_candidate_seat(13)==0u);
    assert(campaign_save()==OKAY && !campaign_volatile());
    campaign_start(0x18EF);
    assert(campaign_restore()==OKAY);
    assert(hours_candidate_signed(0) && hours_candidate_seat(13)==0u);
    assert(HRS.plan[HOME_PIT].officer==HOURS_ARCHIVED_NAME);
    memset(&U,0,sizeof U);
    U.page=PG_ORDERS;
    hours_page_plans();
    check_layout();
    assert(!strcmp(U.line[6],"Inez Shaw"));
    printf("Retirement freed one seat, preserved the closed signature and original plan name, and survived v7 reload.\n");
}

void check_careers(void);

int main(void)
{
    deeds();
    strength_candidates();
    migration();
    retirement();
    check_careers();
    printf("%u cards (%u portraits), longest text run %u pixels.\n",cards,portrait_cards,widest);
    return 0;
}
