#ifndef MINE_RENDER_H
#define MINE_RENDER_H

#include <stdint.h>
#include "banking.h"
#include "fsm.h"

typedef struct {
    uint8_t x, y, width, height;
} PanelBounds;

/* Tile coordinates in the 20×18 LCD, indexed by MinePanelState. */
extern const PanelBounds mine_panel_bounds[MINE_PANEL_OPEN + 1u];

/* Call with the LCD disabled at startup. The first frame draws the initial view. */
void render_init(void) MINE_BANKED;
void render_frame(void) MINE_BANKED;
uint8_t render_zoom_failure(void) MINE_BANKED;
uint8_t render_animating(void) MINE_BANKED;
void render_animate(void) MINE_BANKED;
void render_set_ambient_time(uint8_t subframe) MINE_BANKED;
void render_ambient(uint8_t subframe) MINE_BANKED;
/* Pack two ASCII characters per tile using the shared cartridge typeface. */
void render_pack_text(const uint8_t *characters, uint8_t count, uint8_t *packed);
/* Copy the eight instrument glyphs to the book's bank-zero BG slots. */
void render_book_icons(uint8_t first) MINE_BANKED;

#endif
