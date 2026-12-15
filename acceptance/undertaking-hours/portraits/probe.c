/* Isolated CGB witness for the production art banks. The cartridge's full
 * player handles navigation. This probe changes only the art ID. */
#include <gb/gb.h>
#include <gb/cgb.h>
#include "campaign.h"
#include "house.h"
#include "hal.h"
#include "hours/hours.h"

__at (0xda40) HouseVideo house_video;

void hal_bg_palettes(uint8_t count,const uint16_t *colors)
{
    set_bkg_palette(0,count,colors);
}

void hal_zoom_bg_pattern(uint8_t bank,uint8_t first,uint8_t count,const uint8_t *data)
{
    VBK_REG=bank;
    set_bkg_data(first,count,data);
    VBK_REG=0;
}

void hal_window_row(uint8_t x,uint8_t y,uint8_t count,const uint8_t *ids,const uint8_t *attrs)
{
    VBK_REG=1;
    set_win_tiles(x,y,count,1,attrs);
    VBK_REG=0;
    set_win_tiles(x,y,count,1,ids);
}

void main(void)
{
    static const uint8_t blank[16]={0};
    static const uint8_t blank_row[20]={100,100,100,100,100,100,100,100,100,100,
                                       100,100,100,100,100,100,100,100,100,100};
    uint8_t next=0, current=255u, old=0;
    DISPLAY_OFF;
    WX_REG=7;
    WY_REG=0;
    LCDC_REG&=0xefu;
    SHOW_WIN;
    HIDE_SPRITES;
    set_bkg_data(100u,1u,blank);
    for (uint8_t y=5u;y!=18u;++y) set_win_tiles(0u,y,20u,1u,blank_row);
    for (;;) {
        if (next!=current) {
            DISPLAY_OFF;
            hours_portrait(next);
            current=next;
            DISPLAY_ON;
        }
        vsync();
        uint8_t pressed=joypad();
        if ((pressed&J_RIGHT) && !(old&J_RIGHT)) next=next<48u ? next+1u : 0u;
        if ((pressed&J_LEFT) && !(old&J_LEFT)) next=next ? next-1u : 48u;
        old=pressed;
    }
}
