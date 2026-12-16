#ifndef UNDERTAKING_MENU_METRICS_H
#define UNDERTAKING_MENU_METRICS_H
#include "advances.inc"

/* Button captions always stay on one line. Measure the actual letter
 * advances before adding a price, post or other optional annotation. */
static uint8_t menu_width(const char *s)
{
    uint8_t width=0;
    while (*s) {
        uint8_t c=(uint8_t)*s++;
        width+=(c>=32u && c<32u+sizeof advance) ? advance[c-32u] : 8u;
        if (width>=160u) return 160u;
    }
    return width;
}
#endif
