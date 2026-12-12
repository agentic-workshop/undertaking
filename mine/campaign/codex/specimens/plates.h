#ifndef MINE_CODEX_PLATES_H
#define MINE_CODEX_PLATES_H
#include <stdint.h>
#include "banking.h"

/* Upload while the illustration is covered. OBJ slots 0..4 and palettes
 * 0..2 belong to the reader. Page zero has no illustrated specimen. */
void codex_load(uint8_t specimen) MINE_BANKED;
void codex_point(uint8_t specimen, uint8_t frame) MINE_BANKED;
/* Up to eight WRAM icon IDs starting on row 8. The low three focus bits
 * select a row. Bit 7 enables the right-hand preview. Bit 6 reuses the
 * resident marks for a cursor-only update, including vertical wrap. */
void codex_list(const uint8_t *icons, uint8_t count, uint8_t focus) MINE_BANKED;
#endif
