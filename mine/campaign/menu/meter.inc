#include "menu/cash.h"
#include "art_assets.h"
#include "hal.h"
#include "hud.h"
#include <gb/gb.h>

enum {
    CASH_TRACK_HEIGHT = HAL_PIT_METER_ROWS * 8u,
    CASH_TRACK_RANGE = CASH_TRACK_HEIGHT - 2u,
    CASH_BAND_SHIFT = 10u,
    CASH_DEBT_BIT = 0x1000u,
    CASH_FRAME_ATTR = ART_P_HUD | 8u
};

static uint16_t cash_reading;

uint8_t hud_pit_window(uint8_t type, uint8_t prior, uint8_t window_y) MINE_BANKED
{
    uint8_t detail = type == ZOOM_VIEW;
    if (detail && prior != ZOOM_VIEW) hud_cash_lens(1u);
    if (type == ZOOM_TRANSITION && prior == ZOOM_VIEW) hud_cash_lens(0u);
    if (type == LEGACY_VIEW || window_y != PIT_FIELD_LAST_LINE + 1u) return RASTER_IDLE;

    uint8_t count = detail ? 4u : type == ZOOM_OVERVIEW ? 1u : 0u;
    const OAM_item_t *corner = shadow_OAM;
    while (count--) {
        /* OAM adds (+8,+16) to screen coordinates. Leave four pixels of
         * clearance for the detail pan preview. */
        if ((uint8_t)(corner->x - 133u) < 35u && (uint8_t)(corner->y - 13u) < 35u)
            return detail ? PIT_DETAIL_DIAL_LOW_START : PIT_DIAL_LOW_START;
        ++corner;
    }
    return detail ? PIT_DETAIL_DIAL_TOP : PIT_DIAL_TOP_START;
}

static uint8_t height(uint16_t amount)
{
    if (amount >= CASH_TRACK_RANGE * 2u) return CASH_TRACK_RANGE;
    return (amount + 1u) >> 1u;
}

static void paint_cash_strip(uint8_t fill, uint8_t mark, uint8_t debt)
{
    uint8_t patterns[(HAL_PIT_METER_ROWS + 1u) * 16u];
    uint8_t *row = patterns;
    for (uint8_t y = CASH_TRACK_HEIGHT; y; --y) {
        /* A recessed rail, with a wider cream crossbar marking expenses. */
        uint8_t lip = y == CASH_TRACK_HEIGHT || y == 1u ? 0x1fu : 0x11u;
        uint8_t gold = y > 1u && y <= fill + 1u ? 0x0eu : 0u;
        uint8_t tick = y == mark + 1u ? 0x7fu : 0u;
        *row++ = lip | tick;
        *row++ = gold | tick;
    }
    for (uint8_t y = 8u; y; --y) {
        /* Keep the original debt exclamation next to the small overview rail. */
        uint8_t bang = debt && y < 8u && y > 1u && y != 3u ? 0x08u : 0u;
        uint8_t tick = y == mark / 5u + 2u ? 0x07u : 0u;
        *row++ = bang | tick | (y == 1u ? 0xffu : 0x01u);
        *row++ = bang | tick | (y == 8u ? 0xffu : y > 1u && y <= (fill + 4u) / 5u + 1u ? 0x02u : 0u);
    }
    hal_panel_tiles(HUD_CASH_METER_FIRST, HAL_PIT_METER_ROWS + 1u, patterns);
}

void hud_cash_reset(void) MINE_BANKED
{
    const uint8_t tile = HUD_CASH_METER_MINI, attr = CASH_FRAME_ATTR;
    cash_reading = 0xffffu;
    hal_window_row(1u, HAL_PIT_HUD_MAP_ROW, 1u, &tile, &attr);
    hal_window_row(1u, HAL_PIT_DETAIL_HUD_MAP_ROW, 1u, &tile, &attr);
}

uint8_t hud_cash_update(uint16_t cash, uint8_t debt) MINE_BANKED
{
    uint16_t expense = pit_expense();
    uint8_t band = pit_band(cash, expense);
    /* Keep the mark readable even when the current crew's bill exceeds
     * the first scale. Extra cash alone can fill the rail to its stop. */
    while (expense >= 48u) {
        expense = (expense + 1u) >> 1u;
        cash >>= 1u;
    }
    uint8_t fill = height(cash), mark = height(expense);
    uint16_t reading = fill | (uint16_t)mark << 5u | (uint16_t)band << CASH_BAND_SHIFT;
    if (debt) reading |= CASH_DEBT_BIT;
    uint16_t change = reading ^ cash_reading;
    if (!change) return band;
    cash_reading = reading;
    if (change & 0x13ffu) paint_cash_strip(fill, mark, debt);
    if (change & 0x0c00u) {
        uint8_t attr = band == PIT_YELLOW ? CASH_FRAME_ATTR : ART_P_COPPER | 8u;
        uint8_t ink[3] = { attr, attr, attr };
        hal_window_row(2u, HAL_PIT_HUD_MAP_ROW, 3u, 0, ink);
        hal_window_row(2u, HAL_PIT_DETAIL_HUD_MAP_ROW, 3u, 0, ink);
        return band | HUD_CASH_REINK;
    }
    return band;
}
