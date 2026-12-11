#ifndef MINE_GAME_H
#define MINE_GAME_H

#include <stdint.h>

#define MINE_DEFAULT_SEED 0x51a7u
#define MINE_FRAMES_PER_TICK 15u
void game_boot(void);
void game_frame(void);
/* An idle detail redraw may accept one new field direction before composing objects. */
uint8_t game_detail_late_pad(void);
/* Publish an already latched view after the cartridge or an inspector renders. */
void game_observe_view(void);
extern volatile uint8_t mine_frame_settled;
/* Last pad mask consumed by the controller, for exact cartridge receipts. */
extern volatile uint8_t mine_pad_sample;
#endif
