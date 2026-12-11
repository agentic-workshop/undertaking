#include "hud.h"

#include "art_assets.h"
#include "hal.h"
#include "render.h"

enum { MAX_PAIRS = 4u, TILE_ROWS = 8u };

void hud_paint_ink(const uint8_t *characters, uint8_t first, uint8_t count) MINE_BANKED
{
    uint8_t text[MAX_PAIRS * TILE_ROWS];
    uint8_t packed[MAX_PAIRS * TILE_ROWS * 2u];
    uint8_t *out = packed;
    const uint8_t *glyphs = text;
    uint8_t pair;

    /* Index 3 is font ink. Source tiles define the fill and closing bevel. */
    render_pack_text(characters, count, text);
    for (pair = 1u; pair <= count; ++pair) {
        uint8_t tile = pair == count ? ART_HUD_EDGE : ART_HUD_FILL;
        const uint8_t *frame = &mine_bg_tiles[tile * 16u];
        uint8_t row;
        for (row = 0; row < TILE_ROWS; ++row) {
            uint8_t ink = *glyphs++;
            *out++ = *frame++ | ink;
            *out++ = *frame++ | ink;
        }
    }
    hal_panel_tiles(first, count, packed);
}

void hud_paint_icons(void) MINE_BANKED
{
    hal_panel_tiles(ART_HUD_ICON_FIRST, ART_HUD_ICON_COUNT, mine_hud_icons);
}

void hud_paint_alert(uint8_t x, uint8_t active) MINE_BANKED
{
    uint8_t tile = active ? ART_HUD_WARNING : ART_HUD_FILL;
    uint8_t attr = mine_bg_default_palettes[tile];
    hal_window_row(x, 0, 1, &tile, &attr);
}
