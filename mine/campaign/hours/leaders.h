#ifndef HOURS_LEADERS_H
#define HOURS_LEADERS_H

#include "campaign.h"

/* Officers are addressed by seat 0..11, rules by NONE. From the Staff
 * tab the office is known before the player chooses an officer. */
enum { HOUSE_ROLE=16, ROLE_PAGE_SIZE=6 };
uint8_t hours_role_pages(void) MINE_BANKED;

enum LeaderVocation { HV_MINE, HV_RAIL, HV_WARD, HV_COUNT };
enum { HALL_PORTRAITS=HV_COUNT, HALL_SITTERS=7 };
enum LeaderQuirk { HQ_PRACTICAL, HQ_TRACKWISE, HQ_TACTFUL, HQ_METHODICAL,
                   HQ_STUBBORN, HQ_RESTLESS, HQ_COUNT };
enum LeaderDisposition { HDV_NONE, HDV_PITWISE, HDV_SHAFT, HDV_YARD,
                         HDV_WIRE, HDV_WARD, HDV_CHAMBER, HDV_COUNT };
enum LeaderText { HL_NAME, HL_ORIGIN, HL_HISTORY };
enum { HOURS_NAME_LENGTH=16, HOURS_PROFILE_LENGTH=29, HOURS_ARCHIVED_NAME=128 };
enum { HOURS_SPECIALTY_MASK=15, HOURS_DISPOSITION_SHIFT=4, HOURS_REGENCY_WORK=HV_COUNT,
       HOURS_VETERAN_XP=48 };

uint8_t hours_candidate_vocation(uint8_t id) MINE_BANKED;
uint8_t hours_candidate_at(uint8_t vocation,uint8_t position) MINE_BANKED;
uint8_t hours_candidate_fee(uint8_t id) MINE_BANKED;
uint8_t hours_candidate_grade(uint8_t id) MINE_BANKED;
uint8_t hours_candidate_quirk(uint8_t id) MINE_BANKED;
void hours_candidate_text(uint8_t id,uint8_t field,char *out) MINE_BANKED;
uint8_t hours_candidate_signed(uint8_t id) MINE_BANKED;
uint8_t hours_candidate_seat(uint8_t id) MINE_BANKED;
uint8_t hours_free_seats(void) MINE_BANKED;
uint8_t hours_retirement_check(uint8_t slot) MINE_BANKED;
uint8_t hours_appointment(uint8_t slot) MINE_BANKED;
uint8_t hours_is_shaw(uint8_t officer) MINE_BANKED;
void hours_leader_lost(uint8_t slot) MINE_BANKED;
uint8_t hours_office_filed(uint8_t office) MINE_BANKED;

uint8_t hours_level_earned(uint8_t slot) MINE_BANKED;
uint8_t hours_quirk(uint8_t slot) MINE_BANKED;
void hours_disposition_work(uint8_t disposition,uint8_t *gain,uint8_t *loss) MINE_BANKED;
uint8_t hours_leader_vocation(uint8_t slot) MINE_BANKED;
uint8_t hours_leader_filed(uint8_t slot,uint8_t site) MINE_BANKED;
uint8_t hours_rank_cost(uint8_t slot) MINE_BANKED;
uint8_t hours_rank_need(uint8_t slot) MINE_BANKED;
uint8_t hours_career_order(uint8_t code,uint8_t arg) MINE_BANKED;
void hours_leader_service(uint8_t slot,uint8_t site,uint8_t amount) MINE_BANKED;
uint8_t hours_leader_review(uint8_t code,uint8_t arg) MINE_BANKED;
void hours_retainer(uint8_t id,uint8_t seat) MINE_BANKED;

#endif
