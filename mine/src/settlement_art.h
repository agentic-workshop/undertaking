#ifndef MINE_SETTLEMENT_ART_H
#define MINE_SETTLEMENT_ART_H

#include <stdint.h>
#include "hal.h"
enum { SETTLEMENT_LIGHT_STEPS = 48u };
typedef struct {
    uint8_t count;
    const uint8_t *ink, *layout, *relief[4];
#ifdef MINE_CAMPAIGN
    const uint8_t *attributes;
#endif
} SettlementArt;
extern const SettlementArt settlement_art[3];
extern const uint16_t settlement_sky_colors[4][SETTLEMENT_LIGHT_STEPS][3u + HAL_SKY_BANDS];
extern const uint16_t settlement_sky_obj_palette[4];
extern const uint8_t settlement_sky_obj_tiles[4][16];
#endif
