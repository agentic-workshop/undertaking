/* The LCD can take several frames to replace a full plate. A screen
 * may buffer navigation during a repaint. It may never sign an order
 * with a press that happened before the player saw the new terms. */
#include <gb/gb.h>
#include "menu/input.h"
#include "hal.h"
#include "controls.h"

typedef struct {
    uint8_t head,tail,last;
    uint8_t state[8],when[8];
    uint8_t previous,repeat,holding,since,locked;
} Contacts;

/* Only the book bank owns this space. The ISR cannot use a banked call
 * and must leave every other WRAM bank alone, including the live mine. */
static volatile __at (0xdd34) Contacts contacts;
typedef char ContactsFit[sizeof(Contacts)<=28u && sizeof(MenuState)<=180u ? 1 : -1];

static void sample_contact(void) NONBANKED
{
    if ((SVBK_REG&7u)!=BOOK_BANK) return;
    uint8_t pad=joypad();
    if (pad==contacts.last) return;
    uint8_t at=contacts.tail;
    uint8_t next=(at+1u)&7u;
    if (next==contacts.head) return;
    contacts.last=pad;
    contacts.state[at]=pad;
    contacts.when[at]=sys_time;
    contacts.tail=next;
}

void menu_flush(void) MINE_BANKED
{
    CRITICAL {
        contacts.head=contacts.tail=0;
        contacts.previous=contacts.last=joypad();
        contacts.holding=0;
        contacts.locked=2;
        contacts.repeat=16;
    }
}

void menu_listen(void) MINE_BANKED
{
    menu_flush();
    CRITICAL { add_VBL(sample_contact); }
}

void menu_silence(void) MINE_BANKED
{
    CRITICAL { remove_VBL(sample_contact); }
}

/* A help link and an ordinary destination are safe to buffer. Never
 * replay a stale action on an invoice, lot, route or destructive prompt. */
static uint8_t stale_action(void)
{
    if (U.page==PG_CODEX || U.page==PG_LESSON || U.page==PG_MANUAL || MN.details) return 0;
    switch (U.page) {
    case PG_WORLD: case PG_TRACE: case PG_TOWN: case PG_RECIPES: return 0;
    case PG_CONFIRM: case PG_ORIGIN: case PG_RESTART: case PG_RESTORE:
    case PG_CLASH: case PG_RIDE: case PG_END: return 1;
    case PG_GOOD: return U.mark!=0u;
    }
    if (!U.choices || U.cursor>=U.choices) return 1;
    uint8_t op=U.opcode[U.cursor];
    return op==OP_ACCEPT || op==OP_SAVE || op==OP_LOAD || op==OP_NEW ||
        op==OP_SOUND || (op==OP_TUTOR && !U.param[U.cursor]) ||
        (op>=OP_ACTION && op<OP_REVIEW);
}

void menu_poll(void) MINE_BANKED
{
    uint8_t tick=sys_time,previous=contacts.previous;
    uint8_t pad=contacts.last;
    uint8_t at=contacts.head;
    if (at!=contacts.tail) {
        pad=contacts.state[at];
        tick=contacts.when[at];
        contacts.head=(at+1u)&7u;
    }
    uint8_t age=(uint8_t)(sys_time-tick);
    if ((U.page==PG_WORLD || U.page==PG_TOWN || U.page==PG_TRACE) && (pad&LENS_KEYS)) {
        if (contacts.head!=contacts.tail && (contacts.state[contacts.head]&LENS_KEYS)==LENS_KEYS &&
            (uint8_t)(contacts.when[contacts.head]-tick)<=LENS_GRACE_FRAMES) {
            pad|=LENS_KEYS;
        } else if (age<=1u || (previous&LENS_KEYS)) pad=lens_buttons(pad,previous);
    }
    uint8_t pressed=pad&(uint8_t)~previous;
    contacts.previous=pad;
    if ((pad&15u)!=(previous&15u)) contacts.repeat=16u;
    else if ((pad&15u) && !--contacts.repeat) {
        pressed|=pad&15u;
        contacts.repeat=5u;
    }
    /* The first poll follows the first VBlank after painting. Require
     * a released A with no pending edges at that boundary or later. Only
     * a subsequent fresh press can therefore authorise an order. */
    if (contacts.locked && !(pad&UI_A) && contacts.head==contacts.tail) --contacts.locked;
    if (contacts.holding) {
        if (pad&UI_A) contacts.holding=2;
        if (contacts.holding==1u && (uint8_t)(tick-contacts.since)>=HOLD_EXIT_FRAMES) {
            contacts.holding=2;
            menu_back_live();
            menu_flush();
            return;
        }
        if (pad&UI_B) return;
        pressed=contacts.holding==1u && !pad ? UI_B : 0;
        contacts.holding=0;
    } else if (pressed==UI_B && pad==UI_B && (MN.intended ||
               (R.ready && !R.ending && !R.route && U.page!=PG_ORIGIN))) {
        contacts.holding=1;
        contacts.since=tick;
        return;
    }
    if (!pressed) return;
    if ((pressed&UI_A) && stale_action() &&
        (contacts.locked || pad!=UI_A || pressed!=UI_A)) {
        if (!(pressed&UI_B)) return;
        pressed=UI_B;
    }
    contacts.locked=2;
    page_key(pressed);
}
