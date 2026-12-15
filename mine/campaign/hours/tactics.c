#include "type.h"
#include "leaders.h"
#include "research.h"
#include "talents.h"

static const char *const ranks[]={"Retained","Lieutenant","Captain","Principal"};
static const char *const vocations[]={"Mine","Rail","Ward"};
static const char *const profiles[]={"Practical","Trackwise","Tactful","Methodical","Stubborn","Restless"};
static const char *const posts[]={"a holding","a mine","a mine or railway","a ward",
                                 "House Envoy","Keeper of the Purse","a post or office"};

static void skill_line(uint8_t y,uint8_t skill,uint8_t field)
{
    char text[HOURS_SKILL_LINE];
    hours_skill_text(skill,field,text);
    add(y,text);
}

static void patent_line(uint8_t y,const HoursSkillRule *rule)
{
    static const char *const ranks[]={"0","I","II","III","IV","V"};
    char name[16];
    hours_research_name(rule->tech,name);
    add(y,name);
    add(y," "); add(y,ranks[rule->patent]);
}

static void vocation_line(uint8_t y,const HoursSkillRule *rule)
{
    uint8_t begun=0;
    for (uint8_t v=0;v<HV_COUNT;++v) {
        if (!(rule->vocations&(1u<<v))) continue;
        if (begun) add(y," / ");
        add(y,vocations[v]);
        begun=1;
    }
    add(y," or "); add(y,profiles[rule->profile]);
}

static void gate_line(uint8_t y,uint8_t status,const HoursSkillRule *rule)
{
    switch (status) {
    case HS_RANK:
        hint(y,"Promotion needed: "); add(y,ranks[rule->rank]);
        break;
    case HS_LEVEL:
        hint(y,"Service level needed: "); num(y,rule->level);
        break;
    case HS_TECH:
        option(y,PG_TECHNIQUE,rule->tech,"Study "); patent_line(y,rule);
        break;
    case HS_VOCATION:
        hint(y,"Needs "); vocation_line(y,rule);
        break;
    default:
        hint(y,"No officer available.");
        break;
    }
}

static void skill_card(uint8_t y,uint8_t slot,uint8_t skill)
{
    HoursSkillRule rule;
    hours_skill_rule(skill,&rule);
    uint8_t status=hours_skill_status(slot,skill);
    option(y,PG_MANUAL,HI_SKILL_BASE+skill,"[i] "); skill_line(y,skill,HS_NAME);
    skill_line(y+1u,skill,HS_EFFECT);
    if (status==HS_READY) {
        review(y+2u,ACT_POLICY,HOURS_KIT_ARG(slot,skill),"Review selection");
    } else if (status==HS_SET) {
        uint8_t posted=hours_skill_posted(slot,skill);
        hint(y+2u,posted ? "Set and in service" : "Set. Needs ");
        if (!posted) add(y+2u,posts[rule.post]);
    } else gate_line(y+2u,status,&rule);
}

void hours_page_tactics(void) MINE_BANKED
{
    uint8_t slot=U.ref, drill=U.tab!=0;
    if (slot>=STAFF || !R.officer[slot].hired || R.officer[slot].dead==DEAD) {
        headline(1,"TACTICAL KIT");
        row(4,"No officer available.");
        option(6,PG_OFFICERS,0,"Open the roster");
        return;
    }
    char name[HOURS_NAME_LENGTH];
    hours_name(slot,name);
    headline(1,name);
    uint8_t skill=hours_skill_selected(slot,drill);
    if (skill) {
        option(2,PG_MANUAL,HI_SKILL_BASE+skill,"[i] Current: "); skill_line(2,skill,HS_NAME);
        review(3,ACT_POLICY,HOURS_KIT_ARG(slot,drill ? HS_CLEAR_DRILL : HS_EMPTY),"Review removal");
    } else gold(2,drill ? "Drill slot vacant" : "Order slot vacant");
    uint8_t first=(drill ? HS_OPEN_BOOKS : HS_LAMP_ROUND)+U.leaf*HOURS_SKILLS_PER_LEAF;
    for (uint8_t i=0;i<HOURS_SKILLS_PER_LEAF;++i) skill_card(5u+4u*i,slot,first+i);
}

void hours_talent_review(uint8_t code,uint8_t arg) MINE_BANKED
{
    if (code!=ACT_POLICY) return;
    uint8_t slot=arg>>4, skill=arg&15u;
    if (hours_equip_quote(arg)!=OKAY) {
        gold(5,"Selection no longer available.");
        return;
    }
    uint8_t drill=skill>=HS_OPEN_BOOKS;
    uint8_t previous=hours_skill_selected(slot,drill);
    char name[HOURS_NAME_LENGTH];
    hours_name(slot,name);
    gold(4,name);
    row(5,drill ? "Current drill: " : "Current order: "); skill_line(5,previous,HS_NAME);
    if (skill==HS_EMPTY || skill==HS_CLEAR_DRILL) {
        gold(7,"Leave this slot vacant.");
    } else {
        gold(7,"Set "); skill_line(7,skill,HS_NAME);
        skill_line(8,skill,HS_EFFECT);
        if (!hours_skill_posted(slot,skill)) {
            HoursSkillRule rule;
            hours_skill_rule(skill,&rule);
            hint(9,"Post needed: "); add(9,posts[rule.post]);
        }
    }
    row(11,drill ? "Current order stays set." : "Current drill stays set.");
    row(12,"House fee $0");
}

void hours_skill_article(uint8_t skill) MINE_BANKED
{
    if (!skill || skill>=HS_TOTAL) {
        headline(1,"TACTICAL KIT");
        row(4,"Fit one order and one drill.");
        row(5,"Fit earned skills at no cost.");
        return;
    }
    HoursSkillRule rule;
    hours_skill_rule(skill,&rule);
    headline(1,""); skill_line(1,skill,HS_NAME);
    gold(3,skill>=HS_OPEN_BOOKS ? "Drill slot" : "Order slot");
    skill_line(4,skill,HS_EFFECT);
    skill_line(5,skill,HS_DETAIL);
    row(6,"Post: "); add(6,posts[rule.post]);
    if (skill==HS_CARGO_TALLY) {
        row(7,"Away work adds 0-1 ore or $2.");
        hint(13,"Relay transfer fee falls by $4.");
    }
    gold(8,"Requirements");
    row(9,"Rank: "); add(9,ranks[rule.rank]);
    row(10,"Service level: "); num(10,rule.level);
    row(11,"Patent: "); patent_line(11,&rule);
    vocation_line(12,&rule);
    hint(14,"Fit from the officer's kit.");
}
