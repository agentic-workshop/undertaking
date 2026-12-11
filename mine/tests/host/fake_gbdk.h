#ifndef MINE_TEST_FAKE_GBDK_H
#define MINE_TEST_FAKE_GBDK_H

#include <stdint.h>

typedef struct {
    uint8_t x, y, tile, prop;
} FakeSprite;

typedef struct {
    uint8_t bg_tiles[32][32], bg_attributes[32][32];
    uint8_t window_tiles[32][32], window_attributes[32][32];
    uint8_t bg_data[256][16], obj_data[256][16];
    uint8_t bg_data_bank_1[256][16], obj_data_bank_1[256][16];
    uint16_t bg_palettes[8][4], obj_palettes[8][4];
    FakeSprite sprites[40];
    uint8_t scroll_x, scroll_y, window_x, window_y;
    uint8_t pad;
    uint32_t frames, frame_limit, bg_writes, window_writes;
} FakeGbdk;

extern FakeGbdk fake_gbdk;

void fake_gbdk_reset(void);
void fake_gbdk_pad_on_read(uint8_t reads, uint8_t pad);
uint8_t mine_host_running(void);

#endif
