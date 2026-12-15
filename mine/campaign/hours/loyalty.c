#include "loyalty.h"
#include "leaders.h"
#include "talents.h"

static const uint8_t fees[HCT_COUNT]={22,18,16,8,10};

static uint8_t living(uint8_t slot)
{
    return slot<STAFF && R.officer[slot].hired && R.officer[slot].dead==ALIVE;
}

static uint8_t on_record(uint8_t slot)
{
    return slot<STAFF && R.officer[slot].hired && R.officer[slot].dead!=DEAD;
}

static uint8_t adjust(uint8_t value,int8_t delta)
{
    int16_t next=(int16_t)value+delta;
    if (next<0) return 0;
    return next>100 ? 100u : (uint8_t)next;
}

static uint8_t trust(const HoursLeader *leader)
{
    return (leader->loyalty>=75u)+((leader->training&(1u<<HCT_COMMAND))!=0);
}

uint8_t hours_loyalty_bonus(uint8_t slot) MINE_BANKED
{
    return living(slot) ? trust(&HRS.leader[slot]) : 0;
}

static int8_t conduct_effect(const HoursLeader *leader)
{
    int8_t effect=(int8_t)trust(leader);
    if (leader->loyalty<35u) --effect;
    if (leader->corruption>=35u) --effect;
    if (leader->corruption>=70u) --effect;
    return effect;
}

int8_t hours_loyalty_effect(uint8_t slot) MINE_BANKED
{
    return living(slot) ? conduct_effect(&HRS.leader[slot]) : 0;
}

int8_t hours_loyalty_estimate(uint8_t slot) MINE_BANKED
{
    return on_record(slot) ? conduct_effect(&HRS.leader[slot]) : 0;
}

void hours_loyalty_promote(uint8_t slot) MINE_BANKED
{
    if (living(slot)) {
        HoursLeader *leader=&HRS.leader[slot];
        leader->loyalty=adjust(leader->loyalty,8);
    }
}

/* Only a live commission or office is service. An officer can hold both,
 * so use the working post first and settle conduct once per shift. */
static uint8_t serves_house(uint8_t slot)
{
    for (uint8_t office=0;office<HOURS_POSTS;++office)
        if (hours_office(office)==slot+1u) return 1;
    return 0;
}

void hours_loyalty_shift(void) MINE_BANKED
{
    if (!R.ready || R.ending) return;
    uint8_t discipline=hours_level(HX_DISCIPLINE);
    uint8_t arrears=R.debt && (!R.deadline || !R.cash);
    for (uint8_t slot=0;slot<STAFF;++slot) {
        if (!living(slot)) continue;
        HoursLeader *leader=&HRS.leader[slot];
        uint8_t at=hours_appointment(slot);
        const Holding *post=at<TITLES && R.site[at].owned ? &R.site[at] : 0;
        if (!post && at!=CITY_COUNCIL && !serves_house(slot)) {
            if (leader->loyalty>55u && !(R.turn&3u)) --leader->loyalty;
            if (discipline>=3u && leader->corruption) --leader->corruption;
            continue;
        }

        uint8_t trouble=post && post->fault && post->fault!=DRY;
        uint8_t present=at<PITS ? R.looking && R.active==at :
            !R.travelling && R.where==(at<TITLES && at<DISTRICT ? at : CITY);
        int8_t service=trouble ? -3 : post && post->fault==DRY ? 0 : 1;
        if (service>0 && (leader->training&(1u<<HCT_STEWARD))) ++service;
        service+=hours_talent(slot,HS_SHARED_TABLE);
        if (arrears) service-=2;
        leader->loyalty=adjust(leader->loyalty,service);

        uint8_t severe=trouble || arrears || R.crisis;
        uint8_t exposure=2u*(trouble+arrears+(R.crisis!=0));
        if (!present && post && post->gross>=6u) ++exposure;
        uint8_t resistance=discipline+hours_talent(slot,HS_OPEN_BOOKS);
        if (leader->training&(1u<<HCT_BOOKS)) resistance+=2u;
        if (exposure>resistance)
            leader->corruption=adjust(leader->corruption,exposure-resistance);
        else if (severe)
            leader->corruption=adjust(leader->corruption,1);
        else if ((present || discipline) && leader->corruption)
            --leader->corruption;
    }
}

uint8_t hours_training_quote(uint8_t arg,HoursTrainingQuote *quote) MINE_BANKED
{
    uint8_t slot=arg&15u, kind=arg>>4;
    quote->cost=quote->loyalty=quote->corruption=quote->training=0;
    if (kind>=HCT_COUNT) return BAD_SITE;
    if (!on_record(slot)) return NO_OFFICER;
    const HoursLeader *leader=&HRS.leader[slot];
    quote->cost=fees[kind];
    quote->loyalty=leader->loyalty;
    quote->corruption=leader->corruption;
    quote->training=leader->training;
    if (!R.ready || R.ending || R.looking || R.travelling || R.route) return CLOSED;
    if (kind==HCT_PRAISE) {
        if (leader->loyalty==100u) return ALREADY;
        quote->loyalty=adjust(leader->loyalty,20);
    } else if (kind==HCT_AUDIT) {
        if (!leader->corruption) return ALREADY;
        quote->loyalty=adjust(leader->loyalty,-6);
        quote->corruption=adjust(leader->corruption,-24);
    } else {
        uint8_t lesson=1u<<kind;
        if (leader->training&lesson) return ALREADY;
        quote->training|=lesson;
    }
    return campaign_enough(quote->cost) ? OKAY : SHORT_CASH;
}

uint8_t hours_training(uint8_t arg) MINE_BANKED
{
    HoursTrainingQuote quote;
    uint8_t result=hours_training_quote(arg,&quote);
    if (result!=OKAY) return result;
    if (!living(arg&15u)) return NO_OFFICER;
    HoursLeader *leader=&HRS.leader[arg&15u];
    campaign_pay(quote.cost);
    R.act_cost=quote.cost;
    R.act_value=(arg>>4)==HCT_AUDIT ? leader->corruption-quote.corruption :
        quote.loyalty-leader->loyalty;
    leader->loyalty=quote.loyalty;
    leader->corruption=quote.corruption;
    leader->training=quote.training;
    return OKAY;
}
