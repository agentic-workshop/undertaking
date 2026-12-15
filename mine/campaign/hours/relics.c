#include "relics.h"
#include "cases.h"
#include "regional.h"
#include "standing.h"

typedef struct {
    uint8_t kind, at, target, value;
} RelicRule;

/* target names a ware, ward, faction or defence, according to the effect. */
static const RelicRule rules[]={
    {HR_CASH,     RELAY,       NONE,                 18},
    {HR_CLOCK,    CHAPEL,      NONE,                  6},
    {HR_STOCK,    CITY,        TONIC,                 2},
    {HR_BOND,     CITY,        NONE,                 12},
    {HR_WORK,     HR_ANY_PIT,  HZ_DARK,               1},
    {HR_RITE,     PEAK,        SEALED,                3},
    {HR_WORK,     RELAY,       HZ_WILDS,              1},
    {HR_LEVERAGE, CHAPEL,      NONE,                  3},
    {HR_HEARING,  CITY,        NONE,                  1},
    {HR_WORK,     DEPOT_YARD,  HZ_CRIME,              1},
    {HR_STANDING, DEPOT_YARD,  HF_ENGINE,            13},
    {HR_RITE,     PEAK,        USURPED,               3},
    {HR_STOCK,    CITY,        GLASS,                 2},
    {HR_WORK,     CITY,        HZ_POLITICS,           1},
    {HR_SUPPORT,  CITY,        HF_SEAL,               1},
    {HR_WORK,     CITY,        HZ_DARK,               1},
    {HR_WAYBILL,  CITY,        HF_PHYSIC,             1},
    {HR_RITE,     PEAK,        ASCENDED,              3},
    {HR_DEBT,     CITY,        NONE,                 20},
    {HR_SUPPORT,  CITY,        HF_ENGINE,             2},
    {HR_FINE,     CITY,        NONE,                 14},
    {HR_STOCK,    CITY,        SEAL,                  1},
    {HR_STANDING, CHAPEL,      HF_CHAPEL,            15},
    {HR_WORK,     HR_ANY_PIT,  HZ_WILDS,              1}
};
typedef char RelicRulesFit[sizeof rules/sizeof *rules==HOURS_CASES &&
    (int)HR_RELIC_COUNT==(int)HOURS_CASES && HOURS_CASES==24 ? 1 : -1];

static uint8_t bit_for(uint8_t id)
{
    return (uint8_t)(1u<<(id&7u));
}

uint8_t hours_relic(uint8_t id) MINE_BANKED
{
    return id<HOURS_CASES && (HRS.relic[id>>3]&bit_for(id))!=0;
}

uint8_t hours_relic_used(uint8_t id) MINE_BANKED
{
    return id<HOURS_CASES && (HRS.case_flags[id>>3]&bit_for(id))!=0;
}

uint8_t hours_award(uint8_t id,uint8_t choice) MINE_BANKED
{
    if (id>=HOURS_CASES || choice>1u || HRS.cases[id]!=CASE_CLOSED+choice ||
        hours_relic(id) || hours_relic_used(id)) return 0;
    HRS.relic[id>>3]|=bit_for(id);
    return 1;
}

uint8_t hours_relic_sane(void) MINE_BANKED
{
    for (uint8_t id=0;id<HOURS_CASES;++id) {
        uint8_t verdict=HRS.cases[id];
        uint8_t earned=hours_relic(id);
        if (verdict>CASE_LAST_VERDICT || earned!=(verdict>=CASE_CLOSED) ||
            (!earned && hours_relic_used(id))) return 0;
    }
    return 1;
}

static uint8_t ready(uint8_t id)
{
    return hours_relic(id) && !hours_relic_used(id);
}

static void spend(uint8_t id)
{
    HRS.case_flags[id>>3]|=bit_for(id);
}

static uint8_t smaller(uint8_t a,uint8_t b)
{
    return a<b ? a : b;
}

uint8_t hours_relic_surety(uint8_t before) MINE_BANKED
{
    if (!ready(HR_DEAD_STAMP)) return before;
    uint8_t rebate=HRS.cases[HR_DEAD_STAMP]==CASE_CLOSED ? 12u : 8u;
    return before-smaller(before,rebate);
}

void hours_relic_elect(uint8_t before) MINE_BANKED
{
    if (before && ready(HR_DEAD_STAMP)) spend(HR_DEAD_STAMP);
}

uint8_t hours_relic_voice(uint8_t route) MINE_BANKED
{
    static const uint8_t rites[]={HR_NAME_CLAPPER,HR_PASSING_RING,HR_PEARL_LOCKET};
    if (route<SEALED || route>ASCENDED) return NONE;
    uint8_t id=rites[route-SEALED];
    return hours_relic(id) ? id : NONE;
}

uint8_t hours_relic_resolve(uint8_t route) MINE_BANKED
{
    uint8_t id=hours_relic_voice(route);
    if (id==NONE || hours_relic_used(id)) return 0;
    return HRS.cases[id]==CASE_CLOSED ? rules[id].value : rules[id].value-1u;
}

uint8_t hours_relic_rite(uint8_t route) MINE_BANKED
{
    uint8_t value=hours_relic_resolve(route);
    if (value) spend(hours_relic_voice(route));
    return value;
}

static uint8_t work_site(uint8_t id)
{
    if (id==HR_BRASS_BOBBIN) return DISTRICT+HF_SEAL;
    if (id==HR_NIGHT_LAMP) return DISTRICT+HF_PHYSIC;
    return rules[id].at==HR_ANY_PIT ? R.where : rules[id].at;
}

static uint8_t quote_effect(uint8_t id,const RelicRule *rule,HoursRelicTerms *q)
{
    uint8_t target=rule->target;
    switch (rule->kind) {
    case HR_CASH:
        if (rule->value>65535u-R.cash) return FULL;
        break;
    case HR_CLOCK:
        if (!R.crisis || !R.clock) return NOT_READY;
        if (R.clock>28u) return FULL;
        break;
    case HR_STOCK:
        if (R.inventory[target]>99u-rule->value) return FULL;
        break;
    case HR_WORK: {
        uint8_t site=work_site(id);
        q->target=site;
        if (!R.site[site].owned) return NEED_TITLES;
        uint8_t works=HRS.security[site];
        if (works&(1u<<target)) return ALREADY;
        if (works&(1u<<(target^1u))) return FULL;
        break;
    }
    case HR_LEVERAGE:
        q->value=smaller(rule->value,99u-R.leverage);
        break;
    case HR_HEARING:
        if (!R.hearing) return NOT_READY;
        break;
    case HR_STANDING:
        q->value=hours_relation_after(target,rule->value)-hours_standing(target);
        break;
    case HR_SUPPORT:
        if (!R.site[DISTRICT+target].owned) return NEED_TITLES;
        q->value=smaller(rule->value,5u-R.votes[target]);
        break;
    case HR_WAYBILL:
        if (!(R.loan_terms&(0x10u<<target))) return NOT_READY;
        break;
    case HR_DEBT:
        if (!R.creditor || !R.debt) return NOT_READY;
        q->value=smaller(rule->value,R.debt);
        break;
    case HR_FINE:
        if (!R.fine) return NOT_READY;
        q->value=smaller(rule->value,R.fine);
        break;
    default:
        return BAD_SITE;
    }
    return q->value ? OKAY : FULL;
}

void hours_relic_quote(uint8_t id,HoursRelicTerms *q) MINE_BANKED
{
    q->result=BAD_SITE;
    q->kind=q->at=q->target=NONE;
    q->value=0;
    if (id>=HOURS_CASES) return;
    const RelicRule *rule=&rules[id];
    q->kind=rule->kind;
    q->target=rule->target;
    q->at=rule->at;
    q->value=rule->value;
    if (!hours_relic(id)) { q->result=NEED_BOOKS; return; }
    if (hours_relic_used(id)) { q->result=ALREADY; return; }
    if (!R.ready || R.looking || R.ending || R.route || R.travelling) {
        q->result=CLOSED;
        return;
    }
    if (rule->kind==HR_BOND || rule->kind==HR_RITE) { q->result=NOT_READY; return; }
    if (rule->at==HR_ANY_PIT ? R.where>=PITS : rule->at!=R.where) return;
    q->result=quote_effect(id,rule,q);
}

uint8_t hours_relic_order(uint8_t id) MINE_BANKED
{
    HoursRelicTerms quote;
    hours_relic_quote(id,&quote);
    if (quote.result!=OKAY) return quote.result;

    uint8_t target=rules[id].target;
    uint8_t value=quote.value;
    switch (quote.kind) {
    case HR_CASH: campaign_gain(value); break;
    case HR_CLOCK: R.clock+=value; break;
    case HR_STOCK: R.inventory[target]+=value; break;
    case HR_WORK: HRS.security[quote.target]|=1u<<target; break;
    case HR_LEVERAGE: R.leverage+=value; break;
    case HR_HEARING:
        R.hearing=0;
        campaign_record(EV_WRIT,CITY,0);
        break;
    case HR_STANDING:
        hours_repute_for(target,value,HF_CAUSE_TESTIMONY);
        break;
    case HR_SUPPORT:
        R.votes[target]+=value;
        R.site[DISTRICT+target].known.sway=R.votes[target];
        campaign_record(EV_VOTE,target,R.votes[target]);
        break;
    case HR_WAYBILL:
        R.loan_terms&=(uint8_t)~(0x10u<<target);
        hours_freight_signal(TONIC,3);
        break;
    case HR_DEBT:
        R.debt-=value;
        if (!R.debt) {
            if (R.creditor<3u)
                hours_repute_for(R.creditor==1u ? HF_BANK : HF_CLUB,6,HF_CAUSE_NOTE);
            campaign_record(EV_REPAID,R.creditor,0);
            R.creditor=R.deadline=0;
        }
        break;
    case HR_FINE: R.fine-=value; break;
    default: return BAD_SITE;
    }
    spend(id);
    R.act_cost=0;
    R.act_value=quote.kind==HR_WORK ? quote.target : value;
    R.act_good=quote.kind==HR_STOCK ? target : NONE;
    return OKAY;
}
