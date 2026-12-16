#include "campaign.h"
#include "shift_dial.h"
#include <string.h>

uint8_t shift_dial_dirty;

#ifdef MINE_BANKED_ROM
#include "album.h"
#include "art_assets.h"
#include "hal.h"
#include "shift_face.inc"
#include "station_street.h"

static void draw_drum(uint8_t *tiles, uint16_t number)
{
    static const uint16_t places[5]={10000u,1000u,100u,10u,1u};
    memcpy(tiles,quarters[0]+96u,48u);

    /* The fast table covers the common one- and two-digit field bells. */
    uint8_t first=0;
    while (first<4u && number<places[first]) ++first;
    uint8_t x=2u+2u*first;
    for (uint8_t i=first;i!=5u;++i,x+=4u) {
        uint16_t divider=places[i];
        uint8_t digit=0;
        while (number>=divider) {
            number-=divider;
            ++digit;
        }
        /* Set both planes for the ivory digits. A glyph can cross a
         * tile boundary. The largest possible count uses 19 pixels. */
        for (uint8_t col=0;col<3u;++col) {
            uint8_t px=x+col,bit=128u>>(px&7u);
            uint8_t *line=tiles+2u+((px&0xf8u)<<1);
            for (uint8_t row=0;row<5u;++row,line+=2u)
                if (numerals[digit][row]&(4u>>col)) {
                    line[0]|=bit;
                    line[1]|=bit;
                }
        }
    }
}

static void draw_dial(uint8_t *tiles, uint16_t number, uint8_t quarter)
{
    memcpy(tiles,quarters[quarter],96u);
    draw_drum(tiles+96u,number);
}

void shift_dial_pit_restore(void) MINE_BANKED
{
    uint8_t tiles[144];
    uint8_t old=campaign_bank(BOOK_BANK,0);
    uint16_t number=R.turn;
    uint8_t field=R.field_timer;
    campaign_bank(old,0);
    uint8_t dirty=shift_dial_dirty;
    uint8_t quarter=(field/(FIELD_TICKS/4u))&3u;
    if (!field && ((dirty && dirty<SHIFT_DIAL_CLEAR) || dirty==SHIFT_DIAL_COMPLETE))
        quarter=4u;
    draw_dial(tiles,number,quarter);
    hal_panel_tiles(ART_SHIFT_DIAL_FIRST,9u,tiles);
    shift_dial_dirty=quarter==4u ? SHIFT_DIAL_COMPLETE : 0u;
}

void shift_dial_pit_update(uint8_t dirty) MINE_BANKED
{
    shift_dial_dirty=0u;
    if (dirty>=SHIFT_DIAL_CLEAR) {
        /* Only the two tiles spanning the new sector need an upload. */
        static const uint8_t starts[]={0u,1u,4u,3u};
        uint8_t quarter=dirty-SHIFT_DIAL_CLEAR;
        uint8_t first=starts[quarter];
        hal_panel_tiles(ART_SHIFT_DIAL_FIRST+first,quarter ? 2u : 6u,
                        quarters[quarter]+first*16u);
        return;
    }

    hal_panel_tiles(ART_SHIFT_DIAL_FIRST,2u,quarters[4]);
    if (dirty!=SHIFT_DIAL_FULL_DRUM) {
        hal_panel_tiles(ART_SHIFT_DIAL_FIRST+7u,1u,drum_digits[dirty]);
    } else {
        uint8_t tiles[48];
        uint8_t old=campaign_bank(BOOK_BANK,0);
        uint16_t number=R.turn;
        campaign_bank(old,0);
        draw_drum(tiles,number);
        hal_panel_tiles(ART_SHIFT_DIAL_FIRST+6u,3u,tiles);
    }
    shift_dial_dirty=SHIFT_DIAL_COMPLETE;
}

/* Use the same nine patterns on the viewing window and the interleaf
 * behind it. A journey can then keep all forty objects for its picture.
 * Both the artwork and the street and survey palettes share brass ink 0. */
static const uint8_t ids[]={78,79,80,81,82,83,84,85,86};
static const uint8_t enamel[]={0x88,0x88,0x88};
void shift_dial_book(uint8_t flags) MINE_BANKED
{
    uint8_t old=campaign_bank(BOOK_BANK,0);
    uint16_t number=R.turn;
    uint8_t quarter=HRS.quarter;
    campaign_bank(old,0);
    draw_dial(house_video.line,number,quarter&3u);
    hal_zoom_bg_pattern(1u,DIAL_TILE,9u,house_video.line);
    for (uint8_t y=0;y!=3u;++y) {
        const uint8_t *row=ids+3u*y;
        if (!(flags&DIAL_MAP)) hal_window_row(DIAL_COLUMN,y,3u,row,enamel);
        if (flags&DIAL_CURTAIN) hal_bg_row(DIAL_COLUMN,y,3u,row,enamel);
    }
}

/* Map rendering commits both planes in a single raster pass. Include
 * the instrument in that pass so it never vanishes for a panning frame. */
void shift_dial_map(uint8_t column) MINE_BANKED
{
    for (uint8_t y=0;y<3u;++y) {
        uint8_t *row=(uint8_t *)U.line[y]+column;
        memcpy(row,ids+3u*y,3u);
        memcpy(row+20u,enamel,3u);
    }
}

/* The first report takes a real ride. The book freezes the journey, so
 * paint this only on the live street and use the same clock as the post.
 * The envelope advances along the rule. No new field timer or OBJ. */
void station_post(void) MINE_BANKED
{
    static const uint8_t letter[]={0x7fu,0x41u,0x22u,0x14u,0x08u,0x7fu};
    static const uint8_t paper[]={0x00u,0x3eu,0x5du,0x6bu,0x77u,0x00u};
    uint8_t *strip=house_video.line;
    uint8_t journey=H_FIRST_BREAK+house.delay;
    uint8_t progress=mine_sim.tick>=journey ? 48u : (uint8_t)(mine_sim.tick*48u/journey);
    memset(strip,0,112u);
    for (uint8_t p=3u;p<56u;p+=4u) {
        uint8_t *tile=strip+(p>>3)*16u;
        if (p<progress) tile[9]|=16u;
        else if (p>progress+6u) tile[8]|=16u;
    }
    uint8_t *tile=strip+(progress>>3)*16u;
    uint8_t dx=progress&7u;
    for (uint8_t r=0;r<6u;++r) {
        uint16_t edge=((uint16_t)letter[r]<<9)>>dx;
        uint16_t light=((uint16_t)paper[r]<<9)>>dx;
        tile[2]|=(uint8_t)(edge>>8);
        tile[3]|=(uint8_t)(light>>8);
        if (dx>1u) {
            tile[18]|=(uint8_t)edge;
            tile[19]|=(uint8_t)light;
        }
        tile+=2u;
    }
    /* Rightmost seven pattern cells on street label row 16. */
    hal_zoom_bg_pattern(1u,229u,7u,strip);
    memset(strip,0,112u);
}
#endif
