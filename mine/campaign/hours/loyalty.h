#ifndef HOURS_LOYALTY_H
#define HOURS_LOYALTY_H

#include "campaign.h"

enum HoursConductOrder {
    HCT_COMMAND, HCT_BOOKS, HCT_STEWARD, HCT_PRAISE, HCT_AUDIT, HCT_COUNT
};
enum { HOURS_LESSONS=7u };
#define HOURS_TRAIN_ARG(slot,kind) ((uint8_t)(((kind)<<4)|(slot)))

typedef struct {
    uint8_t cost, loyalty, corruption, training;
} HoursTrainingQuote;

int8_t hours_loyalty_effect(uint8_t slot) MINE_BANKED;
int8_t hours_loyalty_estimate(uint8_t slot) MINE_BANKED;
void hours_loyalty_promote(uint8_t slot) MINE_BANKED;
uint8_t hours_training_quote(uint8_t arg,HoursTrainingQuote *quote) MINE_BANKED;
void hours_training_review(uint8_t code,uint8_t arg) MINE_BANKED;
void hours_training_receipt(uint8_t code,uint8_t arg) MINE_BANKED;

#endif
