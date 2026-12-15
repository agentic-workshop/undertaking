#include "type.h"
#include "leaders.h"
#include "loyalty.h"

static const char *const orders[HCT_COUNT]={
    "Crisis command","Double entry","Crew stewardship",
    "Commendation","Independent audit"
};
static const char *const effects[HCT_COUNT]={
    "+1 command authority.",
    "Resist 2 corruption per shift.",
    "+1 loyalty on sound shifts.",
    "Gain up to 20 loyalty.",
    "Remove up to 24 corruption."
};

static void name_line(uint8_t y,uint8_t slot)
{
    char name[HOURS_NAME_LENGTH];
    hours_name(slot,name);
    gold(y,name);
}

static void change(uint8_t y,const char *label,uint8_t before,uint8_t after)
{
    row(y,label);
    num(y,before);
    add(y," to ");
    num(y,after);
}

void hours_page_training(void) MINE_BANKED
{
    uint8_t slot=U.ref;
    headline(1,"Service record");
    if (slot>=STAFF || !R.officer[slot].hired) {
        row(4,"No officer holds this seat.");
        return;
    }
    name_line(3,slot);
    if (R.officer[slot].dead==DEAD) {
        hint(4,"Officer unavailable for orders.");
        return;
    }
    const HoursLeader *leader=&HRS.leader[slot];
    option(5,PG_MANUAL,HI_LOYALTY,"[i] Loyalty ");
    num(5,leader->loyalty);
    option(6,PG_MANUAL,HI_CORRUPTION,"[i] Corruption ");
    num(6,leader->corruption);
    int8_t effect=hours_loyalty_estimate(slot);
    option(7,PG_MANUAL,HI_AUTHORITY,"[i] Conduct effect ");
    add(7,effect<0 ? "-" : "+");
    num(7,effect<0 ? -effect : effect);
    option(9,PG_MANUAL,HI_TRAINING,"[i] Lessons and care");
    for (uint8_t kind=0;kind<HCT_COUNT;++kind) {
        uint8_t y=10u+kind;
        uint8_t arg=HOURS_TRAIN_ARG(slot,kind);
        HoursTrainingQuote quote;
        uint8_t result=hours_training_quote(arg,&quote);
        if (result==ALREADY) {
            row(y,orders[kind]);
            add(y,kind<HCT_PRAISE ? "  Learnt" : "  No need");
        } else {
            review(y,ACT_TRAIN,arg,orders[kind]);
            add(y,"  ");
            money(y,quote.cost);
        }
    }
}

void hours_training_review(uint8_t code,uint8_t arg) MINE_BANKED
{
    uint8_t slot=arg&15u,kind=arg>>4;
    if (code!=ACT_TRAIN || kind>=HCT_COUNT) return;
    HoursTrainingQuote quote;
    uint8_t result=hours_training_quote(arg,&quote);
    row(4,orders[kind]);
    if (result==NO_OFFICER) {
        hint(6,"Officer unavailable.");
        return;
    }
    name_line(5,slot);
    if (result==ALREADY) {
        hint(7,kind<HCT_PRAISE ? "Already learnt." : "No need for this order.");
        return;
    }
    if (result==CLOSED) {
        hint(7,"The House cannot sign now.");
        return;
    }
    row(7,"House pays ");
    money(7,quote.cost);
    row(8,effects[kind]);
    const HoursLeader *leader=&HRS.leader[slot];
    if (kind>=HCT_PRAISE) hint(9,"On signing");
    if (kind==HCT_PRAISE) {
        change(10,"Loyalty ",leader->loyalty,quote.loyalty);
    } else if (kind==HCT_AUDIT) {
        change(10,"Corruption ",leader->corruption,quote.corruption);
        change(11,"Loyalty ",leader->loyalty,quote.loyalty);
    } else {
        hint(10,"The lesson travels with them.");
    }
    if (result==SHORT_CASH) hint(13,"House cash is too low.");
}

void hours_training_receipt(uint8_t code,uint8_t arg) MINE_BANKED
{
    uint8_t slot=arg&15u,kind=arg>>4;
    if (code!=ACT_TRAIN || kind>=HCT_COUNT || slot>=STAFF) return;
    row(4,orders[kind]);
    name_line(5,slot);
    row(7,"House paid ");
    money(7,R.act_cost);
    if (kind==HCT_PRAISE) caption(9,"Loyalty restored ",R.act_value);
    else if (kind==HCT_AUDIT) caption(9,"Corruption removed ",R.act_value);
    else row(9,"Lesson learnt.");
    caption(11,"Current loyalty ",HRS.leader[slot].loyalty);
    caption(12,"Current corruption ",HRS.leader[slot].corruption);
}
