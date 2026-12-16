/* Deed-wide model. The dry decoder may call hours_init(1) in checkpoint
 * WRAM. Only a confirmed load may update the live field or dormant claims. */
#include "campaign.h"
#include "leaders.h"
#include "loyalty.h"
#include "talents.h"
#include "security.h"
#include "engineering.h"
#include "research.h"
#include "orders.h"
#include "workers.h"
#include "market.h"
#include "fuel.h"
#include "relics.h"
#include "appeals.h"
#include "articles.h"
#include <string.h>

/* Separate streams for hiring and colour. Reading a sheet never moves a
 * market, an attack, an incident or the site survey to the next draw. */
uint8_t hours_mix(uint16_t seed,uint8_t key,uint8_t stream) MINE_BANKED
{
    uint16_t word=seed^((uint16_t)stream<<8)^key;
    word=(word^(word>>7))*40503u;
    word^=word<<5;
    word=(word^(word>>9))*25173u;
    return (uint8_t)(word^(word>>8));
}

void hours_init(uint8_t legacy) MINE_BANKED
{
    memset(&HRS,0,sizeof HRS);
    R.trial_rules=HOURS_RULES;
    memset(R.trial_permit,0,sizeof R.trial_permit);
    memset(HRS.standing,50,sizeof HRS.standing);
    hours_leaders_init(legacy);
    for (uint8_t i=0;i<PITS;++i) {
        if (!R.site[i].owned && (legacy || i!=HOME_PIT)) continue;
        hours_crew_init(i,legacy);
        hours_fuel_init(i);
    }
    if (!legacy) {
        hours_field_sync();
        hours_fuel_fetch(HOME_PIT);
    }
}

void hours_after_load(void) MINE_BANKED
{
    hours_apply_tech();
    if (!HRS.pressure[CINDER]) hours_market_refresh();
}

static uint8_t valid_seat(uint8_t seat)
{
    return !seat || (seat<=STAFF && R.officer[seat-1u].hired &&
        R.officer[seat-1u].dead!=DEAD);
}

uint8_t hours_sane(void) MINE_BANKED
{
    if (R.trial_rules!=HOURS_RULES || HRS.quarter>=4u || !valid_seat(R.regent)) return 0;
    if (HRS.article>HOURS_ARTICLE_COUNT || HRS.ratified>=(1u<<HOURS_ARTICLE_COUNT) ||
        (HRS.article && !(HRS.ratified&(1u<<(HRS.article-1u))))) return 0;
    for (uint8_t i=0;i<STAFF;++i) {
        const HoursLeader *p=&HRS.leader[i];
        const Officer *o=&R.officer[i];
        uint8_t specialty=p->talent&HOURS_SPECIALTY_MASK;
        uint8_t veteran=p->talent>>HOURS_DISPOSITION_SHIFT;
        if (o->hired>1u || o->dead>UNREPORTED || p->identity>=HOURS_CANDIDATES ||
            p->rank>3u || p->loyalty>100u || p->corruption>100u || p->training>HOURS_LESSONS ||
            (specialty && (specialty<4u || specialty>7u)) || veteran>=HDV_COUNT ||
            (veteran && (!specialty || !o->hired || p->xp<HOURS_VETERAN_XP))) return 0;
        if (o->hired && (!hours_candidate_signed(p->identity) ||
            hours_candidate_seat(p->identity)!=i)) return 0;
    }
    for (uint8_t i=0;i<HOURS_POSTS;++i) {
        uint8_t seat=HRS.office[i];
        if (!valid_seat(seat)) return 0;
        if (seat) for (uint8_t j=0;j<i;++j) if (seat==HRS.office[j]) return 0;
    }
    for (uint8_t i=0;i<TITLES;++i) {
        uint8_t seat=R.site[i].officer;
        if (!valid_seat(seat) || HRS.threat[i]>=125u) return 0;
        if (!seat) continue;
        if (!R.site[i].owned || seat==R.regent) return 0;
        for (uint8_t j=0;j<i;++j) if (seat==R.site[j].officer) return 0;
    }
    for (uint8_t i=0;i<HX_TOTAL;++i) if (HRS.science[i]>HOURS_LEVELS) return 0;
    for (uint8_t i=0;i<HOURS_FACTIONS;++i) if (HRS.standing[i]>100u) return 0;
    if (!hours_relic_sane() || !hours_appeals_sane()) return 0;
    for (uint8_t i=0;i<PITS;++i) {
        const HoursPlanData *p=&HRS.plan[i];
        /* Only closed orders can hold a historical identity. A live order
         * must never interpret an archived name as a working seat. */
        if (p->officer>STAFF && (p->officer<HOURS_ARCHIVED_NAME ||
            p->officer>=HOURS_ARCHIVED_NAME+HOURS_CANDIDATES ||
            (p->result!=HPO_DONE && p->result!=HPO_REVOKED && p->result!=HPO_OFFICER &&
             p->result!=HPO_EXHAUSTED) ||
            !hours_candidate_signed(p->officer-HOURS_ARCHIVED_NAME))) return 0;
        if (R.trial_permit[i] || HRS.crew[i].bunker>HH_BUNKER_MAX ||
            HRS.crew[i].rule>HH_BID_MAX || HRS.spare[3u+i]>HH_BID_MAX ||
            (HRS.crew[i].rule && !R.site[i].owned) ||
            p->mode>=HP_STANDING+HP_COUNT || HP_BASE(p->mode)>=HP_COUNT ||
            p->mode==HP_STANDING || p->spent>p->budget ||
            p->work>HOURS_PLAN_POST || p->result>HPO_EXHAUSTED ||
            (p->result>=HPO_RUNNING && !(p->mode&HP_STANDING)) ||
            (p->result==HPO_EXHAUSTED && p->spent!=p->budget) ||
            p->target_x>=WORLD_W || p->target_y>=WORLD_H) return 0;
    }
    for (uint8_t i=0;i<GOODS;++i) if (HRS.regional[i]>4u) return 0;
    return HRS.regional[7]<16u && hours_crew_sane() && hours_skill_sane() &&
        hours_security_sane() && hours_gear_sane();
}

uint8_t hours_act(uint8_t code,uint8_t arg) MINE_BANKED
{
    switch (code) {
    case ACT_HIRE: return hours_leader_order(ACT_RECRUIT,arg);
    case ACT_OFFICE:
        if (arg>=HOURS_ARTICLE_ORDER) return hours_article_order(arg);
        return hours_leader_order(code,arg);
    case ACT_RECRUIT: case ACT_RANK: case ACT_RETIRE_STAFF:
        return hours_leader_order(code,arg);
    case ACT_FAVOUR: return hours_favour(arg);
    case ACT_PLAN: return hours_plan_order(code,arg);
    case ACT_CREW: return hours_crew_order(code,arg);
    case ACT_FUEL: return hours_fuel_order(arg);
    case ACT_PLEDGE: return hours_bid_order(arg);
    case ACT_RELIEVE: return campaign_manage(code,arg);
    case ACT_CASE: return hours_case_order(arg);
    case ACT_CURATE: return hours_appeal_order(arg);
    case ACT_TRAIN: return hours_training(arg);
    case ACT_SECURE: return hours_secure(arg);
    case ACT_RESEARCH: return hours_research(arg);
    case ACT_BUREAU: return hours_gear(arg);
    case ACT_POLICY: return hours_equip(arg);
    case ACT_PORT: return hours_region_order(arg);
    case ACT_RELIC: return hours_relic_order(arg);
    default: return BAD_SITE;
    }
}

void hours_shift(void) MINE_BANKED
{
    hours_leaders_shift();
    hours_loyalty_shift();
}
