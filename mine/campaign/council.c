#include "campaign.h"
#include "streets.h"
#ifdef MINE_HOURS
#include "hours/standing.h"

uint8_t *hours_note_returns;

static void credit_standing(int8_t delta,uint8_t cause)
{
    if (R.creditor==1u) hours_repute_for(HF_BANK,delta,cause);
    else if (R.creditor==2u) hours_repute_for(HF_CLUB,delta,cause);
}
#endif

static void collect(void)
{
    if (!R.creditor || !R.debt) return;
    if (R.deadline) --R.deadline;
    if (R.creditor==3 && R.deadline) return;
    uint8_t amount=R.creditor==1 ? 4u : R.creditor==2 ? 7u : R.debt;
    if (R.creditor==3 && R.cash<R.debt) {
        /* A patron calls in their favour when the note falls due. */
        uint8_t best=NONE;
        for (uint8_t i=0;i<WARDS;++i)
            if (R.votes[i] && (best==NONE || R.votes[i]>R.votes[best])) best=i;
        if (best!=NONE) {
            R.votes[best]=0;
#ifdef MINE_HOURS
            hours_repute_for(best,-8,HF_CAUSE_NOTE);
#endif
            R.debt=R.creditor=0;
            campaign_record(EV_FAVOUR,best,0);
            return;
        }
    }
    if (amount>R.debt) amount=R.debt;
    if (amount>R.cash) {
        if (!R.deadline) {
            if (R.debt<=250u) R.debt+=5u;
            if (R.heat<18u) ++R.heat;
            R.deadline=3;
#ifdef MINE_HOURS
            credit_standing(-5,HF_CAUSE_NOTE);
#endif
            campaign_record(EV_BREACH,R.creditor,R.debt);
        }
        return;
    }
    R.debt-=amount;
    campaign_pay(amount);
    if (!R.debt) {
#ifdef MINE_HOURS
        credit_standing(6,HF_CAUSE_NOTE);
#endif
        campaign_record(EV_REPAID,R.creditor,0);
        R.creditor=0;
    }
}

static void intrigue(void)
{
    if ((R.turn+R.month)%6u) return;
    uint8_t ward=campaign_random(WARDS);
    for (uint8_t i=0;i<WARDS && !R.votes[ward];++i) ward=(ward+1u)&3u;
    if (!R.votes[ward]) return;
#ifndef MINE_HOURS
    Holding *h=&R.site[DISTRICT+ward];
#endif
    uint8_t severity=2u+campaign_random(4)+(R.heat>=4u);
#ifdef MINE_HOURS
    uint8_t guard=hours_ward_guard(ward);
#else
    uint8_t guard=campaign_grade(DISTRICT+ward)+street_guard(ward);
    if (R.where==CITY && !R.travelling) guard+=3;
    else if (R.regent && !R.officer[R.regent-1u].dead) guard+=campaign_ability(R.regent-1u,CITY_COUNCIL);
    if (h->patrol) ++guard;
#endif
    if (guard<severity) {
        --R.votes[ward];
#ifdef MINE_HOURS
        hours_repute_for(ward,-3,HF_CAUSE_INTRIGUE);
#endif
        campaign_dispatch(DISTRICT+ward,EV_LOST,1);
    } else campaign_dispatch(DISTRICT+ward,EV_GUARD,0);
}

/* A single theft buys time. Repeat it while the trail is hot and a
 * rival can carry the shipping manifests to the magistrate. The House
 * can call in political debts before the documents reach court. The
 * collection rate is below a labourer's wage even at the frontier. */
static void customs(void)
{
    if (R.hearing && !--R.hearing) {
        uint16_t bill=R.heat*3u+20u*(R.strikes-1u);
        if (bill>255u-R.fine) bill=255u-R.fine;
        R.fine+=bill;
#ifdef MINE_HOURS
        hours_repute_for(HF_BANK,-8,HF_CAUSE_AUDIT);
        hours_repute_for(HF_CLUB,-4,HF_CAUSE_AUDIT);
#endif
        campaign_record(EV_WRIT,CITY,bill);
    }
    if (R.fine) {
        uint8_t fee=R.fine<5u ? R.fine : 5u;
        if (R.cash<fee) fee=(uint8_t)R.cash;
        R.fine-=fee;
        campaign_pay(fee);
    }
}

void campaign_politics(void) MINE_BANKED
{
#ifdef MINE_HOURS
    hours_audience_bell();
#endif
    collect();
    customs();
    for (uint8_t i=0;i<WARDS;++i) {
        if (R.maturity[i] && !--R.maturity[i]) {
            R.loan_terms|=1u<<i;
            uint8_t paid=R.claim[i];
#ifdef MINE_HOURS
            uint16_t before=R.cash;
#endif
            campaign_gain(paid);
#ifdef MINE_HOURS
            paid=(uint8_t)(R.cash-before);
            if (hours_note_returns)
                hours_note_returns[i]=paid|(paid<R.claim[i] ? HOURS_CASH_CAPPED : 0u);
#endif
            if (R.leverage<99) ++R.leverage;
#ifdef MINE_HOURS
            hours_repute_for(i,2,HF_CAUSE_NOTE);
#endif
            campaign_record(EV_REPAID,DISTRICT+i,paid);
            R.claim[i]=0;
        }
    }
    intrigue();
    if (R.heat) {
        uint8_t day=R.turn%7u;
        if (!day || (day==4u && street_privilege(ST_CLUB))) --R.heat;
    }
    uint8_t stage=R.chartered>=5u || R.crafted>=6u ? 2 : R.chartered>=2u || R.crafted ? 1 : 0;
    if (stage>R.city_stage) {
        R.city_stage=stage;
        campaign_record(EV_BOOM,CITY,stage);
    }
}

#ifdef MINE_HOURS
uint8_t campaign_city_note_check(void) MINE_BANKED
{
    if (R.where!=CITY) return BAD_SITE;
    if (!R.debt) return ALREADY;
    return campaign_enough(R.debt) ? OKAY : SHORT_CASH;
}
#endif

uint8_t campaign_finance(uint8_t code,uint8_t arg) MINE_BANKED
{
    static const uint8_t principal[]={0,48,90,70};
    static const uint8_t total[]={0,56,126,84};
    static const uint8_t duration[]={0,16,19,12};
    if (R.where!=CITY) return BAD_SITE;
    if (code==ACT_SETTLE) {
#ifdef MINE_HOURS
        uint8_t result=campaign_city_note_check();
        if (result!=OKAY) return result;
#else
        if (!R.debt) return ALREADY;
        if (!campaign_enough(R.debt)) return SHORT_CASH;
#endif
        R.act_cost=R.debt;
        campaign_pay(R.debt);
#ifdef MINE_HOURS
        credit_standing(6,HF_CAUSE_NOTE);
#endif
        campaign_record(EV_REPAID,R.creditor,R.debt);
        R.creditor=R.deadline=R.debt=0;
        return OKAY;
    }
    if (code==ACT_CONTRACT) {
        uint8_t good=GLASS+R.deal;
        if (!R.inventory[good]) return NEED_GOODS;
#ifdef MINE_HOURS
        uint8_t stamp=hours_commission_stamp();
        if (R.loan_terms&stamp) return ALREADY;
        uint8_t reward=hours_commission_quote();
        if (reward>65535u-R.cash) return FULL;
        R.loan_terms|=stamp;
        R.act_value=reward;
        --R.inventory[good];
#else
        --R.inventory[good];
        R.act_value=R.price[good]+12u;
#endif
        campaign_gain(R.act_value);
        if (R.leverage<99u) ++R.leverage;
        R.deal=(R.deal+1u+campaign_random(3))&3u;
        return campaign_next();
    }
    if (code==ACT_QUASH) {
        if (!R.hearing) return NOT_READY;
        if (R.leverage<2u) return NEED_BOOKS;
        R.leverage-=2;
        R.hearing=0;
        campaign_record(EV_WRIT,CITY,0);
        return OKAY;
    }
    if (code==ACT_TRADE) {
        /* Stealing exposes the House to a later enquiry. No character roll. */
        if (R.strikes>=3u) return CLOSED;
        ++R.strikes;
        R.heat=R.heat>251u ? 255u : R.heat+4u;
        if (R.strikes>1u && R.heat>=8u && !R.hearing) R.hearing=5;
        R.act_value=34;
        campaign_gain(34);
        campaign_record(EV_THEFT,CITY,34);
        return campaign_next();
    }
    if (code==ACT_CREDIT && arg>=1u && arg<=3u) {
        if (R.debt) return WAIT_DUE;
        if (principal[arg]>65535u-R.cash) return FULL;
        R.creditor=arg;
        R.debt=total[arg];
        R.deadline=duration[arg];
        R.act_value=principal[arg];
        campaign_gain(R.act_value);
        R.borrowed=campaign_total(R.borrowed,R.act_value);
        if (arg==2) R.heat=R.heat>253u ? 255u : R.heat+2u;
        campaign_record(EV_CREDIT,arg,R.debt);
        return OKAY;
    }
    return BAD_SITE;
}
