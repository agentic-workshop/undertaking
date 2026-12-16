#ifndef HOUSE_HOURS_H
#define HOUSE_HOURS_H
#include "glossary.h"
#define HRS (R.hours)
#define HOURS_ASSIGN(site,slot) (((site)<<4)|(slot))
#define HOURS_RULES 15u

void hours_init(uint8_t legacy) MINE_BANKED;
void hours_after_load(void) MINE_BANKED;
uint8_t hours_sane(void) MINE_BANKED;
uint8_t hours_act(uint8_t code,uint8_t arg) MINE_BANKED;
void hours_shift(void) MINE_BANKED;
uint8_t hours_mix(uint16_t deed,uint8_t key,uint8_t stream) MINE_BANKED;
void hours_page(void) MINE_BANKED;
uint8_t hours_tabs(uint8_t page,uint8_t ref) MINE_BANKED;
uint8_t hours_chunks(uint8_t page,uint8_t ref,uint8_t tab) MINE_BANKED;
void hours_review(uint8_t code,uint8_t arg) MINE_BANKED;
uint8_t hours_canvass_review(uint8_t ward) MINE_BANKED;
void hours_receipt(uint8_t code,uint8_t arg) MINE_BANKED;
void hours_caption(uint8_t y,uint8_t tag) MINE_BANKED;
uint8_t hours_level(uint8_t tech) MINE_BANKED;
void hours_apply_tech(void) MINE_BANKED;
void hours_leaders_init(uint8_t legacy) MINE_BANKED;
void hours_leaders_shift(void) MINE_BANKED;
uint8_t hours_leader_order(uint8_t code,uint8_t arg) MINE_BANKED;
uint8_t hours_leader_bonus(uint8_t slot,uint8_t site) MINE_BANKED;
void hours_name(uint8_t slot,char *out) MINE_BANKED;
const char *hours_person(uint8_t index) MINE_BANKED;
void hours_candidate_name(uint8_t id,char *out) MINE_BANKED;
uint8_t hours_office(uint8_t office) MINE_BANKED;
uint8_t hours_standing(uint8_t faction) MINE_BANKED;
void hours_repute(uint8_t faction,int8_t delta) MINE_BANKED;
uint8_t hours_favour(uint8_t faction) MINE_BANKED;
void hours_politics(uint8_t code,uint8_t arg) MINE_BANKED;
uint8_t hours_risk(uint8_t site,uint8_t hazard) MINE_BANKED;
uint8_t hours_incident(uint8_t site,uint8_t defended) MINE_BANKED;
uint8_t hours_loyalty_bonus(uint8_t slot) MINE_BANKED;
void hours_loyalty_shift(void) MINE_BANKED;
uint8_t hours_training(uint8_t arg) MINE_BANKED;
uint8_t hours_secure(uint8_t arg) MINE_BANKED;
uint8_t hours_gear(uint8_t arg) MINE_BANKED;
uint8_t hours_research(uint8_t tech) MINE_BANKED;
uint8_t hours_research_cost(uint8_t tech) MINE_BANKED;
uint8_t hours_research_gate(uint8_t tech) MINE_BANKED;
uint8_t hours_talent(uint8_t slot,uint8_t skill) MINE_BANKED;
uint8_t hours_equip(uint8_t arg) MINE_BANKED;
void hours_plans(void) MINE_BANKED;
uint8_t hours_plan_order(uint8_t code,uint8_t arg) MINE_BANKED;
uint8_t hours_crew_order(uint8_t code,uint8_t arg) MINE_BANKED;
void hours_crew_init(uint8_t id,uint8_t legacy) MINE_BANKED;
void hours_crew_fetch(uint8_t id) MINE_BANKED;
void hours_crew_archive(uint8_t id) MINE_BANKED;
uint8_t hours_staffed(uint8_t pit,uint8_t index) MINE_BANKED;
uint8_t hours_fuel_price(void) MINE_BANKED;
void hours_market(void) MINE_BANKED;
void hours_region(void) MINE_BANKED;
uint8_t hours_region_order(uint8_t arg) MINE_BANKED;
void hours_spend_time(uint8_t quarters) MINE_BANKED;
uint8_t hours_time(uint8_t code,uint8_t arg) MINE_BANKED;
uint8_t hours_case_order(uint8_t arg) MINE_BANKED;
uint8_t hours_relic(uint8_t id) MINE_BANKED;
uint8_t hours_award(uint8_t id,uint8_t choice) MINE_BANKED;
void hours_portrait(uint8_t candidate) MINE_BANKED;
uint8_t hours_rock(uint16_t seed,uint8_t x,uint8_t y) MINE_BANKED;
uint8_t hours_coal(uint16_t seed,uint8_t x,uint8_t y) MINE_BANKED;

void hours_page_cabinet(void) MINE_BANKED;
void hours_page_roster(void) MINE_BANKED;
void hours_page_leaders(void) MINE_BANKED;
void hours_page_factions(void) MINE_BANKED;
void hours_page_market(void) MINE_BANKED;
void hours_page_plans(void) MINE_BANKED;
void hours_page_crews(void) MINE_BANKED;
void hours_page_cases(void) MINE_BANKED;
void hours_page_treasury(void) MINE_BANKED;
void hours_page_manual(void) MINE_BANKED;
void hours_page_sheets(void) MINE_BANKED;
void hours_page_risk(void) MINE_BANKED;
void hours_page_training(void) MINE_BANKED;
void hours_page_security(void) MINE_BANKED;
void hours_page_science(void) MINE_BANKED;
void hours_page_region(void) MINE_BANKED;
void hours_page_tactics(void) MINE_BANKED;
#endif
