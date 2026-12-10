#ifndef MINE_BANKING_H
#define MINE_BANKING_H

/* GBDK's fixed-bank trampoline restores the caller's bank after a call. */
#ifdef MINE_BANKED_ROM
#define MINE_BANKED __banked
#else
#define MINE_BANKED
#endif

#endif
