#ifndef MINE_UI_H
#define MINE_UI_H

#include <stdbool.h>
#include <stdint.h>
#include "banking.h"
#include "fsm.h"

/* These masks match the GBDK joypad driver. Input contains new press edges. */
enum {
    UI_RIGHT = 0x01, UI_LEFT = 0x02, UI_UP = 0x04, UI_DOWN = 0x08,
    UI_A = 0x10, UI_B = 0x20, UI_SELECT = 0x40, UI_START = 0x80
};

enum { UI_TITLE_NEW_GAME, UI_TITLE_READ_CODEX, UI_TITLE_OPTIONS };

#define UI_VIEW_ROWS 16u
#define UI_MENU_WIDTH 30u
#define UI_MENU_MAX_ROWS 6u

enum {
    UI_ROW_TITLE = 1u, UI_ROW_FOCUS = 2u, UI_ROW_DENIED = 4u,
    UI_ROW_GUIDE = 8u, UI_ROW_SCROLL = 16u, UI_ROW_THUMB = 32u
};

typedef struct {
    uint8_t x, y, scroll, selection;
    uint8_t mode, interaction, viewport, last_reason;
    uint8_t session, title_selection;
} MineUi;

extern MineUi ui;
#ifdef MINE_HOURS
extern uint8_t ui_cash_warning;
void ui_first_load(uint8_t units, uint8_t gross, uint8_t paid) MINE_BANKED;
uint8_t ui_first_load_recent(void) MINE_BANKED;
#endif

void ui_title_init(void) MINE_BANKED;
/* Attach the interface to an initialized shift. */
void ui_init(void) MINE_BANKED;
void ui_input(uint8_t pressed) MINE_BANKED;
bool ui_paused(void) MINE_BANKED;
/* Schedule recovery without disturbing any existing site palette or order. */
bool ui_zoom_fallback(uint8_t reason) MINE_BANKED;
uint8_t ui_menu_rows(void) MINE_BANKED;
/* A WRAM string valid until the next call. Rows are zero-based. */
const char *ui_menu_line(uint8_t row) MINE_BANKED;
uint8_t ui_menu_style(uint8_t row) MINE_BANKED;
uint8_t ui_build_kind(void) MINE_BANKED;
#ifndef MINE_BANKED_ROM
/* Host inspection of a string owned by the UI bank. */
const char *ui_notice(void);
#endif

#endif
