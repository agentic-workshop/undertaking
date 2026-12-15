#ifndef HOURS_SHEETS_H
#define HOURS_SHEETS_H

enum HoursSheetTab { HST_STATE, HST_WORK, HST_RISK, HST_ORDERS, HST_COUNT };

uint8_t hours_sheet_tabs(uint8_t ref) MINE_BANKED;
uint8_t hours_sheet_chunks(uint8_t ref,uint8_t tab) MINE_BANKED;
void hours_sheet_caption(uint8_t y) MINE_BANKED;

/* Compositors share a tab strip but keep all text in their own ROM bank. */
void hours_profile_sheet(uint8_t ref) MINE_BANKED;

#endif
