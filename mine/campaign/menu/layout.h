#ifndef UNDERTAKING_MENU_LAYOUT_H
#define UNDERTAKING_MENU_LAYOUT_H

#include "album.h"

/* Keep the established page and order numbers on the Hours cartridge. */
/* The original dial, trial and directory identifiers have no dispatch
 * of their own in Hours. Reuse them here: OP_BACK starts at PG_TOTAL. */
#define PG_REGION PG_TERMS
#define PG_OVERVIEW PG_CLAUSE
#define PG_WELL PG_HOURS_RECEIPT
#define PG_STATION PG_CALL
#define PG_PICK_PIT PG_HELP
#define PG_LESSON PG_HOURS_REVIEW
#define OP_COMMAND OP_SIGN_RULES
#define OP_FIRST OP_ADVANCE
#define OP_SAFE OP_HOME
enum { OPENING_CORE=3, OPENING_LEDGER=4 };

enum { MENU_NONE, MENU_LIST, MENU_READING, MENU_PLATE, MENU_LIBRARY, MENU_FORM };
enum { CARD_SCENE=110, CREATURE_ART=120 };
enum { HOLD_EXIT_FRAMES=30, MENU_HISTORY=12, MENU_TABS=6 };

/* Persistent through redraws, maps and linked articles. These bytes live
 * in the book bank immediately above the old illustrated reader. They
 * are not part of Realm or any journal slot. */
typedef struct {
    uint8_t mark,code,arg,origin,flags,bill,result;
    uint16_t draft,open;
} ReturnPoint;

typedef struct {
    ReturnPoint previous[MENU_HISTORY];
    uint8_t live,place,lens,here,offset,details,paint,turn,tab_wave;
    uint8_t intended,section,was_list,restoring,active,back_exit;
    uint8_t remember_page[5],remember_ref[5],remember_xy[5],remember_tab[5],recent;
    uint8_t guard[12];
} MenuState;
typedef char MenuStateFits[sizeof(MenuState)<=180u ? 1 : -1];
#ifdef MINE_BANKED_ROM
extern __at (0xdc80) MenuState menu_state;
#else
extern MenuState menu_state;
#endif
#define MN menu_state
enum { INK_NORMAL, INK_TITLE, INK_TABS, INK_TABS_END, INK_INFO,
       INK_BUTTON, INK_BEVEL, INK_TAIL, INK_FOOT, INK_BODY, INK_SUB,
       INK_THIN, INK_SPACE, INK_LEFT, INK_RIGHT };
typedef struct {
    uint8_t source[18],style[18],icon[18],shift[18];
    uint8_t focus[12],x[12],width[12];
    char title[40],bar[40],tab[MENU_TABS][20];
    uint8_t slots[MENU_TABS],positions[MENU_TABS],tabs_y;
    uint8_t top,bottom,entries,visible,draw,header,lit,subtitle;
    char subtitle_text[40];
} MenuCanvas;
typedef char MenuCanvasFits[sizeof(MenuCanvas)<=sizeof(U.printed) ? 1 : -1];
/* The old ten-row print cache is transient. A map regains all 400 bytes
 * when it replaces the menu, leaving the navigation history untouched. */
#define MC (*(MenuCanvas *)(void *)U.printed)

uint8_t menu_keyword(const char *s,uint8_t *ref) MINE_BANKED;
uint8_t menu_document(void) MINE_BANKED;
void menu_read_tabs(void) MINE_BANKED;
void menu_form_focus(void) MINE_BANKED;
uint8_t menu_prepare(void) MINE_BANKED;
void menu_tabs(void) MINE_BANKED;
void menu_orders(void) MINE_BANKED;
void menu_banner_0(uint8_t id,uint8_t half) MINE_BANKED;
void menu_banner_1(uint8_t id,uint8_t half) MINE_BANKED;
void menu_banner_2(uint8_t id,uint8_t half) MINE_BANKED;
void menu_set_focus(uint8_t restore) MINE_BANKED;
void menu_row(uint8_t y,uint8_t map) MINE_BANKED;
void menu_repaint(void) MINE_BANKED;
void menu_turn(void) MINE_BANKED;
void menu_tab_pulse(void) MINE_BANKED;
void menu_header_art(uint8_t id,uint8_t half) MINE_BANKED;
void menu_creature_picture(uint8_t kind) MINE_BANKED;
void menu_read(void) MINE_BANKED;
void menu_core(void) MINE_BANKED;
void menu_overview(void) MINE_BANKED;
void menu_guide(void) MINE_BANKED;
void menu_opening(uint8_t id) MINE_BANKED;
void menu_tutor(uint8_t frame) MINE_BANKED;
void menu_tutor_plate(void) MINE_BANKED;
void menu_lesson_heading(uint8_t id) MINE_BANKED;
uint8_t menu_tab_count(void) MINE_BANKED;
uint8_t menu_read_key(uint8_t key) MINE_BANKED;
uint8_t menu_inline(void) MINE_BANKED;
uint8_t menu_primer(uint8_t topic) MINE_BANKED;
void menu_device(uint8_t value) MINE_BANKED;
void menu_remember(void) MINE_BANKED;
void menu_attach(void) MINE_BANKED;
void menu_back_live(void) MINE_BANKED;
void menu_stop(void) MINE_BANKED;
void menu_player(void) MINE_BANKED;
void menu_direct(uint8_t page,uint8_t ref) MINE_BANKED;
void menu_frame(void) MINE_BANKED;
void menu_motion(void) MINE_BANKED;
void menu_capture(uint8_t index) MINE_BANKED;
void menu_restore(uint8_t index) MINE_BANKED;
void menu_recall(void) MINE_BANKED;
void menu_remember(void) MINE_BANKED;
void menu_forget(uint8_t index) MINE_BANKED;
void menu_record(void) MINE_BANKED;
void menu_focus_link(void) MINE_BANKED;
uint8_t menu_is_reading(void) MINE_BANKED;
void menu_hold(void) MINE_BANKED;

#endif
