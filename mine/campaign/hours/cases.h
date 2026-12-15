#ifndef HOURS_CASES_H
#define HOURS_CASES_H

#include "campaign.h"

enum {
    CASE_CYCLES=4, CASE_PER_CYCLE=6, CASE_STAGES=3, CASE_STEPS=5,
    CASE_FIRST_VERDICT=3, CASE_CLOSED=4, CASE_LAST_VERDICT=5,
    CASE_TEXT_BYTES=40, CASE_COPY_LINES=3
};

#define HOURS_CASE_ARG(id, step) ((uint8_t)((id)|((step)<<5)))

enum HoursCaseWorld {
    CASE_FREE, CASE_OWNED, CASE_TECH, CASE_VOTES, CASE_CHARTER,
    CASE_CHAPEL, CASE_PITS, CASE_ROUTE
};

enum HoursCaseCopy {
    CASE_TITLE, CASE_RUMOR, CASE_RIVAL, CASE_RELIC,
    CASE_LABEL, CASE_BRIEF, CASE_RESULT, CASE_RULE
};

typedef struct {
    uint8_t at, cash, good, amount;
    uint8_t world, evidence, faction, standing;
    uint8_t link, minimum, aid, verdict, discount, archives;
    uint8_t patron[2];
    int8_t change[2];
} HoursCaseRule;

/* Data banks copy into the caller's RAM. No cartridge text pointers cross banks. */
void hours_docket_bell(uint8_t id,uint8_t field,uint8_t step,uint8_t line,void *out) MINE_BANKED;
void hours_docket_stag(uint8_t id,uint8_t field,uint8_t step,uint8_t line,void *out) MINE_BANKED;
void hours_docket_moth(uint8_t id,uint8_t field,uint8_t step,uint8_t line,void *out) MINE_BANKED;
void hours_docket_petitions(uint8_t id,uint8_t field,uint8_t step,uint8_t line,void *out) MINE_BANKED;
void hours_case_text(uint8_t id,uint8_t field,uint8_t step,uint8_t line,char *out) MINE_BANKED;
void hours_case_relic_name(uint8_t id,char *out) MINE_BANKED;
void hours_case_rule(uint8_t id,uint8_t step,HoursCaseRule *out) MINE_BANKED;
uint8_t hours_case_price(const HoursCaseRule *rule) MINE_BANKED;
uint8_t hours_case_check(uint8_t arg) MINE_BANKED;
void hours_case_caption(uint8_t y) MINE_BANKED;
void hours_case_review(uint8_t code,uint8_t arg) MINE_BANKED;
void hours_case_receipt(uint8_t arg) MINE_BANKED;

#endif
