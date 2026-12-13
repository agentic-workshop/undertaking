/* ONO-140. Export the actual cartridge's geography, including every
 * proposal's path. No run time model or alternate pricing in the reader. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "album.h"
#include "streets.h"
#include "rail.h"
#include "reach.h"

Album album;
static uint8_t position(uint8_t hex) {
    return 17 * reach_y(hex) + reach_x(hex);
}
static void path(uint8_t a, uint8_t b) {
    uint8_t x[RAIL_PATH], y[RAIL_PATH];
    unsigned n=rail_trace(a,b,x,y);
    assert(n>=2 && n<=RAIL_PATH);
    for (unsigned i=0;i<RAIL_PATH;++i)
        putchar(i>=n ? 255 : 17*y[i]+x[i]);
}
int main(void) {
    for (unsigned seed=0;seed<65536;++seed) {
        campaign_start(seed);
        R.ready=1;
        R.where=CITY;
        R.home=R.focus=R.posts[CITY];
        R.cash=256+campaign_price(DISTRICT);
        if (campaign_act(ACT_BUY,DISTRICT)!=OKAY) return 1;
        R.site[DISTRICT].timer=200;
        R.city_stage=2;
        R.month=0;
        for (unsigned i=0;i<143;++i) {
            StreetTile t;
            street_tile(i,&t);
            putchar((t.ward<<5)|(t.id==NONE ? t.kind : 11+t.id));
        }
        /* Keep terrain landmarks for comparison, plus all stations.
         * Pack four terrain codes in each byte. */
        for (unsigned i=0;i<221;i+=4) {
            unsigned byte=0;
            for (unsigned j=0;j<4 && i+j<221;++j) {
                unsigned k=i+j;
                unsigned t=reach_terrain(reach_cell(k%17,k/17));
                byte |= (t==RIVER ? 1 : t==CRAG ? 2 : t==WOOD ? 3 : 0) << (2*j);
            }
            putchar(byte);
        }
        for (unsigned i=0;i<STATIONS;++i) putchar(position(reach_hex(i)));
        path(4,10); path(8,10); path(CITY,4); path(CITY,10); path(CITY,8);
    }
    return ferror(stdout)!=0;
}
