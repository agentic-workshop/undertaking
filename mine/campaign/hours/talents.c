#include "talents.h"
#include "leaders.h"
#include <string.h>

#define MINE_VOCATION (1u<<HV_MINE)
#define RAIL_VOCATION (1u<<HV_RAIL)
#define WARD_VOCATION (1u<<HV_WARD)

/* A related disposition opens a second path into a skill. Experience,
 * promotion and the House's patent remain necessary on either path. */
static const HoursSkillRule rules[HS_TOTAL]={
    {0,0,0,0,0,0,0,0},
    {HS_MINE,1,1,HX_VENTILATION,1,MINE_VOCATION,HQ_METHODICAL,2},
    {HS_OUTSIDE,1,1,HX_GUNNERY,1,RAIL_VOCATION,HQ_TRACKWISE,2},
    {HS_WARD,1,1,HX_DIPLOMACY,1,WARD_VOCATION,HQ_TACTFUL,2},
    {HS_HOLDING,1,1,HX_WATCH,1,RAIL_VOCATION|WARD_VOCATION,HQ_RESTLESS,1},
    {HS_MINE,2,3,HX_EXTRACTION,2,MINE_VOCATION,HQ_PRACTICAL,1},
    {HS_VOICE,2,3,HX_PATRONAGE,2,WARD_VOCATION,HQ_TACTFUL,1},
    {HS_SERVICE,1,1,HX_ACCOUNTING,1,RAIL_VOCATION|WARD_VOCATION,HQ_METHODICAL,2},
    {HS_SERVICE,1,1,HX_MENTORING,1,MINE_VOCATION|WARD_VOCATION,HQ_TACTFUL,2},
    {HS_HOLDING,2,3,HX_GUNNERY,2,MINE_VOCATION|RAIL_VOCATION,HQ_PRACTICAL,1},
    {HS_HOLDING,2,3,HX_LOGISTICS,2,RAIL_VOCATION,HQ_TRACKWISE,1},
    {HS_PURSE,2,3,HX_ACCOUNTING,2,RAIL_VOCATION|WARD_VOCATION,HQ_METHODICAL,1},
    {HS_MINE,1,2,HX_SURVEY,2,MINE_VOCATION,HQ_METHODICAL,2}
};

typedef struct {
    char name[17], effect[HOURS_SKILL_LINE], detail[HOURS_SKILL_LINE];
} SkillText;

static const SkillText words[HS_TOTAL]={
    {"Vacant","No skill set.","Choose an earned skill."},
    {"Lamp Round","Up to 6 fewer Dark tickets.","Draws use 64 tickets."},
    {"Scout Line","Up to 6 fewer Wilds tickets.","Draws use 64 tickets."},
    {"Ward Hearing","Up to 6 fewer Politics tickets.","Draws use 64 tickets."},
    {"Night Watch","Up to 3 fewer Crime tickets.","Draws use 64 tickets."},
    {"Drill Roster","Adds 1 ore to staffed work.","Applies during away shifts."},
    {"Petition Docket","Paid audience: +1 standing.","Amends use the ordinary terms."},
    {"Open Books","Resists 2 corruption a shift.","Crisis can still add 1 or more."},
    {"Shared Table","Adds 2 loyalty a shift.","Deductions can still apply."},
    {"Hired Guard","Reduces incident force by 1.","May prevent damage entirely."},
    {"Cargo Tally","Runs a fitted loading crane.","Needs an open holding."},
    {"Wage Book","Fault repairs cost $1 less.","Applies to bills above $1."},
    {"Second Survey","Tunnel or sink plans: -$2.","Each order costs at least $1."}
};

static uint8_t retained(uint8_t slot,uint8_t filed)
{
    if (slot>=STAFF || !R.officer[slot].hired) return 0;
    uint8_t condition=R.officer[slot].dead;
    return condition==ALIVE || (filed && condition==UNREPORTED);
}

static uint8_t is_drill(uint8_t skill)
{
    return skill>=HS_OPEN_BOOKS;
}

static uint8_t selected(uint8_t slot,uint8_t drill)
{
    uint8_t kit=HRS.kit[slot];
    return drill ? kit>>4 : kit&15u;
}

static uint8_t gate(uint8_t slot,const HoursSkillRule *rule)
{
    if (HRS.leader[slot].rank<rule->rank) return HS_RANK;
    if (hours_level_earned(slot)<rule->level) return HS_LEVEL;
    if (hours_level(rule->tech)<rule->patent) return HS_TECH;
    if (!(rule->vocations&(1u<<hours_leader_vocation(slot))) &&
        hours_quirk(slot)!=rule->profile) return HS_VOCATION;
    return HS_READY;
}

static uint8_t matches_holding(uint8_t site,uint8_t post)
{
    if (site==CITY_COUNCIL) return post==HS_SERVICE;
    if (site>=TITLES || !R.site[site].owned) return 0;
    switch (post) {
    case HS_HOLDING:
    case HS_SERVICE: return 1;
    case HS_MINE: return site<PITS;
    case HS_OUTSIDE: return site<DISTRICT;
    case HS_WARD: return site>=DISTRICT;
    default: return 0;
    }
}

static uint8_t booked_office(uint8_t office,uint8_t filed)
{
    return filed ? HRS.office[office] : hours_office(office);
}

static uint8_t matches_post(uint8_t slot,uint8_t post,uint8_t filed)
{
    uint8_t seat=slot+1u;
    switch (post) {
    case HS_VOICE: return booked_office(HO_VOICE,filed)==seat;
    case HS_PURSE: return booked_office(HO_PURSE,filed)==seat;
    case HS_SERVICE:
        for (uint8_t office=0;office<HOURS_POSTS;++office)
            if (booked_office(office,filed)==seat) return 1;
        break;
    }
    return matches_holding(hours_appointment(slot),post);
}

uint8_t hours_skill_sane(void) MINE_BANKED
{
    for (uint8_t slot=0;slot<STAFF;++slot) {
        uint8_t order=selected(slot,0), drill=selected(slot,1);
        if (order>=HS_OPEN_BOOKS || (drill && (drill<HS_OPEN_BOOKS || drill>=HS_TOTAL))) return 0;
    }
    return 1;
}

uint8_t hours_skill_selected(uint8_t slot,uint8_t drill) MINE_BANKED
{
    return slot<STAFF && R.officer[slot].hired ? selected(slot,drill) : HS_EMPTY;
}

uint8_t hours_skill_status(uint8_t slot,uint8_t skill) MINE_BANKED
{
    if (!retained(slot,1) || !skill || skill>=HS_TOTAL) return HS_INVALID;
    uint8_t status=gate(slot,&rules[skill]);
    return status==HS_READY && selected(slot,is_drill(skill))==skill ? HS_SET : status;
}

uint8_t hours_skill_posted(uint8_t slot,uint8_t skill) MINE_BANKED
{
    return retained(slot,1) && skill && skill<HS_TOTAL && matches_post(slot,rules[skill].post,1);
}

static uint8_t trained(uint8_t slot,uint8_t skill,uint8_t filed)
{
    return retained(slot,filed) && skill && skill<HS_TOTAL &&
           selected(slot,is_drill(skill))==skill && gate(slot,&rules[skill])==HS_READY;
}

uint8_t hours_talent(uint8_t slot,uint8_t skill) MINE_BANKED
{
    if (!trained(slot,skill,0) || !matches_post(slot,rules[skill].post,0)) return 0;
    return rules[skill].strength;
}

uint8_t hours_filed_talent(uint8_t slot,uint8_t skill) MINE_BANKED
{
    if (!trained(slot,skill,1) || !matches_post(slot,rules[skill].post,1)) return 0;
    return rules[skill].strength;
}

uint8_t hours_expected_talent(uint8_t slot,uint8_t site,uint8_t skill) MINE_BANKED
{
    if (!trained(slot,skill,1) || !matches_holding(site,rules[skill].post)) return 0;
    return rules[skill].strength;
}

uint8_t hours_post_talent(uint8_t site,uint8_t skill) MINE_BANKED
{
    if (site>=TITLES || !R.site[site].officer) return 0;
    if (!trained(R.site[site].officer-1u,skill,0) || !matches_holding(site,rules[skill].post)) return 0;
    return rules[skill].strength;
}

uint8_t hours_office_talent(uint8_t office,uint8_t skill) MINE_BANKED
{
    if (office>=HOURS_POSTS || !skill || skill>=HS_TOTAL) return 0;
    uint8_t post=rules[skill].post;
    if (post!=HS_SERVICE && !(office==HO_VOICE && post==HS_VOICE) &&
        !(office==HO_PURSE && post==HS_PURSE)) return 0;
    uint8_t seat=hours_office(office);
    return seat ? hours_talent(seat-1u,skill) : 0;
}

uint8_t hours_equip_quote(uint8_t arg) MINE_BANKED
{
    uint8_t seat=arg>>4, skill=arg&15u;
    if (!retained(seat,1)) return NO_OFFICER;
    if (!skill || skill==HS_CLEAR_DRILL)
        return selected(seat,is_drill(skill)) ? OKAY : ALREADY;
    uint8_t status=hours_skill_status(seat,skill);
    switch (status) {
    case HS_SET: return ALREADY;
    case HS_READY: return OKAY;
    case HS_TECH: return NEED_TECH;
    case HS_INVALID: return BAD_SITE;
    default: return NOT_READY;
    }
}

uint8_t hours_equip(uint8_t arg) MINE_BANKED
{
    uint8_t result=hours_equip_quote(arg);
    if (result!=OKAY) return result;
    uint8_t seat=arg>>4, skill=arg&15u;
    uint8_t drill=is_drill(skill);
    if (skill==HS_CLEAR_DRILL) skill=HS_EMPTY;
    HRS.kit[seat]=drill ? (HRS.kit[seat]&15u)|(skill<<4) : (HRS.kit[seat]&240u)|skill;
    R.act_value=skill;
    return OKAY;
}

void hours_skill_rule(uint8_t skill,HoursSkillRule *rule) MINE_BANKED
{
    *rule=rules[skill<HS_TOTAL ? skill : HS_EMPTY];
}

void hours_skill_text(uint8_t skill,uint8_t field,char *out) MINE_BANKED
{
    const SkillText *word=&words[skill<HS_TOTAL ? skill : HS_EMPTY];
    strcpy(out,field==HS_DETAIL ? word->detail : field==HS_EFFECT ? word->effect : word->name);
}
