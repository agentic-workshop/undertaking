/* Isolated CGB fixture for the production campaign compositor. */
#include <gb/gb.h>
#include <gb/cgb.h>
#include "type.h"
#include "atlas.h"
#include "cityscape.h"
#include "codex/engraving/engraving.h"
#include "codex/reader/reader.h"
#include "codex/specimens/plates.h"
#include "hal.h"
#include "transfer.h"

__at (0xd000) Realm realm;
__at (0xd540) Album album;
__at (0xda40) HouseVideo house_video;
__at (0xdc40) Reading reading;
__at (0xc7c0) volatile uint8_t result;

/* Only the window, tiles, colours and pointer are needed by this fixture. */
void hal_window_row(uint8_t x,uint8_t y,uint8_t n,const uint8_t *tiles,const uint8_t *attrs)
{
    VBK_REG=1;
    if (attrs) set_win_tiles(x,y,n,1u,attrs);
    VBK_REG=0;
    if (tiles) set_win_tiles(x,y,n,1u,tiles);
}
void hal_zoom_bg_pattern(uint8_t bank,uint8_t first,uint8_t n,const uint8_t *data)
{
    VBK_REG=bank;
    set_bkg_data(first,n,data);
    VBK_REG=0;
}
void hal_bg_row(uint8_t x,uint8_t y,uint8_t n,const uint8_t *tiles,const uint8_t *attrs)
{
    VBK_REG=1;
    if (attrs) set_bkg_tiles(x,y,n,1u,attrs);
    VBK_REG=0;
    if (tiles) set_bkg_tiles(x,y,n,1u,tiles);
}
void hal_bg_palettes(uint8_t n,const uint16_t *colors) { set_bkg_palette(0u,n,colors); }
void hal_obj_palette(uint8_t i,const uint16_t *colors) { set_sprite_palette(i,1u,colors); }
void hal_extra_obj(uint8_t i,uint8_t n,const uint8_t *data) { set_sprite_data(i,n,data); }
void hal_view(uint8_t row,uint8_t window,uint8_t phase) { (void)row; (void)phase; WY_REG=window; }
void hal_zoom_overview_view(uint8_t row,uint8_t window,uint8_t phase,uint8_t serial)
{ (void)serial; hal_view(row,window,phase); }
void hal_sprite(uint8_t i,uint8_t x,uint8_t y,uint8_t tile,uint8_t attr)
{ set_sprite_tile(i,tile); set_sprite_prop(i,attr); move_sprite(i,x,y); }
void hal_hide_sprite(uint8_t i) { move_sprite(i,0u,0u); }
void hal_show_objects(uint8_t on) { if (on) { SHOW_SPRITES; } else { HIDE_SPRITES; } }
void hal_vsync(void) { vsync(); }
void hal_sky_disable(void) {}
void hal_hold_sprites(void) {}

void house_marks(void) MINE_BANKED {}
void load_broker(void) MINE_BANKED {}
void load_director(void) MINE_BANKED {}
void load_master(void) MINE_BANKED {}
void load_rider(void) MINE_BANKED {}
void load_veil(void) MINE_BANKED {}
void paint_scene(uint8_t art) MINE_BANKED { (void)art; }
void codex_engrave(uint8_t art) MINE_BANKED { (void)art; }
void codex_list(const uint8_t *icons,uint8_t count,uint8_t focus) MINE_BANKED
{ (void)icons; (void)count; (void)focus; }
void codex_load(uint8_t specimen) MINE_BANKED { (void)specimen; }
void codex_point(uint8_t specimen,uint8_t frame) MINE_BANKED { (void)specimen; (void)frame; }
void works_load(uint8_t view) MINE_BANKED { (void)view; }
void works_mark(uint8_t view,uint8_t focus,uint8_t flags,uint8_t frame) MINE_BANKED
{ (void)view; (void)focus; (void)flags; (void)frame; }
void passage_picture(uint8_t type) MINE_BANKED { (void)type; }
void passage_end(void) MINE_BANKED {}
void page_music(void) MINE_BANKED {}
void atlas_draw(uint8_t partial) MINE_BANKED { (void)partial; memset(U.printed,0xa7,sizeof U.printed); }
void atlas_point(void) MINE_BANKED {}
void cityscape_draw(uint8_t partial) MINE_BANKED { atlas_draw(partial); }
void cityscape_point(void) MINE_BANKED {}
void hours_portrait(uint8_t candidate) MINE_BANKED { (void)candidate; }
const char *hours_person(uint8_t index) MINE_BANKED { static char name[1]; (void)index; return name; }

static void sheet(uint8_t inventory)
{
    U.choices=U.invalid=U.start=U.art=U.cursor=0;
    U.page=PG_BAG;
    memset(U.line,0,sizeof U.line);
    memset(U.style,0,sizeof U.style);
    row(0,inventory ? "Exchange  [Inventory]" : "[Exchange]  Inventory");
    U.style[0]=7;
    headline(2,inventory ? "THE WAREHOUSE" : "SAINT ORRA EXCHANGE");
    for (uint8_t i=0;i<GOODS;++i) {
        uint8_t y=4u+i;
        option(y,PG_GOOD,i,wares[i]);
        add(y,inventory ? "    Held " : "    Ask ");
        if (!inventory) add(y,"$");
        num(y,90u+i);
    }
    option(12,PG_MANUAL,0u,"[i] How the glassworks buys");
    row(14,"Use "); add(14,wares[CINDER]); add(14," + "); add(14,wares[SALT]);
    add(14," for "); add(14,wares[GLASS]);
    row(15,"Widow's Cut  Produced 65535");
    row(16,"Deliver 1 "); add(16,wares[GLASS]); add(16,"   Receive 1 "); add(16,wares[COIL]);
    U.bar=!inventory;
    U.first_row=8u;
    U.scroll=52u;
    U.marker=95u;
    footer("L/R Tabs   A Pick   B Back");
    page_render(0u);
    if (U.invalid) result=0x80u|U.invalid;
}

static void survey(void)
{
    U.page=PG_WORLD;
    U.art=I_MAP;
    U.start=14;
    U.bar=U.choices=0;
    memset(U.style,0,sizeof U.style);
    memset(U.line,0,sizeof U.line);
    row(16,"Saint Orra");
    page_render(0u);
    for (uint8_t y=0;y<10u;++y)
        for (uint8_t x=0;x<40u;++x)
            if ((uint8_t)U.printed[y][x]!=0xa7u) result=0xffu;
}

void main(void)
{
    static const uint8_t pointer[]={0,0,0x80,0x80,0xc0,0xc0,0xe0,0xe0,
                                   0xc0,0xc0,0x80,0x80,0,0,0,0};
    uint8_t prior=0;
    result=0;
    cpu_fast();
    DISPLAY_OFF;
    LCDC_REG=0x63u;
    WX_REG=7u;
    WY_REG=0u;
    set_sprite_data(1u,1u,pointer);
    DISPLAY_ON;
    sheet(0u);
    if (!result) result=1u;
    while (1) {
        vsync();
        uint8_t pad=joypad();
        uint8_t pressed=pad&~prior;
        prior=pad;
        if (pressed&J_DOWN && U.choices && U.cursor+1u<U.choices) {
            ++U.cursor;
            page_point();
        }
        if (pressed&J_RIGHT) { sheet(1u); if (result<0x80u) result=2u; }
        if (pressed&J_UP) { survey(); if (result<0x80u) result=3u; }
        if (pressed&J_LEFT) { sheet(0u); if (result<0x80u) result=4u; }
    }
}
