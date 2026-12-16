#include "title.h"
#include "ui.h"
#include "hal.h"
#include "house.h"
#include "cover.h"
#include "score.h"

static uint8_t selection, frame, layer;

static void pointer(uint8_t y,uint8_t x,uint8_t flip,uint8_t active)
{
    const uint16_t offset=(uint16_t)y*20u+x;
    uint8_t tile=active ? 255u : ids[offset];
    uint8_t attr=active ? 8u|flip : attrs[offset];
    hal_window_row(x,y,1,&tile,&attr);
}

static void point(uint8_t i,uint8_t active)
{
    uint8_t y=i ? 15 : 13;
    pointer(y,i ? 5 : 7,0,active);
    pointer(y,i ? 14 : 12,32u,active);
}

#ifdef MINE_HOURS
void title_acknowledge(void) MINE_BANKED
{
    /* The ticket check can keep the title on screen for several frames.
     * Light the selected pointers as soon as Enter is accepted. */
    static const uint8_t lit[]={
        0,0, 0x20,0x20, 0x30,0x30, 0x7c,0x7c,
        0x30,0x30, 0x20,0x20, 0,0, 0,0
    };
    hal_zoom_bg_pattern(1,255,1,lit);
}
#endif

void title_render(uint8_t first) MINE_BANKED
{
    score_title(!first && selection!=ui.title_selection);
    if (first) {
        static const uint8_t hand[]={
            0,0, 0x20,0x20, 0x10,0x30, 0x08,0x7c,
            0x10,0x30, 0x20,0x20, 0,0, 0,0
        };
        hal_bg_palettes(8,palette);
        hal_zoom_bg_pattern(0,0,128,patterns);
        hal_zoom_bg_pattern(0,128,128,patterns+2048);
        hal_zoom_bg_pattern(1,0,LAST_TILES,patterns+4096);
        hal_zoom_bg_pattern(1,255,1,hand);
        for(uint8_t i=0;i<18;++i) {
            uint16_t row=i*20u;
            hal_window_row(0,i,20,ids+row,attrs+row);
        }
        layer=frame=0;
    } else {
        ++frame;
        uint8_t phase=(frame>=90u && frame<98u) | (frame>=214u && frame<220u) | ((frame>>3)&6u);
        if (phase!=layer) {
            for(uint8_t i=0;i<sizeof(cels)/sizeof(*cels);++i) {
                const HousePatch *p=&cels[i];
                if ((phase^layer)&p->group)
                    hal_window_row(p->x,p->y,1,(phase&p->group) ? &p->alt : &p->base,0);
            }
            layer=phase;
        }
        if (selection==ui.title_selection) return;
        point(selection,0);
    }
    selection=ui.title_selection;
    point(selection,1);
}
