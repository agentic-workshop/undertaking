#ifndef HOURS_RELICS_H
#define HOURS_RELICS_H

#include "campaign.h"

enum HoursRelicId {
    HR_FERRY_SIXPENCE, HR_STILL_CLOCK, HR_RED_THIMBLE,
    HR_DEAD_STAMP, HR_HUSH_PIPE, HR_NAME_CLAPPER,
    HR_HAZEL_PEG, HR_BLACK_OAK, HR_INQUEST_LANTERN,
    HR_WATER_KEY, HR_WHITE_MILEPOST, HR_PASSING_RING,
    HR_IRIS_PLATE, HR_BRASS_BOBBIN, HR_CENSUS_THIMBLE,
    HR_NIGHT_LAMP, HR_SILK_RECEIPT, HR_PEARL_LOCKET,
    HR_BLUE_TALLY, HR_FARE_CLIP, HR_BREATH_GLASS,
    HR_SECOND_SEAL, HR_PEW_KEY, HR_BRASS_WEIGHT,
    HR_RELIC_COUNT
};

enum HoursRelicEffect {
    HR_CASH, HR_CLOCK, HR_STOCK, HR_BOND, HR_WORK, HR_RITE,
    HR_LEVERAGE, HR_HEARING, HR_STANDING, HR_SUPPORT, HR_WAYBILL,
    HR_DEBT, HR_FINE
};
enum { HR_ANY_PIT=PLACES };

typedef struct {
    uint8_t kind, at, target, value, result;
} HoursRelicTerms;

uint8_t hours_relic_used(uint8_t id) MINE_BANKED;
uint8_t hours_relic_sane(void) MINE_BANKED;
void hours_relic_quote(uint8_t id,HoursRelicTerms *quote) MINE_BANKED;
uint8_t hours_relic_order(uint8_t id) MINE_BANKED;
uint8_t hours_relic_surety(uint8_t before) MINE_BANKED;
void hours_relic_elect(uint8_t before) MINE_BANKED;
uint8_t hours_relic_voice(uint8_t route) MINE_BANKED;
uint8_t hours_relic_resolve(uint8_t route) MINE_BANKED;
uint8_t hours_relic_rite(uint8_t route) MINE_BANKED;
void hours_page_relic(void) MINE_BANKED;
void hours_relic_article(uint8_t id) MINE_BANKED;
void hours_relic_review(uint8_t code,uint8_t id) MINE_BANKED;
void hours_relic_receipt(uint8_t id) MINE_BANKED;
uint8_t hours_relic_parley(uint8_t y) MINE_BANKED;
void hours_relic_ledger(void) MINE_BANKED;

#endif
