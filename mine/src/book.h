#ifndef MINE_BOOK_H
#define MINE_BOOK_H

#include <stdint.h>
#include "banking.h"

enum {
    BOOK_PAGE_COUNT = 9u,
    BOOK_WIDTH = 20u,
    BOOK_HEIGHT = 18u,
    BOOK_FONT_FIRST = 160u,
    BOOK_GAUGE_FIRST = 242u
};

extern uint8_t codex_page;

void book_open(void) MINE_BANKED;
void book_input(uint8_t pressed) MINE_BANKED;
/* The display owner controls LCD and window visibility. */
void book_render(uint8_t new_screen, uint8_t from_title) MINE_BANKED;

#endif
