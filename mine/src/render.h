#ifndef MINE_RENDER_H
#define MINE_RENDER_H

#include <stdint.h>
#include "fsm.h"

typedef struct {
    uint8_t x, y, width, height;
} PanelBounds;

/* Tile coordinates in the 20×18 LCD, indexed by MinePanelState. */
extern const PanelBounds mine_panel_bounds[MINE_PANEL_OPEN + 1u];

/* Call with the LCD disabled at startup. The first frame draws the initial view. */
void render_init(void);
void render_frame(void);
uint8_t render_animating(void);
void render_animate(void);
/* Pack two ASCII characters per tile using the shared cartridge typeface. */
void render_pack_text(const uint8_t *characters, uint8_t count, uint8_t *packed);

#endif
