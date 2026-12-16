#include "campaign.h"
#include "engineering.h"

/* Keep the Discipline rank in Haulage's high nibble so the field cache
 * occupies the same fixed WRAM as the eight engineering patents. */
static uint8_t field_level[HX_VENTILATION + 1u];

uint8_t hours_field_level(uint8_t tech) MINE_BANKED
{
    if (tech == HX_DISCIPLINE) return field_level[HX_HAULAGE] >> 4;
    return tech < sizeof field_level ? field_level[tech] & 15u : 0;
}

void hours_field_sync(void) MINE_BANKED
{
    uint8_t old = campaign_bank(BOOK_BANK, 0);
    for (uint8_t tech = 0; tech < sizeof field_level; ++tech) {
        uint8_t rank = R.hours.science[tech];
        field_level[tech] = rank > HOURS_LEVELS ? HOURS_LEVELS : rank;
    }
    uint8_t discipline = R.hours.science[HX_DISCIPLINE];
    if (discipline > HOURS_LEVELS) discipline = HOURS_LEVELS;
    field_level[HX_HAULAGE] |= discipline << 4;
    campaign_bank(old, 0);
}

uint8_t hours_drill_ticks(uint8_t rate) MINE_BANKED
{
    if (house.condition == WORKING) return rate - field_level[HX_EXTRACTION];
    return rate;
}

#if !defined(MINE_HOST)
#include "menu/meter.inc"
#endif
