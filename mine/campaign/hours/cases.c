#include "cases.h"
#include "rail.h"
#include "standing.h"
#include <string.h>

static void docket(uint8_t id,uint8_t field,uint8_t step,uint8_t line,void *out)
{
    uint8_t file=id%CASE_PER_CYCLE;
    switch (id/CASE_PER_CYCLE) {
    case 0: hours_docket_bell(file,field,step,line,out); break;
    case 1: hours_docket_stag(file,field,step,line,out); break;
    case 2: hours_docket_moth(file,field,step,line,out); break;
    case 3: hours_docket_petitions(file,field,step,line,out); break;
    }
}

void hours_case_text(uint8_t id,uint8_t field,uint8_t step,uint8_t line,char *out) MINE_BANKED
{
    out[0]=0;
    if (id<HOURS_CASES && field<CASE_RULE && step<CASE_STEPS && line<CASE_COPY_LINES)
        docket(id,field,step,line,out);
}

void hours_case_relic_name(uint8_t id,char *out) MINE_BANKED
{
    hours_case_text(id,CASE_RELIC,0,0,out);
}

void hours_case_rule(uint8_t id,uint8_t step,HoursCaseRule *out) MINE_BANKED
{
    if (id<HOURS_CASES && step<CASE_STEPS) docket(id,CASE_RULE,step,0,out);
    else memset(out,0,sizeof *out);
}

uint8_t hours_case_price(const HoursCaseRule *rule) MINE_BANKED
{
    /* At V the House can cite another dossier directly, under either
     * verdict. A favourable precedent can still reduce the balance. */
    uint8_t rank=hours_level(HX_ARCHIVES);
    uint8_t linked=rule->link!=NONE || rule->aid!=NONE;
    uint8_t discount=rule->archives || (rank==HOURS_LEVELS && linked) ? rank : 0u;
    if (rule->aid!=NONE && HRS.cases[rule->aid]==rule->verdict)
        discount+=rule->discount;
    return rule->cash>discount ? rule->cash-discount : 1u;
}

static uint8_t evidence(const HoursCaseRule *rule)
{
    switch (rule->world) {
    case CASE_OWNED: return R.site[rule->evidence].owned;
    case CASE_TECH: return hours_level(rule->evidence);
    case CASE_VOTES: return campaign_count(N_VOTES)>=rule->evidence;
    case CASE_CHARTER: return R.chartered;
    case CASE_CHAPEL: return (R.trial_chapel&(TRIAL_OFFERED-1u))>=rule->evidence;
    case CASE_PITS: return campaign_count(N_PITS)>=rule->evidence;
    case CASE_ROUTE: return rail_count() || R.freight[0] || R.freight[1];
    default: return 1;
    }
}

static uint8_t check(uint8_t id,uint8_t step,const HoursCaseRule *rule)
{
    uint8_t progress=HRS.cases[id];
    uint8_t needed=step<CASE_FIRST_VERDICT ? step : CASE_FIRST_VERDICT;
    if (progress>=CASE_CLOSED || progress>needed || hours_relic(id)) return ALREADY;
    if (!R.ready || R.looking || R.ending || R.route) return CLOSED;
    if (progress!=needed || (rule->link!=NONE && HRS.cases[rule->link]<rule->minimum))
        return NEED_BOOKS;
    if (R.travelling || rule->at!=R.where) return BAD_SITE;
    if (!evidence(rule)) return NOT_READY;
    if (rule->faction!=NONE && hours_standing(rule->faction)<rule->standing)
        return INSUFFICIENT;
    if (rule->amount && R.inventory[rule->good]<rule->amount) return NEED_GOODS;
    if (!campaign_enough(hours_case_price(rule))) return SHORT_CASH;
    return OKAY;
}

uint8_t hours_case_check(uint8_t arg) MINE_BANKED
{
    uint8_t id=arg&31u,step=arg>>5;
    HoursCaseRule rule;
    if (id>=HOURS_CASES || step>=CASE_STEPS) return BAD_SITE;
    hours_case_rule(id,step,&rule);
    return check(id,step,&rule);
}

uint8_t hours_case_order(uint8_t arg) MINE_BANKED
{
    uint8_t id=arg&31u,step=arg>>5;
    HoursCaseRule rule;
    if (id>=HOURS_CASES || step>=CASE_STEPS) return BAD_SITE;
    hours_case_rule(id,step,&rule);
    uint8_t result=check(id,step,&rule);
    if (result!=OKAY) return result;

    uint8_t price=hours_case_price(&rule);
    uint8_t progress=HRS.cases[id];
    HRS.cases[id]=step+1u;
    if (step>=CASE_FIRST_VERDICT && !hours_award(id,step-CASE_FIRST_VERDICT)) {
        HRS.cases[id]=progress;
        return ALREADY;
    }
    campaign_pay(price);
    if (rule.amount) R.inventory[rule.good]-=rule.amount;
    for (uint8_t i=0;i<2;++i)
        if (rule.change[i])
            hours_repute_for(rule.patron[i],rule.change[i],
                step==CASE_FIRST_VERDICT ? HF_CAUSE_TESTIMONY : HF_CAUSE_BARGAIN);
    R.act_cost=price;
    R.act_good=rule.good;
    R.act_value=rule.amount;
    return OKAY;
}
