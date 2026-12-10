#ifndef MINE_SETTLEMENT_ART_H
#define MINE_SETTLEMENT_ART_H

#include <stdint.h>
typedef struct {
    uint8_t count;
    const uint8_t *ink, *layout, *relief[4];
} SettlementArt;
extern const SettlementArt settlement_art[3];
#endif
