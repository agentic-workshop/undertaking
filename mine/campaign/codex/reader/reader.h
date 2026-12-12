#ifndef UNDERTAKING_FIELD_READER_H
#define UNDERTAKING_FIELD_READER_H
#include "codex/navigation/trail.h"

/* In WRAM bank 2 only. The signed Realm ends below this address. The
 * Album begins at $D400. The reader never touches dormant mine banks. */
typedef struct {
    CodexTrail trail;
    uint8_t plate, list;
} Reading;
extern __at (0xd3c0) Reading reading;
enum { DIRECTORY_MARKS=1, DIRECTORY_ASIDE=2, CAPTION_ROW=6 };
void house_marks(void) MINE_BANKED;
void codex_curtain(void) MINE_BANKED;
void codex_visit(uint8_t title) MINE_BANKED;
void codex_journal(void) MINE_BANKED;
#endif
