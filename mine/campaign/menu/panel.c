#include "menu/panel.h"

#ifdef MINE_HOURS
#include <gb/gb.h>
#include <string.h>

#include "art_assets.h"
#include "hal.h"
#include "ui.h"

enum {
    PANEL_PRIORITY = 0x88u, PANEL_MIRROR = 0x20u, PANEL_TURN = 0x40u,
    FOCUS_END = 7, FOCUS_FILL, TITLE_RULE, FOOT_RULE, FOCUS_RAIL, FOCUS_THUMB
};

/* The panel's pattern bank reserves 0..15 before the first compact text
 * tile. The focused row punches dark lettering out of the brass fill. */
static const uint8_t chrome[][16] = {
    /* Corner and top rule. Each shows the shadow, brass and dark surround. */
    {0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x1f, 0x1f, 0x3f, 0x20, 0x48, 0x40, 0x50, 0x40, 0x50, 0x40},
    {0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xff, 0xff, 0xff, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00},
    {0x50, 0x40, 0x50, 0x40, 0x50, 0x40, 0x50, 0x40, 0x50, 0x40, 0x50, 0x40, 0x50, 0x40, 0x50, 0x40},
    {0},
    /* Continuation rail and thumb, with a two-pixel gap before the button. */
    {0x0a, 0x08, 0x0a, 0x08, 0x0a, 0x08, 0x0a, 0x08, 0x0a, 0x08, 0x0a, 0x08, 0x0a, 0x08, 0x0a, 0x08},
    {0x0a, 0x08, 0x0e, 0x0c, 0x0e, 0x0c, 0x0e, 0x0c, 0x0e, 0x0c, 0x0e, 0x0c, 0x0e, 0x0c, 0x0a, 0x08},
    /* Raised focus end caps and the filled tile for gaps in a label. */
    {0x0f, 0x0f, 0x1f, 0x3f, 0x3f, 0x7f, 0x7f, 0xff, 0x7f, 0xff, 0x3f, 0x7f, 0x1f, 0x3f, 0x0f, 0x0f},
    {0xf0, 0xf0, 0xf8, 0xfc, 0xfc, 0xfe, 0xfe, 0xff, 0xfe, 0xff, 0xfc, 0xfe, 0xf8, 0xfc, 0xf0, 0xf0},
    {0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff},
    /* Title diamond with rule, and the quiet footer rule. */
    {0x00, 0x00, 0x00, 0x00, 0x00, 0x04, 0xdb, 0x07, 0x00, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00},
    {0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xdb, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00},
    /* A narrower right cap leaves room for the rail on scrolling rows. */
    {0x8a, 0x88, 0x8a, 0xc8, 0xca, 0xe8, 0xca, 0xe8, 0xca, 0xe8, 0xca, 0xe8, 0x8a, 0xc8, 0x8a, 0x88},
    {0x8a, 0x88, 0x8e, 0xcc, 0xce, 0xec, 0xce, 0xec, 0xce, 0xec, 0xce, 0xec, 0x8e, 0xcc, 0x8a, 0x88}
};

void field_panel_load(void) MINE_BANKED
{
    hal_panel_tiles(0, sizeof chrome / sizeof chrome[0], &chrome[0][0]);
}

void field_panel_focus_text(uint8_t first, uint8_t count, const uint8_t *data) MINE_BANKED
{
    set_1bpp_colors(0u, 3u);
    hal_panel_text_tiles(first, count, data);
    set_1bpp_colors(3u, 0u);
}

void field_panel_chrome(uint8_t *tiles, uint8_t *attrs, uint8_t width,
                        uint8_t style) MINE_BANKED
{
    uint8_t end = width - 1u;
    uint8_t border = PANEL_PRIORITY | ART_P_PANEL;
    if (style & (FIELD_PANEL_TOP | FIELD_PANEL_BOTTOM)) {
        if (style & FIELD_PANEL_BOTTOM) border |= PANEL_TURN;
        memset(tiles, ART_PANEL_HORIZONTAL, width);
        memset(attrs, border, width);
        tiles[0] = tiles[end] = ART_PANEL_CORNER;
        attrs[end] |= PANEL_MIRROR;
        return;
    }
    uint8_t body = PANEL_PRIORITY | ART_P_HUD;
    if (style & (UI_ROW_FOCUS | UI_ROW_TITLE)) body = border;
    else if (style & UI_ROW_DENIED) body = PANEL_PRIORITY | ART_P_COPPER;
    else if (style & UI_ROW_GUIDE) body = border;
    memset(attrs, body, width);
    tiles[0] = ART_PANEL_VERTICAL;
    attrs[0] = border;
    tiles[1] = ART_PANEL_EMPTY;
    tiles[end] = ART_PANEL_VERTICAL;
    attrs[end] = border | PANEL_MIRROR;
    if (style & UI_ROW_SCROLL) {
        tiles[end] = style & UI_ROW_THUMB ? ART_PANEL_HANDLE : ART_PANEL_RAIL;
        attrs[end] = border;
    }
    if (style & UI_ROW_FOCUS) {
        for (uint8_t i = 2u; i < end; ++i) {
            if (tiles[i] == ART_PANEL_EMPTY) tiles[i] = FOCUS_FILL;
        }
        tiles[1] = ART_PANEL_FOCUS;
        tiles[end] = !(style & UI_ROW_SCROLL) ? FOCUS_END :
                     style & UI_ROW_THUMB ? FOCUS_THUMB : FOCUS_RAIL;
        attrs[end] = border;
    } else if (style & (UI_ROW_TITLE | UI_ROW_GUIDE)) {
        tiles[1] = style & UI_ROW_TITLE ? TITLE_RULE : FOOT_RULE;
        attrs[1] = border;
        tiles[end] = tiles[1];
        attrs[end] = attrs[1] | PANEL_MIRROR;
    }
}
#endif
