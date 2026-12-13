#ifndef UNDERTAKING_FIELD_READER_H
#define UNDERTAKING_FIELD_READER_H
#include "codex/navigation/trail.h"

/* Bank 2 only. The reader starts after the mirrored House. The stack
 * stays above $DC80. Opening a book never touches a dormant mine. */
typedef struct {
    CodexTrail trail;
    uint8_t plate, list;
} Reading;
extern __at (0xdc40) Reading reading;
enum { DIRECTORY_MARKS=1, DIRECTORY_ASIDE=2, CAPTION_ROW=6 };
void house_marks(void) MINE_BANKED;
void codex_curtain(void) MINE_BANKED;
void codex_visit(uint8_t title) MINE_BANKED;
void codex_journal(void) MINE_BANKED;
#endif
