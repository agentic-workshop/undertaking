#ifndef MINE_TEST_CGB_H
#define MINE_TEST_CGB_H

#include <stdint.h>

void cpu_fast(void);
void set_bkg_palette(uint8_t first, uint8_t count, const uint16_t *source);
void set_sprite_palette(uint8_t first, uint8_t count, const uint16_t *source);

#endif
