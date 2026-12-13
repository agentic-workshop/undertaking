#ifndef UNDERTAKING_TUTORIAL_H
#define UNDERTAKING_TUTORIAL_H

#include "campaign.h"

/* Journal IDs are one-based, permanent and independent of page numbers.
 * The first byte switches the tutor on, then one bit per seen lesson. */
enum Lesson {
    TIP_NONE, TIP_DEED, TIP_DRILL, TIP_RIDER, TIP_BILL, TIP_CREDIT,
    TIP_NOTE, TIP_AUDIT, TIP_TITHE, TIP_FIT, TIP_FREIGHT,
    TIP_HOUSE, TIP_WORKS, TIP_SHIFT, TIP_BOOK, TIP_GOAL, TIP_MAIL, TIP_HIRE,
    TIP_UPKEEP, TIP_WORLD, TIP_RIDE, TIP_CLAIM, TIP_RANGE, TIP_CHARTER,
    TIP_LINES, TIP_LINK, TIP_TOWN, TIP_WARD, TIP_BLOCK, TIP_PRECINCT,
    TIP_COUNCIL, TIP_LOANS, TIP_LEND, TIP_MARKET, TIP_RECIPES, TIP_MILL,
    TIP_SOCKET, TIP_STUDY, TIP_CHAPEL, TIP_MOUNT, TIP_CLASH, TIP_COUNT
};

void page_tutorial(void) MINE_BANKED;
void tutorial_option(uint8_t id) MINE_BANKED;
uint8_t tutorial_lesson(uint8_t id,uint8_t review) MINE_BANKED;
uint8_t tutorial_seen(uint8_t id) MINE_BANKED;
#ifdef MINE_BANKED_ROM
/* Mirrored with the House between the mine and book WRAM banks. */
extern __at (0xdc3c) uint8_t guide_open;
enum { H_TUTOR=H_CAMPAIGN+1 };
uint8_t tutorial_opening(void) MINE_BANKED;
uint8_t tutorial_house(void) MINE_BANKED;
#endif

#endif
