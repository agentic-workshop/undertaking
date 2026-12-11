#include <gb/gb.h>
#include <gb/cgb.h>
#include <string.h>
#include "probe.h"
#include "art_assets.h"
#include "hud.h"
#include "world.h"

static void paint_caption(uint8_t id, const char *text)
{
    uint8_t packed[16];
    uint8_t row;
    while (*text) {
        const uint8_t *left = mine_panel_font[(uint8_t)*text++ - ART_PANEL_FONT_FIRST];
        const uint8_t *right = mine_panel_font[(uint8_t)*text++ - ART_PANEL_FONT_FIRST];
        memset(packed, 0, sizeof packed);
        for (row = 0; row != ART_PANEL_FONT_ROWS; ++row) {
            packed[(row + 1u) * 2u] = (left[row] << 4u) | right[row];
            packed[(row + 1u) * 2u + 1u] = packed[(row + 1u) * 2u];
        }
        set_bkg_data(id++, 1u, packed);
    }
}

void probe_boot_ui(void)
{
    uint8_t bank = CURRENT_BANK;
    SWITCH_ROM_MBC5(1);
    set_bkg_palette(0u, ART_BG_PALETTE_COUNT, mine_bg_palettes);
    set_sprite_palette(0u, ART_OBJ_PALETTE_COUNT, mine_obj_palettes);
    set_bkg_data(0u, ART_BG_COUNT, mine_bg_tiles);
    set_sprite_data(0u, ART_OBJ_COUNT, mine_obj_tiles);
    VBK_REG = 1u;
    set_bkg_data(0u, ART_PANEL_FRAME_COUNT, mine_panel_tiles);
    paint_caption(16u, "SITE ORDERS         ");
    paint_caption(26u, "LOADED FREIGHT      ");
    paint_caption(36u, "PRESS A TO RETURN   ");
    paint_caption(46u, "    PREPARING MINE      ");
    paint_caption(58u, "   OVERVIEW RESTORED    ");
    VBK_REG = 0u;
    hud_init();
    hud_draw(sim_state(), 8u, 3u);
    SWITCH_ROM_MBC5(bank);
}

void main(void)
{
    cpu_fast();
    DISPLAY_OFF;
    LCDC_REG = 0x63u;
    WX_REG = 7u;
    WY_REG = 128u;
    probe_boot();
    DISPLAY_ON;
    probe_run();
}
