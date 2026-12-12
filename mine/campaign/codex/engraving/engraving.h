#ifndef MINE_CODEX_ENGRAVING_H
#define MINE_CODEX_ENGRAVING_H
#include <stdint.h>
#include "banking.h"

/* Fixed, anonymous excerpts. Never pass a live seed or district order. */
enum { I_DISTRICT=100, I_ATLAS=101 };
void codex_engrave(uint8_t art) MINE_BANKED;
#endif
