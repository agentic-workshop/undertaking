#include "leaders.h"
#include "loyalty.h"

/* Level measures completed work. Rank is a credential the House can
 * choose to buy once the officer has enough experience. */
static const uint8_t experience[]={0,8,24,HOURS_VETERAN_XP,84,132};
static const uint8_t rank_need[]={8,28,60,255};
static const uint8_t rank_cost[]={8,16,27,0};

static const uint8_t disposition_work[HDV_COUNT][2]={
    {NONE,NONE},
    {HV_MINE,HOURS_REGENCY_WORK}, {HV_MINE,HV_WARD}, {HV_RAIL,HV_MINE},
    {HV_RAIL,HV_WARD}, {HV_WARD,HV_RAIL}, {HOURS_REGENCY_WORK,HV_MINE}
};

static const uint8_t disposition_at[CITY_COUNCIL+1u]={
    HDV_PITWISE,HDV_SHAFT,HDV_SHAFT,HDV_YARD,HDV_WIRE,
    HDV_WARD,HDV_WARD,HDV_WARD,HDV_WARD,HDV_CHAMBER
};

static uint8_t live(uint8_t slot)
{
    return slot<STAFF && R.officer[slot].hired && R.officer[slot].dead==ALIVE;
}

uint8_t hours_level_earned(uint8_t slot) MINE_BANKED
{
    if (slot>=STAFF || !R.officer[slot].hired) return 0;
    uint8_t level=0,xp=HRS.leader[slot].xp;
    while (level<HOURS_LEVELS && xp>=experience[level+1u]) ++level;
    return level;
}

uint8_t hours_quirk(uint8_t slot) MINE_BANKED
{
    if (slot>=STAFF || !R.officer[slot].hired) return HQ_PRACTICAL;
    return hours_candidate_quirk(HRS.leader[slot].identity);
}

void hours_disposition_work(uint8_t disposition,uint8_t *gain,uint8_t *loss) MINE_BANKED
{
    if (disposition>=HDV_COUNT) disposition=HDV_NONE;
    *gain=disposition_work[disposition][0];
    *loss=disposition_work[disposition][1];
}

uint8_t hours_leader_vocation(uint8_t slot) MINE_BANKED
{
    return slot<STAFF && R.officer[slot].hired ? R.officer[slot].trade : HV_MINE;
}

uint8_t hours_rank_cost(uint8_t slot) MINE_BANKED
{
    return slot<STAFF ? rank_cost[HRS.leader[slot].rank] : 0;
}

uint8_t hours_rank_need(uint8_t slot) MINE_BANKED
{
    return slot<STAFF ? rank_need[HRS.leader[slot].rank] : 255;
}

static uint8_t vocation(uint8_t site)
{
    return site<PITS ? HV_MINE : site<DISTRICT ? HV_RAIL : HV_WARD;
}

static uint8_t workplace(uint8_t site)
{
    return site==CITY_COUNCIL ? HOURS_REGENCY_WORK : vocation(site);
}

static int8_t quirk_effect(uint8_t quirk,uint8_t work)
{
    static const uint8_t strength[HQ_COUNT]={HV_MINE,HV_RAIL,HV_WARD,HV_WARD,HV_MINE,HV_RAIL};
    static const uint8_t weakness[HQ_COUNT]={HV_WARD,HV_MINE,HV_RAIL,HV_MINE,HV_RAIL,HV_WARD};
    if (work==strength[quirk]) return 1;
    return work==weakness[quirk] ? -1 : 0;
}

uint8_t hours_office(uint8_t office) MINE_BANKED
{
    if (office>=HOURS_POSTS) return 0;
    uint8_t seat=HRS.office[office];
    return seat && live(seat-1u) ? seat : 0;
}

uint8_t hours_office_filed(uint8_t office) MINE_BANKED
{
    if (office>=HOURS_POSTS) return 0;
    uint8_t seat=HRS.office[office];
    return seat && seat<=STAFF && R.officer[seat-1u].hired &&
        R.officer[seat-1u].dead!=DEAD ? seat : 0;
}

static uint8_t authority_at(uint8_t slot,uint8_t site,int8_t conduct,uint8_t works)
{
    const Officer *o=&R.officer[slot];
    const HoursLeader *p=&HRS.leader[slot];
    uint8_t level=hours_level_earned(slot),work=vocation(site),kind=workplace(site);
    uint8_t specialty=p->talent&HOURS_SPECIALTY_MASK;
    uint8_t disposition=p->talent>>HOURS_DISPOSITION_SHIFT;
    uint8_t authority=o->grade+(o->trade==work)+p->rank+(level>=2u)+(level>=4u);
    if (specialty==4u+kind) ++authority;
    if (site<DISTRICT && works) ++authority;
    int8_t result=(int8_t)authority+conduct;
    if (level>=2u) result+=quirk_effect(hours_quirk(slot),work);
    if (disposition<HDV_COUNT) {
        result+=kind==disposition_work[disposition][0];
        result-=kind==disposition_work[disposition][1];
    }
    return result>0 ? (uint8_t)result : 1u;
}

uint8_t hours_leader_bonus(uint8_t slot,uint8_t site) MINE_BANKED
{
    return live(slot) && site<=CITY_COUNCIL ?
        authority_at(slot,site,hours_loyalty_effect(slot),hours_office(HO_WORKS)) : 0;
}

uint8_t hours_leader_filed(uint8_t slot,uint8_t site) MINE_BANKED
{
    return slot<STAFF && R.officer[slot].hired && R.officer[slot].dead!=DEAD && site<=CITY_COUNCIL ?
        authority_at(slot,site,hours_loyalty_estimate(slot),hours_office_filed(HO_WORKS)) : 0;
}

static uint8_t promote(uint8_t slot)
{
    if (!live(slot)) return NO_OFFICER;
    HoursLeader *p=&HRS.leader[slot];
    if (p->rank>=3u) return FULL;
    if (p->xp<hours_rank_need(slot)) return NOT_READY;
    uint8_t fee=hours_rank_cost(slot);
    if (!campaign_enough(fee)) return SHORT_CASH;
    campaign_pay(fee);
    ++p->rank;
    hours_loyalty_promote(slot);
    R.act_cost=fee;
    R.act_value=p->rank;
    return OKAY;
}

static uint8_t name_office(uint8_t office,uint8_t seat)
{
    if (office>=HOURS_POSTS) return BAD_SITE;
    if (seat && (seat>STAFF || !R.officer[seat-1u].hired || R.officer[seat-1u].dead==DEAD))
        return NO_OFFICER;
    if (HRS.office[office]==seat) return ALREADY;
    if (seat) {
        for (uint8_t i=0;i<HOURS_POSTS;++i)
            if (HRS.office[i]==seat) HRS.office[i]=0;
    }
    HRS.office[office]=seat;
    R.act_value=seat;
    return OKAY;
}

uint8_t hours_career_order(uint8_t code,uint8_t arg) MINE_BANKED
{
    if (code==ACT_RANK) return promote(arg);
    if (code==ACT_OFFICE) return name_office(arg>>4,arg&15u);
    return BAD_SITE;
}

void hours_leader_service(uint8_t slot,uint8_t site,uint8_t amount) MINE_BANKED
{
    if (!live(slot) || !amount || site>CITY_COUNCIL) return;
    HoursLeader *p=&HRS.leader[slot];
    uint16_t earned=(uint16_t)p->xp+amount+hours_level(HX_MENTORING);
    p->xp=earned>255u ? 255u : (uint8_t)earned;
    /* An imported veteran can be past either threshold on their first
     * shift. Record both earned traits on service and keep them on transfer. */
    if (!(p->talent&HOURS_SPECIALTY_MASK) && p->xp>=experience[2])
        p->talent|=4u+workplace(site);
    if (!(p->talent>>HOURS_DISPOSITION_SHIFT) && p->xp>=HOURS_VETERAN_XP)
        p->talent|=disposition_at[site]<<HOURS_DISPOSITION_SHIFT;
}

void hours_leaders_shift(void) MINE_BANKED
{
    for (uint8_t site=0;site<TITLES;++site) {
        const Holding *h=&R.site[site];
        if (h->owned && h->officer && !h->fault && h->gross)
            hours_leader_service(h->officer-1u,site,1u);
    }
    if (R.regent) hours_leader_service(R.regent-1u,CITY_COUNCIL,1u);
}
