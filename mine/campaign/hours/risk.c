#include "risk.h"
#include "leaders.h"
#include "security.h"
#include "talents.h"
#include "articles.h"
#include <string.h>

static const char *const hazards[]={"Darkness", "Wilds", "Politics", "Crime"};
static const char *const bands[]={"Unheard of", "Rare", "Occasional", "Frequent", "Constant"};
static const uint8_t exposures[TITLES][HZ_COUNT]={
    { 9,  7,  4,  8}, /* first pit */
    {14, 13,  5,  9},
    {21, 16,  5, 10},
    { 2,  7,  9, 18}, /* depot */
    { 3, 13,  7,  9}, /* relay */
    { 2,  0, 18, 13}, /* wards */
    { 1,  0, 14, 16},
    { 3,  0, 16, 11},
    { 6,  0, 20,  9}
};

static uint8_t limit(uint8_t n,uint8_t cap)
{
    return n>cap ? cap : n;
}

uint8_t hours_pressure(uint8_t site,uint8_t hazard) MINE_BANKED
{
    if (site>=TITLES || hazard>=HZ_COUNT) return 0;
    uint8_t pressure=exposures[site][hazard];
    switch (hazard) {
    case HZ_DARK:
        if (site<PITS) {
            pressure+=limit(R.agitation/4u,24u);
            if (R.crisis) pressure+=22u;
        } else {
            pressure+=limit(R.agitation/12u,8u);
            if (R.crisis) pressure+=6u;
        }
        break;
    case HZ_WILDS:
        if (site<DISTRICT) {
            pressure+=limit(campaign_distance(R.posts[site],R.posts[CITY]),10u);
            if (R.crisis) pressure+=10u;
        }
        break;
    case HZ_POLITICS: {
        uint8_t family=site<DISTRICT ? HF_UNION : site-DISTRICT;
        if (site==DEPOT_YARD) family=HF_CLUB;
        if (site==RELAY) family=HF_ENGINE;
        uint8_t standing=hours_standing(family);
        pressure+=2u*limit(R.heat,16u);
        if (standing<50u) pressure+=(50u-standing)/2u;
        break;
    }
    case HZ_CRIME:
        pressure+=limit(R.heat,18u)+2u*limit(R.strikes,3u);
        break;
    }
    return limit(pressure,HOURS_CHANCES);
}

void hours_cover(uint8_t site,uint8_t filed,HoursCover *cover) MINE_BANKED
{
    memset(cover,0,sizeof *cover);
    if (site>=TITLES) return;
    const Holding *h=&R.site[site], *relay=&R.site[RELAY];
    cover->steward=h->officer;
    /* Patrol consumption signals that a check took place, which may be
     * privately known before the next dispatch reaches the House. */
    uint8_t here=!R.travelling && R.where==(site<DISTRICT ? site : CITY);
    cover->patrol=!filed || here ? h->patrol : 0;
    cover->works=HRS.security[site];
    cover->gear=HRS.gear[site];
    cover->grade=h->rank;
    cover->relay=site!=RELAY && relay->owned && !(filed ? relay->known.fault : relay->fault);
    cover->lantern=(filed ? hours_office_filed(HO_LANTERN) : hours_office(HO_LANTERN))!=0;
    /* A city visit says nothing about an officer away at another lease.
     * Use the public list of joint sponsors even for a local forecast. */
    cover->article=HRS.article ? hours_active_article(filed) : 0;
    cover->filed=filed && !here;
}

static uint8_t employable(uint8_t steward,uint8_t filed)
{
    if (!steward || steward>STAFF) return 0;
    const Officer *p=&R.officer[steward-1u];
    return p->hired && (!p->dead || (filed && p->dead==UNREPORTED));
}

static uint8_t guarded_pressure(uint8_t site,uint8_t hazard,const HoursCover *cover)
{
    static const uint8_t patrol[]={2,11,3,13};
    static const uint8_t vocation[]={HV_MINE,HV_RAIL,HV_WARD,HV_RAIL};
    static const uint8_t skills[]={HS_LAMP_ROUND,HS_SCOUT_LINE,HS_WARD_HEARING,HS_NIGHT_WATCH};
    static const uint8_t patents[]={HX_VENTILATION,HX_TOTAL,HX_DIPLOMACY,HX_WATCH};
    uint8_t guard=2u*cover->grade+hours_security_guard(site,hazard,cover->works);
    if (employable(cover->steward,cover->filed)) {
        uint8_t slot=cover->steward-1u;
        uint8_t authority=cover->filed ? hours_leader_filed(slot,site) : campaign_ability(slot,site);
        uint8_t skill=hours_expected_talent(slot,site,skills[hazard]);
        guard+=limit(authority,6u)*(hours_leader_vocation(slot)==vocation[hazard] ? 2u : 1u);
        guard+=3u*skill;
    }
    if (cover->patrol) {
        guard+=patrol[hazard];
        if (hazard==HZ_WILDS) guard+=hours_level(HX_GUNNERY);
    }
    if (cover->relay && (hazard==HZ_WILDS || hazard==HZ_CRIME)) guard+=3u;
    if (hazard==HZ_DARK && cover->lantern) guard+=2u;
    if (patents[hazard]!=HX_TOTAL) guard+=2u*hours_level(patents[hazard]);
    int16_t open=(int16_t)hours_pressure(site,hazard)+hours_gear_exposure(cover->gear,hazard)-guard;
    if (cover->article) open+=hours_article_terms(cover->article,hazard);
    if (open<=0) return 0;
    return open>HOURS_CHANCES ? HOURS_CHANCES : (uint8_t)open;
}

static void estimate(uint8_t site,const HoursCover *cover,uint8_t *chances)
{
    uint16_t total=0;
    for (uint8_t h=0;h<HZ_COUNT;++h) {
        chances[h]=guarded_pressure(site,h,cover);
        total+=chances[h];
    }
    /* Each cause has its own contiguous interval. If their claims fill the
     * draw, scale the interval endpoints together so none can disappear
     * to an overflow or create a phantom quiet ticket from rounding. */
    if (total>HOURS_CHANCES) {
        uint16_t sum=0;
        uint8_t previous=0;
        for (uint8_t h=0;h<HZ_COUNT;++h) {
            sum+=chances[h];
            uint8_t end=(sum*HOURS_CHANCES)/total;
            chances[h]=end-previous;
            previous=end;
        }
    }
}

void hours_forecast(uint8_t site,const HoursCover *cover,uint8_t chances[HZ_COUNT]) MINE_BANKED
{
    if (site<TITLES) estimate(site,cover,chances);
    else memset(chances,0,HZ_COUNT);
}

uint8_t hours_quiet(const uint8_t chances[HZ_COUNT]) MINE_BANKED
{
    uint8_t quiet=HOURS_CHANCES;
    for (uint8_t h=0;h<HZ_COUNT;++h) quiet-=chances[h];
    return quiet;
}

/* Isolate the article's direct effect without moving a patron's standing
 * or exposing information the House has not yet received. */
void hours_article_forecast(uint8_t site,uint8_t article,uint8_t chances[HZ_COUNT]) MINE_BANKED
{
    HoursCover cover;
    hours_cover(site,1,&cover);
    cover.article=article;
    hours_forecast(site,&cover,chances);
}

uint8_t hours_risk(uint8_t site,uint8_t hazard) MINE_BANKED
{
    HoursCover cover;
    uint8_t chances[HZ_COUNT];
    if (site>=TITLES || hazard>=HZ_COUNT) return 0;
    hours_cover(site,0,&cover);
    estimate(site,&cover,chances);
    return chances[hazard];
}

uint8_t hours_risk_with(uint8_t site,uint8_t hazard,uint8_t works,uint8_t gear) MINE_BANKED
{
    HoursCover cover;
    uint8_t chances[HZ_COUNT];
    if (site>=TITLES || hazard>=HZ_COUNT) return 0;
    hours_cover(site,1,&cover);
    cover.works=works;
    cover.gear=gear;
    estimate(site,&cover,chances);
    return chances[hazard];
}

uint8_t hours_risk_band(uint8_t chances) MINE_BANKED
{
    if (!chances) return RISK_NONE;
    if (chances<=8u) return RISK_RARE;
    if (chances<=23u) return RISK_OCCASIONAL;
    if (chances<HOURS_CHANCES) return RISK_FREQUENT;
    return RISK_CONSTANT;
}

void hours_risk_text(uint8_t chances,char *out) MINE_BANKED
{
    strcpy(out,bands[hours_risk_band(chances)]);
}

uint8_t hours_hazard(uint8_t site,uint8_t known) MINE_BANKED
{
    if (site>=TITLES) return NONE;
    uint8_t tag=known ? HRS.threat[site]/25u : HRS.threat[site]%5u;
    return tag>=1u && tag<=HZ_COUNT ? tag-1u : NONE;
}

void hours_hazard_name(uint8_t site,uint8_t known,char *out) MINE_BANKED
{
    uint8_t hazard=hours_hazard(site,known);
    strcpy(out,hazard==NONE ? "" : hazards[hazard]);
}

/* The draft, posted letter and statement each need five values: the four
 * causes and an unattributed event. Three radix-five digits fit one byte. */
static void mark(uint8_t site,uint8_t tag)
{
    HRS.threat[site]=(HRS.threat[site]/5u)*5u+tag;
}

void hours_clear_risk(uint8_t site) MINE_BANKED
{
    if (site<TITLES) mark(site,0);
}

void hours_mail_risk(uint8_t site) MINE_BANKED
{
    uint8_t event=R.site[site].last;
    uint8_t tag=HRS.threat[site]%5u;
    if (event!=EV_GUARD && event!=EV_FIX && event!=EV_ESCALATE) tag=0;
    HRS.threat[site]=(HRS.threat[site]/25u)*25u+5u*tag+HRS.threat[site]%5u;
}

void hours_deliver_risk(uint8_t site) MINE_BANKED
{
    uint8_t pending=HRS.threat[site]%25u;
    HRS.threat[site]=pending+(pending/5u)*25u;
}

void hours_risk_dispatch(uint8_t site,uint8_t event,uint8_t fee) MINE_BANKED
{
    uint8_t current=HRS.threat[site]%5u;
    campaign_dispatch(site,event,fee);
    mark(site,current);
}

uint8_t hours_risk_fault(uint8_t site) MINE_BANKED
{
    if (site>=DISTRICT) return RUIN;
    if (site>=PITS) return STRIKE;
    uint8_t hazard=hours_hazard(site,0);
    return hazard==HZ_WILDS || hazard==HZ_CRIME ? RAID : BELT;
}

uint8_t hours_incident(uint8_t site,uint8_t defended) MINE_BANKED
{
    if (site>=TITLES || !R.site[site].owned) return HOURS_QUIET;
    HoursCover cover;
    uint8_t chances[HZ_COUNT];
    hours_cover(site,0,&cover);
    estimate(site,&cover,chances);
    if (cover.patrol) --R.site[site].patrol;

    uint8_t draw=campaign_random(HOURS_CHANCES), hazard=0;
    for (;hazard<HZ_COUNT;++hazard) {
        if (draw<chances[hazard]) break;
        draw-=chances[hazard];
    }
    if (hazard==HZ_COUNT) return HOURS_QUIET;

    uint8_t severity=1u+campaign_random(6u)+(hours_pressure(site,hazard)>=24u);
    uint8_t protection=0;
    severity=limit(severity,6u);
    if (hazard==HZ_WILDS || hazard==HZ_CRIME)
        protection=limit(defended&~HOURS_POSTED_GUARD,2u);
    if (hazard==HZ_WILDS && (defended&HOURS_POSTED_GUARD) &&
        severity<=1u+hours_level(HX_DISCIPLINE)) ++protection;
    if (hours_post_talent(site,HS_HIRED_GUARD)) ++protection;
    severity=severity>protection ? severity-protection : 0;
    if (severity || !R.site[site].last) mark(site,hazard+1u);
    return severity;
}
