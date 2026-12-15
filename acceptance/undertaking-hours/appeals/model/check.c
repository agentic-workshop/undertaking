#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "album.h"
#include "hours/appeals.h"
#include "hours/cases.h"
#include "hours/clock.h"
#include "hours/relics.h"
#include "hours/standing.h"
#include "face.h"
#define HOUSE_LETTERPRESS_MARKS
#define v house_video
#include "letterpress.h"

Realm realm;
Album album;
HouseVideo house_video;

static unsigned patterns, cards, rows, denied;
static unsigned widest;

typedef struct {
    const char *title, *venue;
    uint8_t parent, support, petitioner, rival;
    uint8_t fees[2][2], good[2], amount[2], gain[2], loss[2];
} Expected;

static const Expected expected[HOURS_APPEALS]={
    {"The Baker's Warrant", "Inkwell Gaol", 18,0,HF_UNION,HF_BANK,
     {{4,6},{6,4}}, {TONIC,GLASS}, {1,2}, {6,6}, {4,4}},
    {"A Face in Custody", "Inkwell Gaol", 12,22,HF_GLASS,HF_CHAPEL,
     {{5,6},{4,5}}, {GLASS,SALT}, {1,2}, {7,6}, {4,5}},
    {"Forty Blank Keys", "Ashgate Gaol", 3,21,HF_BANK,HF_CLUB,
     {{7,6},{5,7}}, {COIL,ICHOR}, {1,1}, {7,7}, {5,4}},
    {"The Gaoler's Milk", "Ashgate Gaol", 6,19,HF_CHAPEL,HF_ENGINE,
     {{4,5},{5,3}}, {SALT,COIL}, {2,1}, {8,5}, {4,5}},
    {"The Snow Watch", "Upper Survey House", 1,20,HF_ENGINE,HF_UNION,
     {{6,5},{5,7}}, {COIL,CINDER}, {1,2}, {6,8}, {6,6}},
    {"The Sluice Boundary", "Upper Survey House", 9,23,HF_SEAL,HF_BANK,
     {{8,7},{6,5}}, {GLASS,SALT}, {2,2}, {8,6}, {6,5}},
    {"The Van on the Shelf", "Upper Survey House", 16,8,HF_CLUB,HF_ENGINE,
     {{9,8},{7,6}}, {SEAL,COIL}, {1,2}, {8,7}, {7,5}},
    {"Beds Above the Mist", "Upper Survey House", 20,4,HF_PHYSIC,HF_GLASS,
     {{7,8},{5,6}}, {TONIC,ICHOR}, {2,1}, {8,6}, {5,6}}
};

static const char *const bodies[]={
    "Eberl Glassworks", "Eberl Physic Row", "Eberl Engine Hall", "Eberl Seal Court",
    "Pit Union", "Exchange Bank", "Cinder Club", "Ash Chapel"
};

/* The clock fixture posts a last shift and simulates an incidental write to
 * the receipt fields. The production clock must carry the signed terms over. */
uint8_t campaign_next(void)
{
    ++R.turn;
    if (R.crisis && R.clock && !--R.clock) R.ending=DEVOURED;
    R.act_cost=R.act_good=R.act_value=0;
    return OKAY;
}

static void card(uint8_t page,uint8_t ref,uint8_t tab)
{
    memset(&U,0,sizeof U);
    U.page=page;
    U.ref=ref;
    U.tab=tab;
}

static void inspect(void)
{
    assert(!U.invalid);
    assert(U.choices<=sizeof U.row);
    ++cards;
    for (uint8_t i=0;i<U.choices;++i) {
        uint8_t y=U.row[i];
        assert(y>0 && y<17u && U.style[y]==4u && U.line[y][0]);
        assert(!i || y>U.row[i-1u]);
    }
    for (uint8_t y=0;y<18;++y) {
        const char *line=U.line[y];
        if (!line[0]) continue;
        unsigned width=measure(line);
        unsigned limit=U.style[y]==4u ? 138u : 150u;
        if (width>limit) fprintf(stderr,"Appeal %u row %u is %u/%u px [%s]\n",
                                 U.ref,y,width,limit,line);
        assert(width<=limit);
        if (width>widest) widest=width;
        memset(v.line,0,sizeof v.line);
        v.invalid=0;
        print(U.style[y]==4u ? 14u : 5u,line,3u);
        assert(!v.invalid);
        ++rows;
    }
}

static void selection(uint8_t y,uint8_t op,uint8_t ref)
{
    for (uint8_t i=0;i<U.choices;++i) {
        if (U.row[i]!=y) continue;
        assert(U.opcode[i]==op && U.param[i]==ref);
        return;
    }
    assert(!"expected selectable row");
}

static void no_orders(void)
{
    for (uint8_t i=0;i<U.choices;++i) {
        assert(U.opcode[i]!=OP_ACCEPT);
        assert(U.opcode[i]!=OP_REVIEW+ACT_CURATE);
    }
}

static void reset(uint8_t place)
{
    memset(&R,0,sizeof R);
    R.ready=1;
    R.where=place;
    R.cash=50;
    memset(HRS.standing,50,sizeof HRS.standing);
    memset(R.dynasty,3,sizeof R.dynasty);
    memset(R.inventory,3,sizeof R.inventory);
    R.act_cost=37;
    R.act_good=SEAL;
    R.act_value=19;
    HRS.quarter=2;
}

static void open_file(const Expected *rules,uint8_t prev)
{
    HRS.cases[rules->parent]=CASE_CLOSED+prev;
    assert(hours_award(rules->parent,prev));
    HRS.cases[rules->support]=1;
}

static void refusals(uint8_t expected_reason,uint8_t arg)
{
    Realm before=R;
    card(PG_HOURS_REVIEW,NONE,0);
    assert(hours_appeal_review(arg)==expected_reason);
    inspect();
    assert(hours_appeal_order(arg)==expected_reason);
    assert(!memcmp(&R,&before,sizeof R));
    ++denied;
}

static void sealed(uint8_t id,uint8_t place,uint8_t prev)
{
    const Expected *rules=&expected[id];
    uint8_t arg=id+prev*HOURS_APPEALS;
    reset(place);
    for (uint8_t tab=0;tab<2;++tab) {
        card(PG_APPEAL,id,tab);
        hours_page_appeal();
        assert(!strcmp(U.line[1],"Sealed hearing"));
        for (uint8_t y=0;y<18u;++y) assert(!strstr(U.line[y],rules->title));
        no_orders();
        selection(10,PG_CASE,rules->parent);
        selection(15,OP_ATLAS,place);
        inspect();
    }
    refusals(NEED_BOOKS,arg);
    open_file(rules,prev);
    HRS.cases[rules->support]=0;
    card(PG_APPEAL,id,0);
    hours_page_appeal();
    assert(!strcmp(U.line[1],"Sealed hearing"));
    selection(10,PG_CASE,rules->parent);
    selection(13,PG_CASE,rules->support);
    no_orders();
    inspect();
    refusals(NEED_BOOKS,arg);
    HRS.cases[rules->support]=6;
    refusals(NEED_BOOKS,arg);
    HRS.cases[rules->support]=1;
    HRS.cases[rules->parent]=CASE_FIRST_VERDICT;
    refusals(NEED_BOOKS,arg);
    HRS.cases[rules->parent]=6;
    refusals(NEED_BOOKS,arg);
    HRS.cases[rules->parent]=CASE_CLOSED+prev;
    HRS.relic[rules->parent>>3]=0;
    refusals(NEED_BOOKS,arg);
    card(PG_HOURS_RECEIPT,id,0);
    hours_appeal_receipt(arg);
    assert(!U.line[3][0] && !U.choices);

    reset(place);
    HRS.acclaim=1u<<id;
    assert(!hours_appeals_sane());
    HRS.duties=HRS.acclaim;
    assert(!hours_appeals_sane());
    open_file(rules,prev);
    assert(hours_appeals_sane());
    HRS.cases[rules->support]=0;
    assert(!hours_appeals_sane());
}

static void has_terms(uint8_t fee_row,uint8_t award_row,uint8_t standing_row,
                      const Expected *rule,uint8_t prev,uint8_t action)
{
    char fee[6], award[8];
    snprintf(fee,sizeof fee,"$%u",(unsigned)rule->fees[action][prev]);
    snprintf(award,sizeof award,"%u %c",(unsigned)rule->amount[action],
             WARE_MARK+rule->good[action]);
    assert(strstr(U.line[fee_row],fee));
    assert(strstr(U.line[award_row],award));
    uint8_t favoured=action ? rule->rival : rule->petitioner;
    uint8_t opposed=action ? rule->petitioner : rule->rival;
    assert(strstr(U.line[standing_row],bodies[favoured]));
    assert(strstr(U.line[standing_row+1u],bodies[opposed]));
    selection(fee_row,PG_MANUAL,HI_CASES);
    selection(award_row,PG_MANUAL,HI_GOOD_BASE+rule->good[action]);
    selection(standing_row,PG_MANUAL,HI_STANDING);
    selection(standing_row+1u,PG_MANUAL,HI_STANDING);
}

static void restores(const Expected *rule,uint8_t id,uint8_t arg,uint8_t prev,
                     uint8_t uphold,char testimony[4][40])
{
    /* Clear program RAM and restore the Realm bytes. The cartridge
     * journey exercises the actual v7 journal separately. */
    uint8_t bytes[sizeof R];
    memcpy(bytes,&R,sizeof bytes);
    memset(&R,0,sizeof R);
    memcpy(&R,bytes,sizeof bytes);
    assert(hours_appeals_sane() && hours_relic_sane());
    card(PG_APPEAL,id,0);
    hours_page_appeal();
    for (uint8_t line=0;line<4;++line) assert(!strcmp(U.line[5u+line],testimony[line]));
    inspect();
    card(PG_APPEAL,id,1);
    hours_page_appeal();
    assert(!strcmp(U.line[4],uphold ? "Sentence upheld" : "Sentence commuted"));
    has_terms(8,9,12,rule,prev,uphold);
    no_orders();
    inspect();
    refusals(ALREADY,arg);
    refusals(ALREADY,arg^HOURS_APPEALS);
}

static void complete(uint8_t id,uint8_t prev,uint8_t uphold,
                     char testimony[4][40],char outcome[2][40])
{
    const Expected *rule=&expected[id];
    uint8_t place=id<4u ? CITY : PEAK;
    uint8_t arg=id|(uphold<<3);
    uint8_t fee=rule->fees[uphold][prev];
    uint8_t good=rule->good[uphold], amount=rule->amount[uphold];
    uint8_t favoured=uphold ? rule->rival : rule->petitioner;
    uint8_t opposed=uphold ? rule->petitioner : rule->rival;
    reset(place);
    open_file(rule,prev);
    Realm before=R;

    card(PG_APPEAL,id,0);
    hours_page_appeal();
    assert(!strcmp(U.line[1],rule->title) && !strcmp(U.line[2],rule->venue));
    memcpy(testimony,&U.line[5],4u*sizeof U.line[0]);
    selection(11,PG_CASE,rule->parent);
    selection(13,PG_CASE,rule->support);
    inspect();
    card(PG_APPEAL,id,1);
    hours_page_appeal();
    selection(10,OP_REVIEW+ACT_CURATE,id);
    selection(11,OP_REVIEW+ACT_CURATE,id|HOURS_APPEALS);
    inspect();
    card(PG_HOURS_REVIEW,id,0);
    assert(hours_appeal_review(arg)==OKAY);
    has_terms(7,10,8,rule,prev,uphold);
    char leading[10], falling[10];
    snprintf(leading,sizeof leading,"50 > %u",(unsigned)(50u+rule->gain[uphold]));
    snprintf(falling,sizeof falling,"50 > %u",(unsigned)(50u-rule->loss[uphold]));
    assert(strstr(U.line[8],leading) && strstr(U.line[9],falling));
    memcpy(outcome,&U.line[5],2u*sizeof U.line[0]);
    assert(!memcmp(&R,&before,sizeof R));
    inspect();

    R.where=place==CITY ? PEAK : CITY;
    refusals(BAD_SITE,arg);
    R.where=place;
    R.travelling=1;
    refusals(BAD_SITE,arg);
    R.travelling=0;
    R.ready=0;
    refusals(CLOSED,arg);
    R.ready=1;
    R.looking=1;
    refusals(CLOSED,arg);
    R.looking=0;
    R.route=1;
    refusals(CLOSED,arg);
    R.route=0;
    R.ending=DEVOURED;
    refusals(CLOSED,arg);
    R.ending=UNFINISHED;
    R.cash=fee-1u;
    refusals(SHORT_CASH,arg);
    R.cash=fee;
    R.inventory[good]=100u-amount;
    refusals(FULL,arg);

    R.inventory[good]=99u-amount;
    HRS.standing[favoured]=100;
    HRS.standing[opposed]=100;
    for (uint8_t dynasty=0;dynasty<8u;++dynasty) {
        memset(R.dynasty,dynasty,sizeof R.dynasty);
        card(PG_HOURS_REVIEW,id,0);
        assert(hours_appeal_review(arg)==OKAY);
        assert(strstr(U.line[8],"100 > 100"));
        inspect();
    }
    memset(R.dynasty,3,sizeof R.dynasty);
    HRS.standing[favoured]=99;
    HRS.standing[opposed]=1;
    card(PG_HOURS_REVIEW,id,0);
    assert(hours_appeal_review(arg)==OKAY);
    assert(strstr(U.line[8],"99 > 100"));
    assert(strstr(U.line[9],"1 > 0"));
    inspect();

    if (!prev) HRS.standing[favoured]=HRS.standing[opposed]=50;
    before=R;
    assert(hours_appeal_order(arg)==OKAY);
    assert(R.cash==0 && R.expenses==fee);
    assert(R.inventory[good]==99);
    assert(HRS.standing[favoured]==(prev ? 100u : 50u+rule->gain[uphold]));
    assert(HRS.standing[opposed]==(prev ? 0u : 50u-rule->loss[uphold]));
    assert((HRS.audience[favoured]>>HF_CAUSE_SHIFT)==HF_CAUSE_PETITION);
    assert((HRS.audience[opposed]>>HF_CAUSE_SHIFT)==HF_CAUSE_PETITION);
    assert(HRS.duties==1u<<id && HRS.acclaim==(uphold ? 1u<<id : 0u));
    assert(R.act_cost==fee && R.act_good==good && R.act_value==amount);
    assert(!memcmp(HRS.cases,before.hours.cases,sizeof HRS.cases));
    assert(!memcmp(HRS.relic,before.hours.relic,sizeof HRS.relic));
    assert(!memcmp(HRS.case_flags,before.hours.case_flags,sizeof HRS.case_flags));
    for (uint8_t faction=0;faction<HOURS_FACTIONS;++faction)
        if (faction!=favoured && faction!=opposed)
            assert(HRS.standing[faction]==before.hours.standing[faction]);
    for (uint8_t other=0;other<GOODS;++other)
        if (other!=good) assert(R.inventory[other]==before.inventory[other]);
    assert(HRS.quarter==2 && R.turn==0);

    HRS.quarter=3;
    R.crisis=R.clock=1;
    assert(hours_time(ACT_CURATE,arg)==1u);
    hours_spend_time(hours_time(ACT_CURATE,arg));
    assert(HRS.quarter==0 && R.turn==1 && R.ending==DEVOURED);
    assert(R.act_cost==fee && R.act_good==good && R.act_value==amount);
    card(PG_HOURS_RECEIPT,id,0);
    hours_appeal_receipt(arg);
    assert(!strcmp(U.line[4],uphold ? "Sentence upheld" : "Sentence commuted"));
    has_terms(8,9,12,rule,prev,uphold);
    selection(14,PG_APPEAL,id);
    inspect();
    card(PG_HOURS_RECEIPT,id,0);
    hours_appeal_receipt(arg^HOURS_APPEALS);
    assert(!U.line[3][0] && !U.choices);
    restores(rule,id,arg,prev,uphold,testimony);
    ++patterns;
}

static void register_tab(uint8_t tab)
{
    card(PG_APPEAL,NONE,tab);
    hours_page_appeal();
    assert(!strcmp(U.line[1],"Appeals Register"));
    for (uint8_t i=0;i<4;++i) {
        uint8_t id=tab*4u+i, y=3u+3u*i;
        selection(y,PG_APPEAL,id);
        assert(!strcmp(U.line[y+1u],expected[id].venue));
        uint8_t open=HRS.cases[expected[id].parent]>=CASE_CLOSED;
        assert(!strcmp(U.line[y],open ? expected[id].title : "Sealed hearing"));
    }
    selection(15,OP_ATLAS,tab ? PEAK : CITY);
    inspect();
}

int main(void)
{
    uint8_t petitions=0;
    uint32_t parents=0, supports=0;
    for (uint8_t id=0;id<HOURS_APPEALS;++id) {
        const Expected *rule=&expected[id];
        assert(!(parents&(1UL<<rule->parent)) && !(supports&(1UL<<rule->support)));
        parents|=1UL<<rule->parent;
        supports|=1UL<<rule->support;
        petitions|=1u<<rule->petitioner;
        assert(rule->parent/CASE_PER_CYCLE!=rule->support/CASE_PER_CYCLE);
        assert(hours_appeal_for(rule->parent)==id);
        assert(hours_appeal_chunks(id,0)==1 && hours_appeal_chunks(id,1)==1);
        char testimony[2][4][40], outcome[2][2][2][40];
        for (uint8_t prev=0;prev<2;++prev) {
            sealed(id,id<4u ? CITY : PEAK,prev);
            for (uint8_t uphold=0;uphold<2;++uphold)
                complete(id,prev,uphold,testimony[prev],outcome[prev][uphold]);
            assert(memcmp(outcome[prev][0],outcome[prev][1],sizeof outcome[0][0]));
        }
        assert(memcmp(testimony[0],testimony[1],sizeof testimony[0]));
        for (uint8_t uphold=0;uphold<2;++uphold)
            assert(memcmp(outcome[0][uphold],outcome[1][uphold],sizeof outcome[0][0]));
    }
    assert(petitions==255);
    for (uint8_t parent=0;parent<HOURS_CASES;++parent)
        if (!(parents&(1UL<<parent))) assert(hours_appeal_for(parent)==NONE);
    assert(hours_appeal_for(NONE)==NONE);

    reset(CITY);
    register_tab(0);
    register_tab(1);
    for (uint8_t id=0;id<HOURS_APPEALS;++id) open_file(&expected[id],0);
    register_tab(0);
    register_tab(1);
    for (unsigned bad=2u*HOURS_APPEALS;bad<=255;++bad) refusals(BAD_SITE,(uint8_t)bad);

    printf("%u orders, %u refused, %u cards, %u rows, maximum width %u px\n",
           patterns,denied,cards,rows,widest);
    return 0;
}
