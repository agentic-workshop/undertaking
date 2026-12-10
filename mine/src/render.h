#ifndef MINE_RENDER_H
#define MINE_RENDER_H

/* Call with the LCD disabled at startup. The first frame draws the initial view. */
void render_init(void);
void render_frame(void);

#endif
