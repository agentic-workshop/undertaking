/* The journey occupies 40 8x8 objects. Ten each form the three rows of
 * the engraving, the other ten print the destination or the action. The
 * previous book stays in the Window until the objects are all in place. */
#include "transfer.h"
#include "hal.h"
#include "art_assets.h"
#include "crossing.inc"
#include "spindle.inc"

static const uint8_t ivory[4]={8,8,8,8};
static const uint8_t moth[8]={87,88,89,90,91,92,93,94};
static const uint8_t paper[4]={95,95,95,95};

void passage_picture(uint8_t type) MINE_BANKED
{
    const uint8_t *tiles=passage_book, *inks=passage_book_inks;
    if (type==BY_RAIL) {
        tiles=passage_train;
        inks=passage_train_inks;
    } else if (type==BY_ROAD) {
        tiles=passage_coach;
        inks=passage_coach_inks;
    }
    for (uint8_t i=0;i<5u;++i) hal_obj_palette(i+3u,passage_palettes+i*4u);
    hal_extra_obj(16u,30u,tiles);
    for (uint8_t i=0;i<30u;++i)
        hal_sprite(i,48u+(i%10u)*8u,68u+(i/10u)*8u,16u+i,inks[i]);
    for (uint8_t i=0;i<10u;++i)
        hal_sprite(30u+i,48u+i*8u,100u,46u+i,0u);
    /* Cover the little interleaf stamp only for the length of this scene. */
    hal_bg_row(8u,8u,4u,paper,ivory);
    hal_bg_row(8u,9u,4u,paper,ivory);
}

void passage_end(void) MINE_BANKED
{
    hal_bg_row(8u,8u,4u,moth,ivory);
    hal_bg_row(8u,9u,4u,moth+4,ivory);
}

/* The eight otherwise unused positive tiles between foxfire (#7) and
 * the panel font (#16) stay resident during both lens changes. The
 * #9C00 map starts below the live instruments. */
void passage_lens(void) MINE_BANKED
{
    static const uint8_t ids[]={8,9,9,8, 10,11,11,10, 12,13,13,12, 14,15,15,14};
    static const uint8_t gold[]={11,8,40,43};
    static const uint8_t steel[]={11,12,44,43};
    hal_panel_tiles(8u,8u,spindle);
    for (uint8_t y=0;y<4u;++y)
        hal_window_row(8u,6u+HAL_PIT_SHUTTER_MAP_ROW+y,4u,ids+y*4u,y==1u || y==2u ? steel : gold);
}
