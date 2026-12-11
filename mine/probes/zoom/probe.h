#ifndef ZOOM_CAPACITY_PROBE_H
#define ZOOM_CAPACITY_PROBE_H

#include <stdint.h>
#include "banking.h"

/* Published coordinates are in projected hardware tiles (8 pixels), before
 * winding onto the 32x32 map. Requested and presented generation are separate. */
extern volatile uint8_t probe_scale, probe_x, probe_y, probe_cursor_x, probe_cursor_y;
extern volatile uint8_t probe_panel, probe_state, probe_generation, probe_requested_generation;
extern volatile uint8_t probe_reason, probe_shed, probe_pairs, probe_spans, probe_patterns;
extern volatile uint8_t probe_shadow_end, probe_sampled_pad, probe_step, probe_overrun;
extern volatile uint8_t probe_display_cursor_x, probe_display_cursor_y, probe_cart_x;
extern volatile uint8_t probe_hot_threats, probe_load, probe_defence, probe_mutation;
extern volatile uint16_t probe_pending, probe_tick, probe_seed, probe_frame;

void probe_boot(void) MINE_BANKED;
void probe_run(void) MINE_BANKED;
void probe_boot_ui(void);

#endif
