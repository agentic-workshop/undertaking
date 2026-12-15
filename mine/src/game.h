#ifndef MINE_GAME_H
#define MINE_GAME_H

#include <stdint.h>
#include "banking.h"

#ifdef MINE_HOURS
#define MINE_GAME_BANKED MINE_BANKED
#else
#define MINE_GAME_BANKED
#endif

#define MINE_DEFAULT_SEED 0x51a7u
#define MINE_FRAMES_PER_TICK 15u
void game_boot(void) MINE_GAME_BANKED;
void game_frame(void) MINE_GAME_BANKED;
/* An idle detail redraw may accept one new field direction before composing objects. */
uint8_t game_detail_late_pad(void) MINE_GAME_BANKED;
/* Publish an already latched view after the cartridge or an inspector renders. */
void game_observe_view(void) MINE_GAME_BANKED;
extern volatile uint8_t mine_frame_settled;
/* Last pad mask consumed by the controller, for exact cartridge receipts. */
extern volatile uint8_t mine_pad_sample;
#endif
