#include "portraits.h"
#include "album.h"
#include "leaders.h"
#include "portraits_local.inc"
#include "portraits_surround.inc"
#include "portraits-render.inc"

typedef char LocalPortraitCount[sizeof bands/sizeof *bands==HOURS_PORTRAIT_REACH ? 1 : -1];

void hours_portrait(uint8_t candidate) MINE_BANKED
{
    if (candidate>HOURS_PORTRAIT_SEAL) return;
    uint8_t large=U.start==10u && candidate<HOURS_PORTRAIT_SEAL;
    if (large) {
        const uint8_t *ids=surround_maps[hours_candidate_vocation(candidate)];
        const uint8_t *attrs=surround_attrs;
        hal_zoom_bg_pattern(0u,80u,sizeof surround_tiles/16u,surround_tiles[0]);
        for (uint8_t row=0;row!=10u;++row,ids+=20u,attrs+=20u)
            hal_window_row(0u,row,20u,ids,attrs);
    }
    if (candidate<HOURS_PORTRAIT_REACH) paint_card(candidate,large);
    else hours_portrait_reach(candidate-HOURS_PORTRAIT_REACH,large);
}
