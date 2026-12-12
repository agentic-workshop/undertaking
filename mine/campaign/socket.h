#ifndef UNDERTAKING_SOCKET_H
#define UNDERTAKING_SOCKET_H
#include "campaign.h"

/* The journal keeps the eight pieces in workshop order, left then right.
 * ACT_FIT takes the bit index. No fittings is the original v4 state. */
enum Fitting {
    TWIN_MOULD, CUTTING_WHEEL, TWIN_PHIAL, COLD_STILL,
    GOVERNOR, SCRAP_PRESS, PROOF_DIE, CROWN_STAMP, FITTINGS
};
uint8_t socket_fit(uint8_t index) MINE_BANKED;
uint8_t socket_output(uint8_t ward) MINE_BANKED;
uint8_t socket_quiet(uint8_t ward) MINE_BANKED;
void page_socket(void) MINE_BANKED;

#endif
