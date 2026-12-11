#ifndef MINE_TEST_GB_H
#define MINE_TEST_GB_H

#include <stdint.h>

extern uint8_t LCDC_REG;
extern uint8_t VBK_REG;
extern uint8_t SCX_REG;
extern uint8_t SCY_REG;
extern uint8_t WX_REG;
extern uint8_t WY_REG;

#define J_RIGHT 0x01u
#define J_LEFT 0x02u
#define J_UP 0x04u
#define J_DOWN 0x08u
#define J_A 0x10u
#define J_B 0x20u
#define J_SELECT 0x40u
#define J_START 0x80u
#define CRITICAL
void add_VBL(void (*handler)(void));
#define DISPLAY_ON (LCDC_REG |= 0x80u)
#define DISPLAY_OFF (LCDC_REG &= (uint8_t)~0x80u)

uint8_t joypad(void);
void vsync(void);
void set_bkg_data(uint8_t first, uint8_t count, const uint8_t *source);
void set_bkg_1bpp_data(uint8_t first, uint8_t count, const uint8_t *source);
void set_sprite_data(uint8_t first, uint8_t count, const uint8_t *source);
void set_bkg_tiles(uint8_t x, uint8_t y, uint8_t width, uint8_t height, const uint8_t *source);
void set_win_tiles(uint8_t x, uint8_t y, uint8_t width, uint8_t height, const uint8_t *source);
void fill_win_rect(uint8_t x, uint8_t y, uint8_t width, uint8_t height, uint8_t value);
void move_bkg(uint8_t x, uint8_t y);
void move_win(uint8_t x, uint8_t y);
void set_sprite_tile(uint8_t index, uint8_t tile);
void set_sprite_prop(uint8_t index, uint8_t properties);
void move_sprite(uint8_t index, uint8_t x, uint8_t y);

#endif
