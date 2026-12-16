#include "hud.h"

#include <string.h>

#include "art_assets.h"
#include "hal.h"
#include "render.h"

enum { MAX_PAIRS = 4u, TILE_ROWS = 8u };

void hud_paint_ink(const uint8_t *characters, uint8_t first, uint8_t count,
                   uint8_t red) MINE_BANKED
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
#if defined(MINE_HOURS) && !defined(MINE_HOST)
    /* Copper ink index 2 is red. Keep the embossed numeric field intact. */
    if (red) {
        uint8_t rows = count * TILE_ROWS;
        for (uint8_t i = 0u; i < rows; ++i) packed[i * 2u] ^= text[i];
    }
#else
    (void)red;
#endif
    hal_panel_tiles(first, count, packed);
}

void hud_paint_icons(void) MINE_BANKED
{
    hal_panel_tiles(ART_HUD_ICON_FIRST, ART_HUD_ICON_COUNT, mine_hud_icons);
}

#if !defined(MINE_HOURS) || defined(MINE_HOST)
void hud_paint_alert(uint8_t x, uint8_t active) MINE_BANKED
{
    uint8_t tile = active ? ART_HUD_WARNING : ART_HUD_FILL;
    uint8_t attr = mine_bg_default_palettes[tile];
    hal_window_row(x, HAL_PIT_HUD_MAP_ROW, 1, &tile, &attr);
}
#endif

#if defined(MINE_HOURS) && !defined(MINE_HOST)
void hud_paint_till_glint(uint8_t active) MINE_BANKED
{
    if (!active) {
        hal_panel_tiles(ART_HUD_ICON_FIRST, 1u, mine_hud_icons);
        return;
    }
    uint8_t till[16];
    memcpy(till, mine_hud_icons, sizeof till);
    /* Three cream pixels pick out the upper brass lip. */
    till[0] |= 0x70u;
    hal_panel_tiles(ART_HUD_ICON_FIRST, 1u, till);
}
#endif
