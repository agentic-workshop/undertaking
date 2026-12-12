/* Small, separate ROM for exercising every directory mark and engraving.
 * The release cartridge never links this file. Each press advances one
 * view. The full book replay checks actual handoffs, links and lettering. */
#include <gb/gb.h>
#include "house.h"
#include "hal.h"
#include "transfer.h"
#include "codex/specimens/plates.h"
#include "codex/engraving/engraving.h"

__at (0xda40) HouseVideo house_video;
void passage_lens(void) MINE_BANKED {}
volatile uint8_t viewed;
typedef struct { uint8_t art, specimen, phase, list, focus; } TestFrame;
#include "program.inc"

static void blank(void)
{
    static const uint8_t clear[16]={0};
    uint8_t row[20],attr[20];
    hal_zoom_bg_pattern(0,255u,1u,clear);
    for(uint8_t x=0;x<20u;++x) {
        row[x]=255u;
        attr[x]=0;
    }
    for(uint8_t y=0;y<18u;++y) hal_window_row(0,y,20u,row,attr);
}

void main(void)
{
    uint8_t keys[7];
    hal_boot();
    hal_extra_obj(1u,1u,pointer);
    hal_obj_palette(0u,enamel);
    for(uint8_t i=0;i<sizeof frames/sizeof *frames;++i) {
        const TestFrame *p=frames+i;
        uint8_t cursor=15u;
        hal_hold_sprites();
        if(!p->phase && !(p->focus&64u)) {
            for(uint8_t slot=0;slot<40u;++slot) hal_hide_sprite(slot);
            if(i) {
                hal_view(0,144u,0);
                hal_vsync();
                hal_hold_sprites();
            }
            blank();
            banner(p->art);
            if(!p->list) codex_load(p->specimen);
        }
        if(p->list) {
            for(uint8_t j=0;j<7u;++j) keys[j]=(p->list-1u+j)%MARKS+1u;
            cursor=8u+(p->focus&7u);
            codex_list(keys,7u,p->focus);
        } else codex_point(p->specimen,p->phase);
        hal_sprite(0u,11u,16u+cursor*8u,1u,0u);
        hal_view(0,0,0);
        if(!i) hal_enable();
        for(uint8_t n=0;n<3u;++n) hal_vsync();
        viewed=i+1u;
        while(hal_pad()) hal_vsync();
        while(!(hal_pad()&J_A)) hal_vsync();
    }
    for(;;) hal_vsync();
}
