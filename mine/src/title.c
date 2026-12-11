#include "title.h"

#include "hal.h"
#include "title_art.h"
#include "ui.h"

enum { TITLE_COLUMNS = 20u, TITLE_ROWS = 18u };
static const uint8_t focus_rows[UI_TITLE_OPTIONS] = { TITLE_NEW_GAME_Y, TITLE_READ_CODEX_Y };
static uint8_t previous_selection;

void title_render(uint8_t new_screen) MINE_BANKED
{
    const uint8_t selection = ui.title_selection;
    const uint8_t focus_tile = TITLE_FOCUS_TILE;

    if (new_screen) {
        hal_load_bg(TITLE_TILE_COUNT, title_tile_data);
        hal_bg_palettes(8u, title_bg_palette);
        for (uint8_t row = 0; row < TITLE_ROWS; ++row) {
            const uint16_t offset = (uint16_t)row * TITLE_COLUMNS;
            hal_window_row(0u, row, TITLE_COLUMNS, title_tile_map + offset,
                           title_tile_attributes + offset);
        }
    } else if (selection != previous_selection) {
        const uint8_t row = focus_rows[previous_selection];
        const uint16_t offset = (uint16_t)row * TITLE_COLUMNS + TITLE_FOCUS_X;
        hal_window_row(TITLE_FOCUS_X, row, 1u, title_tile_map + offset, 0);
    } else {
        return;
    }

    hal_window_row(TITLE_FOCUS_X, focus_rows[selection], 1u, &focus_tile, 0);
    previous_selection = selection;
}
