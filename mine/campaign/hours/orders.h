#ifndef HOURS_ORDERS_H
#define HOURS_ORDERS_H

#include "campaign.h"

/* Low three bits name the job. Bit 3 is given only by the Standing tab.
 * A Build 001 order with no flag still ends after one installation. */
#define HP_STANDING 8u
#define HP_BASE(mode) ((mode)&7u)
#define HOURS_BID_REF(pit) ((pit)|0x80u)
#define HOURS_PLAN_ARG(pit,mode) (((pit)<<4)|(mode))

enum HoursPlanResult {
    HPO_NONE, HPO_PROGRESS, HPO_SIGNED, HPO_DONE, HPO_REVOKED,
    HPO_OFFICER, HPO_DEBT, HPO_PLANT, HPO_CREW, HPO_FUEL,
    HPO_CASH, HPO_BUDGET, HPO_LIMIT, HPO_EMPTY, HPO_TECH,
    HPO_WATER, HPO_STONE, HPO_ROUTE, HPO_RISK, HPO_RESERVE,
    HPO_RUNNING, HPO_STAFFED, HPO_EXHAUSTED
};

enum { HOURS_PLAN_REPAIR=B_COUNT, HOURS_PLAN_HEW, HOURS_PLAN_POST, HOURS_PLAN_HOUSE_FLOOR=12u };

enum {
    HPD_SAVING_MASK=0x1fu, HPD_JOB_SAVES=0x20u, HPD_WET_JOB=0x40u, HPD_WET_PLAN=0x80u
};

typedef struct {
    uint8_t result, work, x, y, target_x, target_y, cost;
    uint8_t drainage; /* HPD flags and the next rank's saving on the whole plan. */
    uint16_t total;
} HoursPlanQuote;

uint8_t hours_plan_cap(uint8_t mode) MINE_BANKED;
uint8_t hours_plan_pending(uint8_t pit) MINE_BANKED;
void hours_plan_recall(void) MINE_BANKED;
void hours_plan_quote(uint8_t pit,uint8_t mode,uint8_t budget,HoursPlanQuote *quote) MINE_BANKED;
uint8_t hours_plan_review(uint8_t code,uint8_t arg) MINE_BANKED;
void hours_plan_receipt(uint8_t code,uint8_t arg) MINE_BANKED;

#endif
