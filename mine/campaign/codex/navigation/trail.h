#ifndef UNDERTAKING_CODEX_TRAIL_H
#define UNDERTAKING_CODEX_TRAIL_H

#include <stdint.h>
#include "banking.h"

enum { TRAIL_CONTENTS=0, TRAIL_LIMIT=16, TRAIL_ROWS=12 };
enum TrailResult {
    TRAIL_NONE, TRAIL_CURSOR, TRAIL_REDRAW,
    TRAIL_BACK, /* B at the root returns to the entry row */
    TRAIL_EXIT  /* Start resumes the original view */
};

/* All three coordinates are zero based. Each list leaf is its entire
 * viewport. The cursor is the index within its visible rows or links. */
typedef struct {
    uint8_t id,leaf,cursor;
} CodexStop;

typedef struct {
    uint8_t id,leaf,cursor,depth;
    uint8_t top,held,wait;
    CodexStop path[TRAIL_LIMIT];
} CodexTrail;

/* Pass the complete held pad once per poll, including neutral frames.
 * targets is the visible leaf's WRAM link vector, e.g. Album.param.
 * IDs are 0 through count-1. The reader never receives game opcodes.
 * On either exit the caller must consume any still-held buttons. */
void codex_trail_open(CodexTrail *t) MINE_BANKED;
uint8_t codex_trail_key(CodexTrail *t,uint8_t pad,uint8_t leaves,
    uint8_t choices,const uint8_t *targets,uint8_t count) MINE_BANKED;

#ifdef MINE_HOURS
/* Resolve the previous leaf's bottom position once its choices are loaded. */
static inline void codex_trail_arrive(CodexTrail *t,uint8_t choices)
{
    if (t->cursor>=choices) t->cursor=choices ? choices-1u : 0u;
}
#endif

#endif
