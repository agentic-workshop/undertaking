/* The tables and their reader live together in each of two ROM banks. */
#include <string.h>
#include "hal.h"
#include "house.h"

static void paint_strip(const uint16_t *cells,uint8_t count,uint8_t at,uint8_t *attrs)
{
    uint8_t *line=house_video.line+(uint16_t)at*16u;
    while (count--) {
        uint16_t cell=*cells++;
        attrs[at++]=(cell&7u)|((cell&24u)<<2u);
        if (cell&0x8000u) {
            const uint8_t *pattern=compressed+offsets[(cell>>5)&1023u];
            for (uint8_t half=0;half!=2u;++half) {
                uint8_t flags=*pattern++;
                for (uint8_t j=0;j!=8u;++j,flags>>=1u)
                    *line++=flags&1u ? *pattern++ : 0u;
            }
        } else {
            memcpy(line,patterns[cell>>5],16u);
            line+=16u;
        }
    }
}

static void paint_card(uint8_t card)
{
    static const uint8_t window_ids[5][20]={
        {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19},
        {20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39},
        {40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,56,57,58,59},
        {60,61,62,63,64,65,66,67,68,69,70,71,72,73,74,75,76,77,78,79},
        {80,81,82,83,84,85,86,87,88,89,90,91,92,93,94,95,96,97,98,99},
    };
    uint8_t attrs[20];
    const uint8_t *band=bands[card];
    /* Compose one native row in the existing letterpress scratch buffer.
     * The first 100 patterns leave IDs 100–127 and every text tile alone. */
    for (uint8_t i=0;i!=8u;++i)
        memcpy(house_video.line+8u*i,ramps[colours[card][i]],8u);
    hal_bg_palettes(8u,(const uint16_t *)house_video.line);
    for (uint8_t row=0;row!=5u;++row,band+=3) {
        paint_strip(lefts[band[0]],6u,0u,attrs);
        paint_strip(middles[band[1]],9u,6u,attrs);
        paint_strip(rights[band[2]],5u,15u,attrs);
        hal_zoom_bg_pattern(0u,window_ids[row][0],20u,house_video.line);
        hal_window_row(0u,row,20u,window_ids[row],attrs);
    }
}
