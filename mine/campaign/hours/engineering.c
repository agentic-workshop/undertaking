#include "campaign.h"
#include "engineering.h"

/* The other patents are only consulted with the deed book mapped. */
static uint8_t field_level[HX_VENTILATION + 1u];

uint8_t hours_field_level(uint8_t tech) MINE_BANKED
{
    return tech < sizeof field_level ? field_level[tech] : 0;
}

void hours_field_sync(void) MINE_BANKED
{
    uint8_t old = campaign_bank(BOOK_BANK, 0);
    for (uint8_t tech = 0; tech < sizeof field_level; ++tech) {
        uint8_t rank = R.hours.science[tech];
        field_level[tech] = rank > HOURS_LEVELS ? HOURS_LEVELS : rank;
    }
    campaign_bank(old, 0);
}

uint8_t hours_drill_ticks(uint8_t rate) MINE_BANKED
{
    if (house.condition == WORKING) return rate - field_level[HX_EXTRACTION];
    return rate;
}
