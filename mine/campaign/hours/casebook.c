#include "type.h"
#include "cases.h"
#include "appeals.h"
#include "research.h"
#include "standing.h"

static const char *const cycle_names[CASE_CYCLES]={"Bell","Stag","Moth","Petitions"};
static const char *const case_stages[]={
    "Rumour", "First testimony", "Evidence taken", "Verdict due",
    "First verdict filed", "Second verdict filed"
};
static const char *const bodies[]={"Pit Union","Exchange Bank","Cinder Club","Ash Chapel"};

static const char *faction(uint8_t id)
{
    return id<WARDS ? families[R.dynasty[id]] : bodies[id-WARDS];
}

void hours_case_caption(uint8_t y) MINE_BANKED
{
    row(y,"");
    for (uint8_t i=0;i<CASE_CYCLES;++i) {
        if (i) add(y,"  ");
        if (i==U.tab) add(y,"[");
        add(y,cycle_names[i]);
        if (i==U.tab) add(y,"]");
    }
}

static void copy(uint8_t y,uint8_t id,uint8_t field,uint8_t step)
{
    for (uint8_t i=0;i<CASE_COPY_LINES;++i)
        hours_case_text(id,field,step,i,U.line[y+i]);
}

static void document(uint8_t y,uint8_t id,uint8_t field,uint8_t step)
{
    hours_case_text(id,field,step,0,U.line[y]);
}

static void action(uint8_t y,uint8_t id,uint8_t step)
{
    review(y,ACT_CASE,HOURS_CASE_ARG(id,step),"");
    document(y,id,CASE_LABEL,step);
}

static void stage(uint8_t y,uint8_t state)
{
    hint(y,state<=CASE_LAST_VERDICT ? case_stages[state] : "Unreadable file");
}

static void record_book(void)
{
    headline(1,"The Casebook");
    option(2,PG_APPEAL,NONE,"Court of Appeal");
    uint8_t first=U.tab*CASE_PER_CYCLE;
    for (uint8_t i=0;i<CASE_PER_CYCLE;++i) {
        uint8_t id=first+i,y=3u+i*2u;
        option(y,PG_CASE,id,"");
        document(y,id,CASE_TITLE,0);
        stage(y+1u,HRS.cases[id]);
    }
    option(15,PG_MANUAL,HI_CASES,"How cases work");
    option(16,PG_TREASURY,0,"Treasury of heirlooms");
}

static void invoice(uint8_t y,const HoursCaseRule *rule,uint8_t price)
{
    row(y,"Due  "); money(y,price);
    if (rule->amount) {
        add(y,"  and "); num(y,rule->amount);
        add(y," "); add(y,wares[rule->good]);
    }
}

static void grounds(uint8_t y,const HoursCaseRule *rule)
{
    char patent[CASE_TEXT_BYTES];
    switch (rule->world) {
    case CASE_OWNED:
        row(y,"Hold title to "); add(y,site(rule->evidence)); break;
    case CASE_TECH:
        hours_research_name(rule->evidence,patent);
        row(y,"Patent required  "); add(y,patent); break;
    case CASE_VOTES:
        caption(y,"Ward votes required  ",rule->evidence); break;
    case CASE_CHARTER:
        row(y,"A signed holding charter"); break;
    case CASE_CHAPEL:
        caption(y,"Chapel offerings required  ",rule->evidence); break;
    case CASE_PITS:
        caption(y,"Mine titles required  ",rule->evidence); break;
    case CASE_ROUTE:
        row(y,"Rail or freight service"); break;
    }
}

static void conditions(uint8_t y,const HoursCaseRule *rule)
{
    grounds(y,rule);
    if (rule->link!=NONE) {
        caption(y+1u,"File ",rule->link+1u);
        add(y+1u,"  ");
        add(y+1u,rule->minimum==CASE_CLOSED ? "Any verdict filed" : case_stages[rule->minimum]);
    }
    if (rule->faction!=NONE) {
        row(y+2u,faction(rule->faction));
        add(y+2u," standing "); num(y+2u,hours_standing(rule->faction));
        add(y+2u,"/"); num(y+2u,rule->standing);
    }
}

static void prospects(uint8_t y,const HoursCaseRule *rule,uint8_t signed_order)
{
    uint8_t first=rule->change[1] && rule->patron[1]>rule->patron[0];
    for (uint8_t n=0;n<2;++n) {
        uint8_t i=first^n;
        if (!rule->change[i]) continue;
        uint8_t who=rule->patron[i];
        uint8_t standing=hours_standing(who);
        uint8_t after=signed_order ? standing : hours_relation_after(who,rule->change[i]);
        uint8_t allied=signed_order ? hours_alliance_before(who) : standing>=HF_ALLIED_AT;
        row(y,faction(who)); add(y,"  ");
        if (!signed_order) { num(y,standing); add(y," to "); }
        num(y,after);
        if (allied!=(after>=HF_ALLIED_AT)) add(y,allied ? "  Ally lost" : "  Ally gained");
        ++y;
    }
}

static const char *availability(uint8_t reason)
{
    switch (reason) {
    case OKAY: return "Ready to sign";
    case SHORT_CASH: return "The purse falls short";
    case BAD_SITE: return "Travel here to sign";
    case NEED_BOOKS: return "Earlier evidence required";
    case NEED_GOODS: return "Evidence missing from stores";
    case INSUFFICIENT: return "Standing falls short";
    case NOT_READY: return "The deed needs further proof";
    case ALREADY: return "This evidence has been filed";
    default: return "Signing is closed";
    }
}

static void terms(uint8_t y,uint8_t id,uint8_t step,HoursCaseRule *rule)
{
    hours_case_rule(id,step,rule);
    copy(y,id,CASE_BRIEF,step);
    row(y+3u,"At  "); add(y+3u,place(rule->at));
    invoice(y+4u,rule,hours_case_price(rule));
    conditions(y+5u,rule);
    prospects(y+8u,rule,0);
}

static void heirloom(uint8_t y,uint8_t id,uint8_t awarded)
{
    option(y,PG_MANUAL,HI_RELIC_BASE+id,"[i] Heirloom");
    document(y+1u,id,CASE_RELIC,0);
    if (awarded) option(y+2u,PG_RELIC,id,"Inspect this heirloom");
}

static void dossier(uint8_t id,uint8_t progress)
{
    char name[CASE_TEXT_BYTES];
    hours_case_text(id,CASE_TITLE,0,0,name);
    headline(0,name);
    stage(1,progress);
    if (progress>=CASE_CLOSED) {
        uint8_t signed_step=progress-1u;
        document(3,id,CASE_LABEL,signed_step);
        copy(5,id,CASE_RESULT,signed_step);
        heirloom(9,id,hours_relic(id));
        uint8_t appeal=hours_appeal_for(id);
        if (appeal!=NONE)
            option(13,PG_APPEAL,appeal,(HRS.duties&(1u<<appeal)) ?
                "Read the appeal ruling" : "Read the witness appeal");
        option(15,PG_MANUAL,HI_CASES,"How cases work");
        return;
    }
    if (progress<CASE_FIRST_VERDICT) {
        HoursCaseRule next;
        hours_case_rule(id,progress,&next);
        document(3,id,CASE_LABEL,progress);
        if (next.at==R.where) {
            /* Keep the arrival visible above the first action, even
             * when the journey started in a refused testimony review. */
            gold(1,"Here   "); add(1,place(next.at));
            stage(4,progress);
        } else { row(4,"At "); add(4,place(next.at)); }
        if (next.at<PLACES && next.at!=R.where) {
            option(15,PG_RIDE,R.posts[next.at],"Route to ");
            add(15,place(next.at));
        }
        conditions(5,&next);
    } else hint(3,"Review either verdict below.");
    copy(8,id,CASE_RUMOR,0);
    hours_case_text(id,CASE_RIVAL,0,0,name);
    row(11,"Party "); add(11,name);
    heirloom(12,id,0);
    if (progress<CASE_FIRST_VERDICT) action(14,id,progress);
    else {
        action(14,id,CASE_FIRST_VERDICT);
        action(15,id,CASE_FIRST_VERDICT+1u);
    }
    option(16,PG_MANUAL,HI_CASES,"How cases work");
}

static void deposition(uint8_t id,uint8_t step)
{
    HoursCaseRule rule;
    document(0,id,CASE_TITLE,0);
    U.style[0]=3;
    document(1,id,CASE_LABEL,step);
    terms(3,id,step,&rule);
    uint8_t price=hours_case_price(&rule);
    if (price<rule.cash) {
        hint(2,"Evidence reduces fee by ");
        money(2,rule.cash-price);
    }
    hint(13,availability(hours_case_check(HOURS_CASE_ARG(id,step))));
    if (rule.link!=NONE) option(14,PG_CASE,rule.link,"Open the earlier file");
    action(15,id,step);
    option(16,PG_MANUAL,HI_CASES,"How cases work");
}

void hours_page_cases(void) MINE_BANKED
{
    if (U.page==PG_CASES) {
        record_book();
        return;
    }
    uint8_t id=U.ref;
    if (id>=HOURS_CASES) {
        headline(0,"No such file");
        return;
    }
    uint8_t progress=HRS.cases[id];
    if (!U.leaf || progress>=CASE_CLOSED) dossier(id,progress);
    else deposition(id,progress==CASE_FIRST_VERDICT ? progress+U.leaf-1u : progress);
}

void hours_case_review(uint8_t code,uint8_t arg) MINE_BANKED
{
    HoursCaseRule rule;
    uint8_t id=arg&31u,step=arg>>5;
    if (code!=ACT_CASE || id>=HOURS_CASES || step>=CASE_STEPS) {
        row(4,"No such order");
        return;
    }
    document(2,id,CASE_LABEL,step);
    terms(4,id,step,&rule);
    uint8_t why=hours_case_check(arg);
    if (why==BAD_SITE && rule.at<PLACES && rule.at!=R.where) {
        option(14,PG_RIDE,R.posts[rule.at],"Route to ");
        add(14,place(rule.at));
    }
    else if (why==NEED_GOODS && rule.amount && rule.good<GOODS) {
        /* The Exchange counter checks location, price and stock. This
         * is a read-only link until the player signs a separate lot. */
        option(14,PG_GOOD,rule.good,"Find "); add(14,wares[rule.good]);
        add(14," at Exchange");
        gold(15,"Missing from your stores");
    } else if (why!=OKAY) gold(14,availability(why));
    else if (!rule.change[0]) hint(13,availability(why));
}

void hours_case_receipt(uint8_t arg) MINE_BANKED
{
    uint8_t id=arg&31u,step=arg>>5;
    if (id>=HOURS_CASES || step>=CASE_STEPS) return;
    document(4,id,CASE_LABEL,step);
    if (step>=CASE_FIRST_VERDICT) {
        HoursCaseRule rule;
        hours_case_rule(id,step,&rule);
        copy(6,id,CASE_RESULT,step);
        prospects(9,&rule,1);
        heirloom(11,id,1);
        option(14,PG_CASE,id,"Return to the file");
        uint8_t appeal=hours_appeal_for(id);
        if (appeal!=NONE)
            option(15,PG_APPEAL,appeal,(HRS.duties&(1u<<appeal)) ?
                "Read the appeal ruling" : "Read the witness appeal");
    } else {
        stage(6,HRS.cases[id]);
        option(7,PG_CASE,id,"Return to the file");
    }
}
