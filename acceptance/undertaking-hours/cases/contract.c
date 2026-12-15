/* Casebook host fixture. Build and run with check.sh from this directory. */
#include "album.h"
#include "cases.h"
#include "rail.h"
#include "standing.h"
#include "face.h"
#define HOUSE_LETTERPRESS_MARKS
#include "marks.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

Realm realm;
Album album;

static unsigned successful, refused, rendered, aid_hits, archives_hits;

static uint8_t present(uint8_t at)
{
    R.where=at;
    R.home=R.posts[at];
    return at;
}

static void prepare(void)
{
    memset(&R,0,sizeof R);
    R.ready=1;
    R.cash=600;
    R.chartered=5;
    for (uint8_t i=0;i<PLACES;++i) R.posts[i]=i;
    for (uint8_t i=0;i<GOODS;++i) R.inventory[i]=32;
    for (uint8_t i=0;i<HOURS_FACTIONS;++i) HRS.standing[i]=50;
    for (uint8_t i=0;i<TITLES;++i) {
        R.site[i].owned=1;
        R.site[i].rank=1;
    }
    for (uint8_t i=0;i<WARDS;++i) {
        R.votes[i]=3;
        R.dynasty[i]=i;
    }
    R.trial_chapel=2;
    R.rail_data[STATIONS/2u]=1;
    HRS.science[HX_ARCHIVES]=2;
    HRS.science[HX_DRAINAGE]=1;
}

static unsigned width(const unsigned char *s)
{
    unsigned total=0;
    while (*s) {
        uint8_t code=*s++;
        if (code=='[' && s[0]=='i' && s[1]==']') {
            s+=2;
            code=INFO_MARK;
        } else if (code=='[') code=OPEN_MARK;
        else if (code==']') code=CLOSE_MARK;
        if (code>=WARE_MARK && code<=CLOSE_MARK) total+=mark_advance[code-WARE_MARK];
        else {
            assert(code>=32 && code<32+sizeof advance);
            total+=advance[code-32];
        }
    }
    return total ? total-1u : 0;
}

static void lines(uint8_t scrolling)
{
    assert(!U.invalid && U.choices<=12);
    for (uint8_t y=0;y<18;++y) {
        unsigned edge=scrolling && y>0 && y<17 ? 151u : 159u;
        unsigned inset=U.style[y]==4 ? 14u : U.style[y]==3 || y==17 ? 0u : 5u;
        assert(strlen(U.line[y])<=39);
        unsigned span=width((const unsigned char *)U.line[y]);
        if (span+inset>edge) {
            fprintf(stderr,"page=%u file=%u leaf=%u row=%u columns=%u limit=%u %s\n",
                U.page,U.ref,U.leaf,y,span+inset,edge,U.line[y]);
            assert(span+inset<=edge);
        }
    }
    for (uint8_t i=0;i<U.choices;++i) {
        assert(U.row[i]<17 && U.style[U.row[i]]==4);
        assert(U.line[U.row[i]][0]);
        if (i) assert(U.row[i-1]<U.row[i]);
    }
    ++rendered;
}

static void page(uint8_t type,uint8_t ref,uint8_t tab,uint8_t leaf)
{
    memset(&U,0,sizeof U);
    U.page=type; U.ref=ref; U.tab=tab; U.leaf=leaf;
    Realm snapshot=R;
    hours_page_cases();
    if (type==PG_CASES) hours_case_caption(0);
    lines(type==PG_CASE && HRS.cases[ref]<CASE_CLOSED);
    assert(!memcmp(&snapshot,&R,sizeof R));
}

static void reject(uint8_t order,uint8_t why)
{
    Realm snapshot=R;
    assert(hours_case_check(order)==why);
    assert(hours_case_order(order)==why);
    assert(!memcmp(&snapshot,&R,sizeof R));
    ++refused;
}

static void resources(uint8_t arg,const HoursCaseRule *r)
{
    R.travelling=1;
    reject(arg,BAD_SITE);
    R.travelling=0;
    present((r->at+1u)%PLACES);
    reject(arg,BAD_SITE);
    present(r->at);

    Realm snapshot=R;
    switch (r->world) {
    case CASE_FREE: break;
    case CASE_OWNED:
        R.site[r->evidence].owned=0;
        reject(arg,NOT_READY);
        break;
    case CASE_TECH:
        HRS.science[r->evidence]=0;
        reject(arg,NOT_READY);
        break;
    case CASE_VOTES:
        memset(R.votes,0,sizeof R.votes);
        reject(arg,NOT_READY);
        break;
    case CASE_CHARTER:
        R.chartered=0;
        reject(arg,NOT_READY);
        break;
    case CASE_CHAPEL:
        R.trial_chapel=0;
        reject(arg,NOT_READY);
        break;
    case CASE_PITS:
        for (uint8_t i=0;i<PITS;++i) R.site[i].owned=0;
        reject(arg,NOT_READY);
        break;
    case CASE_ROUTE:
        memset(R.rail_data,0,sizeof R.rail_data);
        memset(R.freight,0,sizeof R.freight);
        reject(arg,NOT_READY);
        break;
    default: assert(0);
    }
    R=snapshot;

    if (r->link!=NONE) {
        HRS.cases[r->link]=r->minimum-1u;
        reject(arg,NEED_BOOKS);
        R=snapshot;
    }
    if (r->faction!=NONE) {
        HRS.standing[r->faction]=r->standing-1u;
        reject(arg,INSUFFICIENT);
        R=snapshot;
    }
    if (r->amount) {
        R.inventory[r->good]=r->amount-1u;
        reject(arg,NEED_GOODS);
        R=snapshot;
    }
    R.cash=hours_case_price(r)-1u;
    reject(arg,SHORT_CASH);
    R=snapshot;
}

static void act(uint8_t id,uint8_t step)
{
    uint8_t arg=HOURS_CASE_ARG(id,step);
    HoursCaseRule rule;
    hours_case_rule(id,step,&rule);
    present(rule.at);

    page(PG_CASE,id,0,0);
    page(PG_CASE,id,0,step>=CASE_FIRST_VERDICT ? step-CASE_FIRST_VERDICT+1u : 1u);
    memset(&U,0,sizeof U);
    Realm snapshot=R;
    hours_case_review(ACT_CASE,arg);
    lines(0);
    assert(!memcmp(&R,&snapshot,sizeof R));

    resources(arg,&rule);
    uint8_t price=hours_case_price(&rule);
    uint8_t discount=0;
    if (rule.archives) {
        discount=HRS.science[HX_ARCHIVES];
        ++archives_hits;
    }
    if (rule.aid!=NONE && HRS.cases[rule.aid]==rule.verdict) {
        discount+=rule.discount;
        ++aid_hits;
    }
    assert(price==(discount>=rule.cash ? 1u : (unsigned)(rule.cash-discount)));

    uint8_t expected[HOURS_FACTIONS];
    memcpy(expected,HRS.standing,sizeof expected);
    for (uint8_t i=0;i<2;++i)
        if (rule.change[i]) expected[rule.patron[i]]=hours_relation_after(rule.patron[i],rule.change[i]);
    assert(hours_case_check(arg)==OKAY);
    assert(hours_case_order(arg)==OKAY);
    assert(HRS.cases[id]==step+1u && !!hours_relic(id)==(step>=CASE_FIRST_VERDICT));
    assert(R.cash==snapshot.cash-price && R.expenses==snapshot.expenses+price && R.act_cost==price);
    assert(R.act_good==rule.good && R.act_value==rule.amount);
    for (uint8_t g=0;g<GOODS;++g)
        assert(R.inventory[g]==snapshot.inventory[g]-(rule.good==g ? rule.amount : 0));
    assert(!memcmp(expected,HRS.standing,sizeof expected));
    ++successful;
    reject(arg,ALREADY);

    if (step>=CASE_FIRST_VERDICT) {
        reject(HOURS_CASE_ARG(id,CASE_FIRST_VERDICT+(step==CASE_FIRST_VERDICT)),ALREADY);
        page(PG_CASE,id,0,0);
        memset(&U,0,sizeof U);
        hours_case_receipt(arg);
        lines(0);
        assert(U.param[0]==HI_RELIC_BASE+id && U.param[1]==id);
    } else if (step+1u<CASE_FIRST_VERDICT) {
        reject(HOURS_CASE_ARG(id,step+2u),NEED_BOOKS);
    }
}

int main(void)
{
    for (uint8_t path=0;path<2;++path) {
        prepare();
        for (uint8_t tab=0;tab<CASE_CYCLES;++tab) page(PG_CASES,0,tab,0);
        for (uint8_t id=0;id<HOURS_CASES;++id) {
            for (uint8_t step=0;step<CASE_STAGES;++step) act(id,step);
            act(id,CASE_FIRST_VERDICT+path);
        }
        for (uint8_t id=0;id<HOURS_CASES;++id)
            assert(HRS.cases[id]==CASE_CLOSED+path && hours_relic(id));
        for (uint8_t tab=0;tab<CASE_CYCLES;++tab) page(PG_CASES,0,tab,0);
    }
    reject(HOURS_CASE_ARG(24,0),BAD_SITE);
    reject(HOURS_CASE_ARG(0,5),BAD_SITE);
    printf("Case files: %u commitments, %u rejected without mutation, %u LCD cards\n",
        successful,refused,rendered);
    printf("Discounts exercised: %u verdict links, %u Archives terms\n",aid_hits,archives_hits);
    return 0;
}
