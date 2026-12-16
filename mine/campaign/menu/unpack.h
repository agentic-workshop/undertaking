#ifndef MENU_TEXT_UNPACK_H
#define MENU_TEXT_UNPACK_H
#include "menu/layout.h"

void book_source(uint8_t original) MINE_BANKED;

/* Each text segment shares this short decoder. Read all addresses and
 * strings in their own ROM bank. The finished rows and links are in WRAM. */
static void unpack_text(const uint8_t *p)
{
    uint8_t source=*p++, y=*p++, count=*p++;
    if (U.page==PG_CODEX) book_source(source);
    U.choices=0;
    MC.top=y;
    while (count--) {
        uint8_t links=*p++;
        while (links--) {
            uint8_t i=U.choices++;
            MC.x[i]=*p++ + 5u;
            MC.width[i]=*p++;
            U.row[i]=y;
            U.param[i]=*p++;
            U.opcode[i]=*p++ ? PG_CODEX : PG_MANUAL;
        }
        char *s=U.line[y];
        while ((*s++=*p++)) {}
        U.style[y++]=8u;
    }
}

#endif
