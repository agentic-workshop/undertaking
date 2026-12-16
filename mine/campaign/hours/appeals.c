#include "type.h"
#include "appeals.h"
#include "cases.h"
#include "standing.h"

enum { INKWELL, ASHGATE, SURVEY_HOUSE, APPEAL_GROUP=4, STOCK_LIMIT=99 };

typedef struct {
    uint8_t fee[2], good, amount, rise, fall;
    const char *result[2][2];
} AppealOrder;

typedef struct {
    const char *title, *witness;
    uint8_t parent, evidence, venue, petitioner, rival;
    const char *testimony[2][4];
    AppealOrder order[2];
} Hearing;

#include "hearings.inc"

static const char *const venues[]={"Inkwell Gaol","Ashgate Gaol","Upper Survey House"};
static const char *const bodies[]={"Pit Union","Exchange Bank","Cinder Club","Ash Chapel"};
static const char *const choices[]={"Commute the sentence","Uphold the sentence"};
static const char *const orders[]={"Sentence commuted","Sentence upheld"};

static uint8_t bit(uint8_t id)
{
    return 1u<<id;
}

static uint8_t place_of(const Hearing *hearing)
{
    return hearing->venue==SURVEY_HOUSE ? PEAK : CITY;
}

static uint8_t verdict(const Hearing *hearing)
{
    return HRS.cases[hearing->parent]-CASE_CLOSED;
}

static uint8_t parent_closed(const Hearing *hearing)
{
    return verdict(hearing)<=1u && hours_relic(hearing->parent);
}

static uint8_t has_evidence(const Hearing *hearing)
{
    uint8_t stage=HRS.cases[hearing->evidence];
    return stage>=1u && stage<=CASE_LAST_VERDICT;
}

static uint8_t open_file(const Hearing *hearing)
{
    return parent_closed(hearing) && has_evidence(hearing);
}

static uint8_t allowed(uint8_t id,uint8_t uphold)
{
    const Hearing *hearing=&hearings[id];
    if (HRS.duties&bit(id)) return ALREADY;
    if (!R.ready || R.looking || R.ending || R.route) return CLOSED;
    if (!open_file(hearing)) return NEED_BOOKS;
    if (R.travelling || R.where!=place_of(hearing)) return BAD_SITE;
    const AppealOrder *order=&hearing->order[uphold];
    if (R.inventory[order->good]>STOCK_LIMIT-order->amount) return FULL;
    if (!campaign_enough(order->fee[verdict(hearing)])) return SHORT_CASH;
    return OKAY;
}

uint8_t hours_appeal_order(uint8_t arg) MINE_BANKED
{
    if (arg>=2u*HOURS_APPEALS) return BAD_SITE;
    uint8_t id=arg&(HOURS_APPEALS-1u), uphold=arg>>3;
    uint8_t check=allowed(id,uphold);
    if (check!=OKAY) return check;

    const Hearing *hearing=&hearings[id];
    const AppealOrder *order=&hearing->order[uphold];
    uint8_t fee=order->fee[verdict(hearing)];
    uint8_t favoured=uphold ? hearing->rival : hearing->petitioner;
    uint8_t opposed=uphold ? hearing->petitioner : hearing->rival;
    campaign_pay(fee);
    R.inventory[order->good]+=order->amount;
    hours_repute_for(favoured,order->rise,HF_CAUSE_PETITION);
    hours_repute_for(opposed,-(int8_t)order->fall,HF_CAUSE_PETITION);
    HRS.duties|=bit(id);
    if (uphold) HRS.acclaim|=bit(id);
    R.act_cost=fee;
    R.act_good=order->good;
    R.act_value=order->amount;
    return OKAY;
}

uint8_t hours_appeal_for(uint8_t parent) MINE_BANKED
{
    for (uint8_t id=0;id<HOURS_APPEALS;++id)
        if (hearings[id].parent==parent) return id;
    return NONE;
}

uint8_t hours_appeals_sane(void) MINE_BANKED
{
    if (HRS.acclaim&~HRS.duties) return 0;
    for (uint8_t id=0;id<HOURS_APPEALS;++id)
        if ((HRS.duties&bit(id)) && !open_file(&hearings[id])) return 0;
    return 1;
}

uint8_t hours_appeal_chunks(uint8_t ref,uint8_t tab) MINE_BANKED
{
    (void)ref;
    (void)tab;
    return 1;
}

static const char *faction(uint8_t id)
{
    return id<WARDS ? families[R.dynasty[id]] : bodies[id-WARDS];
}

static void name(uint8_t y,uint8_t id)
{
    add(y,faction(id));
    if (id<WARDS) {
        add(y," ");
        add(y,wards[id]);
    }
}

static void fee_line(uint8_t y,uint8_t fee,const char *label)
{
    option(y,PG_MANUAL,HI_CASES,label);
    money(y,fee);
}

static void award_line(uint8_t y,uint8_t good,uint8_t amount,const char *label)
{
    option(y,PG_MANUAL,HI_GOOD_BASE+good,label);
    num(y,amount);
    add(y," ");
    add(y,wares[good]);
}

static void effect(uint8_t y,uint8_t who,int8_t delta,uint8_t filed)
{
    option(y,PG_MANUAL,HI_STANDING,"[i] ");
    name(y,who);
    add(y," ");
    if (filed) {
        add(y,delta>0 ? "+" : "-");
        num(y,delta>0 ? delta : -delta);
    } else {
        num(y,hours_standing(who));
        add(y," > ");
        num(y,hours_relation_after(who,delta));
    }
}

static void effects(uint8_t y,const Hearing *hearing,uint8_t uphold,uint8_t filed)
{
    const AppealOrder *order=&hearing->order[uphold];
    uint8_t favoured=uphold ? hearing->rival : hearing->petitioner;
    uint8_t opposed=uphold ? hearing->petitioner : hearing->rival;
    effect(y,favoured,order->rise,filed);
    effect(y+1u,opposed,-(int8_t)order->fall,filed);
}

static void outcome(uint8_t y,const Hearing *hearing,uint8_t uphold)
{
    uint8_t earlier=verdict(hearing);
    row(y,hearing->order[uphold].result[earlier][0]);
    row(y+1u,hearing->order[uphold].result[earlier][1]);
}

static const char *reason(uint8_t check)
{
    switch (check) {
    case SHORT_CASH: return "The purse falls short.";
    case BAD_SITE: return "Travel to the hearing to sign.";
    case NEED_BOOKS: return "Earlier testimony required.";
    case FULL: return "Make room for the award.";
    case ALREADY: return "The order stands filed.";
    default: return "Signatures are closed.";
    }
}

static void atlas(uint8_t y,uint8_t place)
{
    option(y,OP_ATLAS,place,place==CITY ? "Find Saint Orra" : "Find Mount Orra");
}

static void register_page(void)
{
    uint8_t first=U.tab ? APPEAL_GROUP : 0;
    headline(1,"Appeals Register");
    for (uint8_t i=0;i<APPEAL_GROUP;++i) {
        uint8_t id=first+i, y=3u+i*3u;
        const Hearing *hearing=&hearings[id];
        uint8_t visible=open_file(hearing);
        option(y,PG_APPEAL,id,visible ? hearing->title : "Sealed hearing");
        if (!visible) { add(y," "); num(y,id+1u); }
        row(y+1u,venues[hearing->venue]);
        if (visible) {
            hint(y+2u,(HRS.duties&bit(id)) ? orders[!!(HRS.acclaim&bit(id))] : "Testimony admitted");
        } else hint(y+2u,parent_closed(hearing) ? "Supporting testimony due" : "First verdict due");
    }
    atlas(15,U.tab ? PEAK : CITY);
    option(16,PG_MANUAL,HI_CASES,"How appeals work");
}

static void link_file(uint8_t y,uint8_t id)
{
    option(y,PG_CASE,id,"");
    hours_case_text(id,CASE_TITLE,0,0,U.line[y]);
}

static void sealed(const Hearing *hearing)
{
    headline(1,"Sealed hearing");
    gold(2,venues[hearing->venue]);
    hint(5,parent_closed(hearing) ? "Hear the supporting witness." : "File the first verdict.");
    gold(9,"Principal file");
    link_file(10,hearing->parent);
    if (parent_closed(hearing)) {
        gold(12,"Supporting file");
        link_file(13,hearing->evidence);
    }
    atlas(15,place_of(hearing));
    option(16,PG_MANUAL,HI_CASES,"How appeals work");
}

static void witness(const Hearing *hearing)
{
    gold(4,hearing->witness);
    uint8_t earlier=verdict(hearing);
    for (uint8_t i=0;i<4u;++i) row(5u+i,hearing->testimony[earlier][i]);
    row(9,"Petition from ");
    add(9,faction(hearing->petitioner));
    gold(10,"Earlier verdict");
    link_file(11,hearing->parent);
    gold(12,"Supporting testimony");
    link_file(13,hearing->evidence);
    atlas(15,place_of(hearing));
    option(16,PG_MANUAL,HI_CASES,"How appeals work");
}

static void summary(uint8_t y,const Hearing *hearing,uint8_t uphold)
{
    const AppealOrder *order=&hearing->order[uphold];
    row(y,uphold ? "Uphold  " : "Commute  ");
    money(y,order->fee[verdict(hearing)]);
    add(y,"    Gain ");
    num(y,order->amount);
    add(y," ");
    add(y,wares[order->good]);
}

static void filed(uint8_t id,uint8_t uphold,uint8_t receipt)
{
    const Hearing *hearing=&hearings[id];
    const AppealOrder *order=&hearing->order[uphold];
    if (receipt) gold(3,hearing->title);
    gold(4,orders[uphold]);
    if (receipt) hint(5,venues[hearing->venue]);
    outcome(6,hearing,uphold);
    fee_line(8,receipt ? R.act_cost : order->fee[verdict(hearing)],"[i] Fee paid  ");
    award_line(9,receipt ? R.act_good : order->good,receipt ? R.act_value : order->amount,"[i] Received  ");
    gold(11,"Standing terms");
    effects(12,hearing,uphold,1);
    if (receipt) option(14,PG_APPEAL,id,"Return to the hearing");
    else option(15,PG_MANUAL,HI_CASES,"[i] The first verdict stands");
}

static void ruling(uint8_t id)
{
    const Hearing *hearing=&hearings[id];
    if (HRS.duties&bit(id)) {
        filed(id,!!(HRS.acclaim&bit(id)),0);
        return;
    }
    row(4,"Commute for ");
    add(4,faction(hearing->petitioner));
    row(5,"Uphold for ");
    add(5,faction(hearing->rival));
    summary(7,hearing,0);
    summary(8,hearing,1);
    review(10,ACT_CURATE,id,choices[0]);
    review(11,ACT_CURATE,id|HOURS_APPEALS,choices[1]);
    hint(12,"Read either order before signing.");
    option(13,PG_MANUAL,HI_CASES,"[i] Fees and verdicts");
    option(14,PG_MANUAL,HI_STANDING,"[i] Standing");
    if (R.travelling || R.where!=place_of(hearing)) atlas(16,place_of(hearing));
}

void hours_page_appeal(void) MINE_BANKED
{
    if (U.ref==NONE) {
        register_page();
        return;
    }
    if (U.ref>=HOURS_APPEALS) {
        headline(1,"No such hearing");
        return;
    }
    const Hearing *hearing=&hearings[U.ref];
    if (!open_file(hearing)) {
        sealed(hearing);
        return;
    }
    headline(1,hearing->title);
    gold(2,venues[hearing->venue]);
    if (U.tab) ruling(U.ref);
    else witness(hearing);
}

uint8_t hours_appeal_review(uint8_t arg) MINE_BANKED
{
    if (arg>=2u*HOURS_APPEALS) {
        gold(2,"No such order");
        return BAD_SITE;
    }
    uint8_t id=arg&(HOURS_APPEALS-1u), uphold=arg>>3;
    const Hearing *hearing=&hearings[id];
    if (!open_file(hearing)) {
        gold(2,"Sealed hearing");
        hint(4,"Earlier testimony required.");
        return NEED_BOOKS;
    }
    const AppealOrder *order=&hearing->order[uphold];
    uint8_t check=allowed(id,uphold);
    gold(2,hearing->title);
    row(3,choices[uphold]);
    hint(4,venues[hearing->venue]);
    outcome(5,hearing,uphold);
    fee_line(7,order->fee[verdict(hearing)],"[i] Fee  ");
    effects(8,hearing,uphold,0);
    award_line(10,order->good,order->amount,"[i] Receive  ");
    option(11,PG_MANUAL,HI_CASES,"[i] The first verdict stands");
    if (check!=OKAY) gold(13,reason(check));
    else hint(13,"One final order per hearing.");
    return check;
}

void hours_appeal_receipt(uint8_t arg) MINE_BANKED
{
    if (arg>=2u*HOURS_APPEALS || R.act_good>=GOODS) return;
    uint8_t id=arg&(HOURS_APPEALS-1u), uphold=arg>>3;
    if ((HRS.duties&bit(id)) && !!(HRS.acclaim&bit(id))==uphold &&
        open_file(&hearings[id])) filed(id,uphold,1);
}
