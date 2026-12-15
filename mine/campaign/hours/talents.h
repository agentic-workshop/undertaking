#ifndef HOURS_TALENTS_H
#define HOURS_TALENTS_H

#include "campaign.h"

enum HoursSkill {
    HS_EMPTY, HS_LAMP_ROUND, HS_SCOUT_LINE, HS_WARD_HEARING, HS_NIGHT_WATCH,
    HS_DRILL_ROSTER, HS_PETITION_DOCKET,
    HS_OPEN_BOOKS, HS_SHARED_TABLE, HS_HIRED_GUARD, HS_CARGO_TALLY,
    HS_WAGE_BOOK, HS_SECOND_SURVEY, HS_TOTAL,
    HS_CLEAR_DRILL=15
};
enum HoursSkillStatus { HS_SET, HS_READY, HS_RANK, HS_LEVEL, HS_TECH, HS_VOCATION, HS_INVALID };
enum HoursSkillPost { HS_HOLDING, HS_MINE, HS_OUTSIDE, HS_WARD, HS_VOICE, HS_PURSE, HS_SERVICE };
enum HoursSkillText { HS_NAME, HS_EFFECT, HS_DETAIL };
enum { HOURS_SKILL_LINE=32, HOURS_SKILLS_PER_TAB=6, HOURS_SKILLS_PER_LEAF=3 };

/* One Order in the low nibble and one Drill in the high nibble. */
#define HOURS_KIT_ARG(slot,skill) (((slot)<<4)|(skill))

typedef struct {
    uint8_t post, rank, level, tech, patent, vocations, profile, strength;
} HoursSkillRule;

uint8_t hours_skill_sane(void) MINE_BANKED;
uint8_t hours_skill_selected(uint8_t slot,uint8_t drill) MINE_BANKED;
uint8_t hours_skill_status(uint8_t slot,uint8_t skill) MINE_BANKED;
uint8_t hours_skill_posted(uint8_t slot,uint8_t skill) MINE_BANKED;
uint8_t hours_post_talent(uint8_t site,uint8_t skill) MINE_BANKED;
uint8_t hours_office_talent(uint8_t office,uint8_t skill) MINE_BANKED;
/* Forecasts may use filed knowledge of an officer awaiting a loss report. */
uint8_t hours_filed_talent(uint8_t slot,uint8_t skill) MINE_BANKED;
/* Evaluate a specific proposed holding, independently of current assignment. */
uint8_t hours_expected_talent(uint8_t slot,uint8_t site,uint8_t skill) MINE_BANKED;
uint8_t hours_equip_quote(uint8_t arg) MINE_BANKED;

void hours_skill_rule(uint8_t skill,HoursSkillRule *rule) MINE_BANKED;
void hours_skill_text(uint8_t skill,uint8_t field,char *out) MINE_BANKED;
void hours_talent_review(uint8_t code,uint8_t arg) MINE_BANKED;
void hours_skill_article(uint8_t skill) MINE_BANKED;

#endif
