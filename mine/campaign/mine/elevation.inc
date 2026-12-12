/* The two entries for each relief step are deltas for rows six and
 * seven. A contiguous row lets the 3x renderer copy an arbitrary span,
 * without decoding earlier columns while the player is moving. */
#include <string.h>
static const ZoomTile *ridge(uint8_t stage,uint8_t y,uint8_t relief)
{
    if (relief && y>=6u && y<=7u) y+=relief==1u ? 9u : 11u;
    return maps[stage][y];
}

static void span(uint8_t stage,uint8_t x,uint8_t y,uint8_t relief,
                 uint8_t night,uint8_t n,ZoomTile *out)
{
    if (stage>2u || y>=15u || x>=60u || n>60u-x) {
        while (n--) *out++=0x3000u;
        return;
    }
    memcpy(out,ridge(stage,y,relief)+x,(uint16_t)n*2u);
    if (night && y<5u) {
        uint8_t i=0;
        for (;i<n;++i) {
            if (out[i]==0x3000u && !((x+i+3u*y)&7u)) out[i]=stars[(y+(x+i)/8u)&3u];
        }
    }
}

void zoom_surface_span(uint8_t stage,uint8_t x,uint8_t y,uint8_t relief,
                       uint8_t night,uint8_t n,ZoomTile *out) MINE_BANKED
{
    span(stage,x,y,relief,night,n,out);
}

ZoomTile zoom_surface_tile(uint8_t stage,uint8_t x,uint8_t y,uint8_t relief,uint8_t night) MINE_BANKED
{
    ZoomTile tile;
    span(stage,x,y,relief,night,1,&tile);
    return tile;
}

uint8_t zoom_surface_relief_span(uint8_t stage,uint8_t x,uint8_t y,
                                uint8_t from,uint8_t to,uint8_t n,ZoomTile *out) MINE_BANKED
{
    if (y<6u || y>7u || stage>2u || x>=60u || n>60u-x) return 0;
    const ZoomTile *before=ridge(stage,y,from)+x,*after=ridge(stage,y,to)+x;
    uint8_t changed=0;
    while (n--) {
        if (*before++!=*after) { *out++=*after; changed=1; }
        else *out++=0;
        ++after;
    }
    return changed;
}
