#ifndef UNDERTAKING_MENU_VOICES_H
#define UNDERTAKING_MENU_VOICES_H

#include <stdint.h>
#include "banking.h"

typedef struct {
    uint8_t line;                       /* One-based atlas ID, zero when silent. */
    uint8_t x, y, station;              /* World cell and live machine index. */
} VoiceAnswer;

#ifdef MINE_BANKED_ROM
#define VOICE (*(VoiceAnswer *)0xdc70u)  /* Only while the live mine is mapped. */
#else
extern VoiceAnswer voice_answer;
#define VOICE voice_answer
#endif

/* Call from the live renderer after input and simulation. Returns a change
 * in the selection. An inactive view may keep a line while the clock is stopped. */
uint8_t voices_tick(uint8_t active) MINE_BANKED;
void voices_clear(void) MINE_BANKED;
/* The books may return to the same paused field or attach a different pit. */
void voices_resume(void) MINE_BANKED;

#endif
