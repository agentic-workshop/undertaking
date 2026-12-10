#ifndef MINE_UI_H
#define MINE_UI_H

#include <stdbool.h>
#include <stdint.h>
#include "fsm.h"

/* These masks match the GBDK joypad driver. Input contains new press edges. */
enum {
    UI_RIGHT = 0x01, UI_LEFT = 0x02, UI_UP = 0x04, UI_DOWN = 0x08,
    UI_A = 0x10, UI_B = 0x20, UI_SELECT = 0x40, UI_START = 0x80
};

#define UI_VIEW_ROWS 16u
#define UI_MENU_WIDTH 18u
#define UI_MENU_MAX_ROWS 6u

enum {
    UI_ROW_TITLE = 1u, UI_ROW_FOCUS = 2u, UI_ROW_DENIED = 4u,
    UI_ROW_GUIDE = 8u, UI_ROW_SCROLL = 16u, UI_ROW_THUMB = 32u
};

typedef struct {
    uint8_t x, y, scroll, selection;
    uint8_t mode, interaction, viewport, last_reason;
    uint8_t session;
} MineUi;

extern MineUi ui;

void ui_init(void);
void ui_input(uint8_t pressed);
bool ui_paused(void);
uint8_t ui_menu_rows(void);
/* The result is valid until the next call. Rows are zero-based. */
const char *ui_menu_line(uint8_t row);
uint8_t ui_menu_style(uint8_t row);
uint8_t ui_build_kind(void);
const char *ui_notice(void);

#endif
