#ifndef HOURS_RESEARCH_H
#define HOURS_RESEARCH_H

uint8_t hours_tech_flags(void) MINE_BANKED;
void hours_import_tech(uint8_t flags) MINE_BANKED;
void hours_sync_college(void) MINE_BANKED;
uint8_t hours_research_check(uint8_t tech) MINE_BANKED;
uint8_t hours_research_prereq(uint8_t tech) MINE_BANKED;
uint8_t hours_research_minimum(uint8_t tech) MINE_BANKED;

/* A name buffer needs at least 12 bytes, including its terminator. */
void hours_research_name(uint8_t tech, char *name) MINE_BANKED;
void hours_science_caption(uint8_t y) MINE_BANKED;
void hours_research_review(uint8_t code,uint8_t arg) MINE_BANKED;

#endif
