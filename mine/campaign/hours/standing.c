#include "campaign.h"
#include "streets.h"
#include "standing.h"
#include "talents.h"
#include "market.h"
#include <string.h>

/* The running receipt compares with the House before the signature.
 * Standing can also move at the bell, so it cannot be reconstructed from
 * the verdict or audience alone. This byte never enters the journal. */
static uint8_t opening_allies;

uint8_t hours_standing(uint8_t faction) MINE_BANKED
{
    return faction<HOURS_FACTIONS ? HRS.standing[faction] : 50u;
}

void hours_snapshot_standing(void) MINE_BANKED
{
    opening_allies=0;
    for (uint8_t f=0;f<HOURS_FACTIONS;++f)
        if (HRS.standing[f]>=HF_ALLIED_AT) opening_allies|=1u<<f;
}

uint8_t hours_alliance_before(uint8_t faction) MINE_BANKED
{
    return (opening_allies>>faction)&1u;
}

uint8_t hours_rival(uint8_t faction) MINE_BANKED
{
    if (faction>=HOURS_FACTIONS) return NONE;
    /* Every workshop has a competing trade. The Union disputes the Bank's
     * wages ledger, and the Club and Chapel sponsor competing relief. */
    return faction<WARDS ? faction^2u : faction^1u;
}

uint8_t hours_relation_after(uint8_t faction,int8_t delta) MINE_BANKED
{
    int16_t value=(int16_t)hours_standing(faction)+delta;
    return value<0 ? 0 : value>100 ? 100u : (uint8_t)value;
}

void hours_repute_for(uint8_t faction,int8_t delta,uint8_t reason) MINE_BANKED
{
    if (faction>=HOURS_FACTIONS || reason>HF_CAUSE_PETITION) return;
    uint8_t after=hours_relation_after(faction,delta);
    if (after==HRS.standing[faction]) return;
    HRS.standing[faction]=after;
    uint8_t entry=HRS.audience[faction]&~HF_CAUSE_MASK;
    if (after<HF_HOSTILE_BELOW) entry|=HF_ONCE_HOSTILE;
    if (after>=HF_ALLIED_AT) entry|=HF_ONCE_ALLIED;
    HRS.audience[faction]=entry|(reason<<HF_CAUSE_SHIFT);
}

void hours_repute(uint8_t faction,int8_t delta) MINE_BANKED
{
    hours_repute_for(faction,delta,HF_CAUSE_TESTIMONY);
}

void hours_audience_bell(void) MINE_BANKED
{
    for (uint8_t f=0;f<HOURS_FACTIONS;++f)
        if (HRS.audience[f]&HF_WAIT_MASK) --HRS.audience[f];
}

static uint8_t diplomacy(void)
{
    return hours_level(HX_DIPLOMACY)/2u;
}

static uint8_t door(uint8_t faction)
{
    return faction==HF_CHAPEL ? CHAPEL : CITY;
}

void hours_favour_quote(uint8_t faction,HoursFavour *q) MINE_BANKED
{
    static const uint8_t coins[]={0,0,0,0,8,12,10,0};
    static const uint8_t goods[]={GLASS,TONIC,COIL,SEAL,NONE,NONE,NONE,TONIC};
    memset(q,0,sizeof *q);
    q->result=BAD_SITE;
    q->good=q->rival=NONE;
    if (faction>=HOURS_FACTIONS) return;

    uint8_t before=hours_standing(faction);
    q->wait=HRS.audience[faction]&HF_WAIT_MASK;
    q->amends=before<HF_HOSTILE_BELOW;
    uint8_t rise=8u;
    if (!q->amends) {
        q->cash=coins[faction];
        q->good=goods[faction];
        q->rival=hours_rival(faction);
        q->rival_after=hours_relation_after(q->rival,(int8_t)diplomacy()-4);
        rise=(faction==HF_UNION || faction==HF_CHAPEL ? 14u : 12u)
            +hours_level(HX_PATRONAGE)+hours_office_talent(HO_VOICE,HS_PETITION_DOCKET);
    }
    q->after=hours_relation_after(faction,(int8_t)rise);
    q->leverage=q->after>=HF_ALLIED_AT && R.leverage<99u;
    if (!R.ready || R.ending || R.looking || R.route) q->result=CLOSED;
    else if (R.where!=door(faction) || R.travelling) q->result=BAD_SITE;
    else if (q->wait) q->result=NOT_READY;
    else if (before==q->after && !q->leverage) q->result=FULL;
    else if (!campaign_enough(q->cash)) q->result=SHORT_CASH;
    else if (q->good!=NONE && !R.inventory[q->good]) q->result=NEED_GOODS;
    else q->result=OKAY;
}

uint8_t hours_favour(uint8_t faction) MINE_BANKED
{
    HoursFavour q;
    hours_favour_quote(faction,&q);
    if (q.result!=OKAY) return q.result;
    uint8_t gain=q.after-hours_standing(faction);
    if (q.cash) campaign_pay(q.cash);
    if (q.good!=NONE) --R.inventory[q.good];
    hours_repute_for(faction,(int8_t)gain,q.amends ? HF_CAUSE_AMENDS : HF_CAUSE_AUDIENCE);
    if (q.rival!=NONE) {
        int8_t loss=(int8_t)q.rival_after-(int8_t)hours_standing(q.rival);
        hours_repute_for(q.rival,loss,HF_CAUSE_RIVAL);
    }
    HRS.audience[faction]|=HF_WAIT_MASK;
    R.leverage+=q.leverage;
    R.act_cost=q.cash;
    R.act_value=gain;
    R.act_good=q.good;
    return OKAY;
}

static int8_t terms(uint8_t faction,int8_t allowance)
{
    uint8_t standing=hours_standing(faction);
    if (standing<HF_HOSTILE_BELOW) return allowance;
    if (standing>=HF_ALLIED_AT) return -allowance;
    return 0;
}

uint8_t hours_canvass_quote(uint8_t base,uint8_t ward) MINE_BANKED
{
    return base+terms(ward,3);
}

uint8_t hours_bank_surety(uint8_t base) MINE_BANKED
{
    int16_t bill=(int16_t)base+terms(HF_BANK,3);
    return bill>0 ? (uint8_t)bill : 1u;
}

uint8_t hours_commission_quote(void) MINE_BANKED
{
    uint8_t good=GLASS+R.deal;
    int16_t quote=(int16_t)hours_market_bid(good)+terms(HF_CLUB,-3);
    if (HRS.regional[GOODS]&(1u<<R.deal)) quote+=3;
    uint8_t ceiling=hours_market_resale_ceiling(good);
    return quote>ceiling ? ceiling : quote>0 ? (uint8_t)quote : 1u;
}

uint8_t hours_commission_stamp(void) MINE_BANKED
{
    return 0x10u<<R.deal;
}

int8_t hours_family_guard(uint8_t ward) MINE_BANKED
{
    return -terms(ward,2);
}

uint8_t hours_ward_guard(uint8_t ward) MINE_BANKED
{
    if (ward>=WARDS) return 0;
    uint8_t site=DISTRICT+ward;
    int16_t guard=campaign_grade(site)+street_guard(ward)+!!R.site[site].patrol;
    if (R.where==CITY && !R.travelling) guard+=3;
    else if (R.regent && !R.officer[R.regent-1u].dead)
        guard+=campaign_ability(R.regent-1u,CITY_COUNCIL);
    uint8_t voice=hours_office(HO_VOICE);
    if (voice) guard+=1u+(HRS.leader[voice-1u].rank>=2u);
    if (hours_standing(HF_UNION)>=HF_ALLIED_AT) ++guard;
    guard+=diplomacy()+hours_family_guard(ward);
    return guard>0 ? (uint8_t)guard : 0;
}

void hours_politics(uint8_t code,uint8_t arg) MINE_BANKED
{
    switch (code) {
    case ACT_BUY:
        if (arg>=DISTRICT && arg<TITLES) hours_repute_for(arg-DISTRICT,4,HF_CAUSE_LEASE);
        break;
    case ACT_BLOCK: case ACT_IMPROVE:
        hours_repute_for(street_ward(arg),code==ACT_BLOCK ? 2 : 5,HF_CAUSE_WORKS);
        if (code==ACT_IMPROVE) hours_repute_for(HF_UNION,2,HF_CAUSE_WORKS);
        break;
    case ACT_WORK:
        if (hours_standing(HF_UNION)<HF_ALLIED_AT) hours_repute_for(HF_UNION,2,HF_CAUSE_WORKS);
        break;
    case ACT_GUARD: case ACT_REPAIR:
        if (arg>=DISTRICT && arg<TITLES) hours_repute_for(arg-DISTRICT,3,HF_CAUSE_GUARD);
        break;
    case ACT_CANVASS:
        hours_repute_for(arg,2,HF_CAUSE_PETITION);
        break;
    case ACT_SPONSOR:
        hours_repute_for(arg,6u+hours_level(HX_PATRONAGE),HF_CAUSE_FREIGHT);
        break;
    case ACT_LEND:
        hours_repute_for(arg,3,HF_CAUSE_NOTE);
        break;
    case ACT_CONTRACT:
        hours_repute_for(HF_CLUB,3,HF_CAUSE_FREIGHT);
        break;
    case ACT_TRADE:
        hours_repute_for(HF_CLUB,4,HF_CAUSE_THEFT);
        hours_repute_for(HF_BANK,-7,HF_CAUSE_THEFT);
        hours_repute_for(HF_UNION,-4,HF_CAUSE_THEFT);
        break;
    case ACT_PACT: case ACT_WARD:
        hours_repute_for(HF_CHAPEL,6,HF_CAUSE_OFFERING);
        break;
    }
}
